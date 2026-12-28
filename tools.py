import ipaddress
import json
import os
import re
import socket
from html import unescape
from urllib.parse import urljoin, urlparse

import requests


def load_env(path=".env"):
    if os.path.exists(path):
        for line in open(path):
            if "=" in line and not line.startswith("#"):
                k, v = line.strip().split("=", 1)
                os.environ.setdefault(k, v)


def ask_llm(prompt):
    """Call the model and return the JSON object in its reply."""
    load_env()
    r = requests.post(
        os.environ["LLM_BASE_URL"].rstrip("/") + "/chat/completions",
        headers={"Authorization": f"Bearer {os.environ['LLM_API_KEY']}"},
        json={"model": os.environ["LLM_MODEL"],
              "messages": [{"role": "user", "content": prompt}]},
        timeout=90,
    )
    r.raise_for_status()
    return parse_json(r.json()["choices"][0]["message"]["content"])


def parse_json(text):
    match = re.search(r"\{.*\}", text, re.S)
    if not match:
        raise ValueError(f"No JSON in model reply: {text[:200]}")
    return json.loads(match.group())


def html_to_text(html):
    html = re.sub(r"<(script|style).*?</\1>", " ", html, flags=re.S | re.I)
    text = unescape(re.sub(r"<[^>]+>", " ", html))
    return re.sub(r"\s+", " ", text).strip()


def is_public(url):
    """Block links to private or local addresses, since users supply the URLs."""
    try:
        host = urlparse(url).hostname
        return all(ipaddress.ip_address(a[4][0]).is_global
                   for a in socket.getaddrinfo(host, None))
    except (OSError, ValueError, TypeError):
        return False


def get_html(url):
    """Download a public page. Returns '' on any failure or private address."""
    try:
        for _ in range(4):  # follow redirects by hand, checking each one
            if not is_public(url):
                return ""
            r = requests.get(url, timeout=15, allow_redirects=False,
                             headers={"User-Agent": "sponsorscout-student-project"})
            if not r.is_redirect:
                r.raise_for_status()
                return r.text
            url = urljoin(url, r.headers["location"])
    except requests.RequestException:
        pass
    return ""


def full_url(url, path=""):
    if not url.startswith("http"):
        url = "https://" + url
    return urljoin(url, path)


def fetch_page(url, path=""):
    return html_to_text(get_html(full_url(url, path)))[:4000] if url else ""


def find_email(website):
    """Look for a published email. Returns (email, page it came from)."""
    if not website:
        return "", ""
    for path in ("contact", "", "about"):
        url = full_url(website, path)
        for found in re.findall(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", unescape(get_html(url))):
            if not found.lower().endswith((".png", ".jpg", ".jpeg", ".webp", ".svg", "example.com")):
                return found, url
    return "", ""

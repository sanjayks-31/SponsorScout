import hmac
import os

import pandas as pd
import streamlit as st

import agent
import chat
import db
import proposal
import search
import tools

st.set_page_config(page_title="SponsorScout", layout="wide")
st.title("SponsorScout")
tools.load_env()
try:
    for key, value in st.secrets.items():
        os.environ[key] = str(value)
except FileNotFoundError:
    pass
password = os.environ.get("APP_PASSWORD")
if not password:
    st.error("Set APP_PASSWORD in .env or in the app's Secrets.")
    st.stop()
if not hmac.compare_digest(st.text_input("Password", type="password").encode(), password.encode()):
    st.stop()

con = db.connect()
with st.sidebar:
    st.header("Your event")
    event = {
        "name": st.text_input("Event name"),
        "organiser": st.text_input("Organisation or group"),
        "date": st.text_input("Date"),
        "place": st.text_input("Venue and city"),
        "attendance": st.text_input("Expected attendance"),
        "audience": st.text_input("Audience"),
        "tiers": st.text_area("Sponsor tiers and prices"),
        "pitch": st.text_area("Why should someone sponsor?"),
        "contact": st.text_input("Your contact details"),
    }
    target = st.number_input("Target amount (Rs)", 0, value=50000, step=5000)
ready = all(event.values())
if not ready:
    st.info("Fill in all event details in the sidebar.")

find_tab, track_tab, chat_tab = st.tabs(["Find sponsors", "Tracker", "Ask your tracker"])

with find_tab:
    lat = st.number_input("Latitude", value=11.0168, format="%.4f")
    lon = st.number_input("Longitude", value=76.9558, format="%.4f")
    radius = st.slider("Radius (m)", 500, 15000, 4000, 500)
    limit = st.slider("Companies to evaluate", 1, 30, 10)
    if st.button("Search", disabled=not ready):
        categories, why = search.plan(event, db.history(con))
        st.write(f"Searching: **{', '.join(categories)}**. {why}")
        try:
            found = search.find(categories, lat, lon, radius)
        except Exception as e:
            st.error(f"Search failed ({type(e).__name__}). Try again or reduce the radius.")
            st.stop()
        new = [c for c in found if not db.exists(con, c)]
        new.sort(key=lambda c: bool(c["website"]), reverse=True)
        new = new[:limit]
        st.write(f"Found {len(found)}, evaluating {len(new)} new ones.")
        graph, bar = agent.build(), st.progress(0.0)
        for n, company in enumerate(new, 1):
            try:
                db.add(con, agent.evaluate(graph, company, event))
            except Exception as e:
                st.warning(f"{company['name']} failed: {type(e).__name__}")
            bar.progress(n / len(new))
        st.success("Done. Open the Tracker tab.")

with track_tab:
    rows = db.ranked(con)
    money = db.raised(con)
    st.metric("Raised", f"Rs {money:,.0f}", f"Rs {max(target - money, 0):,.0f} to go", delta_color="off")
    if rows:
        table = pd.DataFrame(rows)[["name", "category", "score", "bonus", "status", "assignee", "amount"]]
        st.dataframe(table, hide_index=True)
        st.download_button("Export CSV", table.to_csv(index=False), "sponsors.csv", "text/csv")
    for r in rows:
        i = r["id"]
        with st.expander(f"{r['name']}  ({r['score']}{r['bonus']:+d})  [{r['status']}]"):
            st.write(r["reason"])
            if r["website"]:
                st.write(r["website"])
            with st.form(f"f{i}"):
                status = st.selectbox("Status", db.STATUSES, db.STATUSES.index(r["status"]))
                assignee = st.text_input("Assigned to", r["assignee"])
                amount = st.number_input("Amount (Rs)", 0.0, value=float(r["amount"]), step=500.0)
                email = st.text_input("Contact email", r["email"] or "")
                subject = st.text_input("Subject", r["subject"] or "")
                body = st.text_area("Draft email", r["draft"] or "", height=200)
                if r["contact_source"]:
                    st.caption(f"Email found at: {r['contact_source']}")
                if st.form_submit_button("Save"):
                    db.update(con, i, status=status, assignee=assignee, amount=amount,
                              email=email, subject=subject, draft=body)
                    st.rerun()
            if st.button("Find contact email", key=f"c{i}"):
                found, source = tools.find_email(r["website"])
                if found:
                    db.update(con, i, email=found, contact_source=source)
                    st.rerun()
                st.warning("No published email found.")
            if ready:
                st.download_button("Proposal PDF", proposal.make(event, r["name"]),
                                   f"proposal_{i}.pdf", "application/pdf", key=f"p{i}")

with chat_tab:
    st.caption("Try: Who has not replied? How much more do we need? Draft a follow-up for <company>.")
    with st.form("ask"):
        question = st.text_input("Question")
        asked = st.form_submit_button("Ask")
    if asked and question:
        try:
            with st.spinner("Thinking..."):
                answer, used = chat.ask(con, target, question)
        except Exception as e:
            st.error(f"Chat failed ({type(e).__name__}). Check your model settings.")
        else:
            st.write(answer)
            if not used:
                st.warning("No tool was used, so do not rely on any facts above.")
            for u in used:
                st.caption(f"Tool used: {u['tool']}")
                st.json(u["result"])

"""One-page sponsorship proposal. Uses only what the organiser typed."""
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer


def make(event, company_name):
    ss, out = getSampleStyleSheet(), BytesIO()

    def p(text, style="BodyText"):
        clean = escape(str(text).replace("\u20b9", "Rs. ")).replace("\n", "<br/>")
        return Paragraph(clean, ss[style])

    story = [p(event["name"], "Title"), p(f"Sponsorship proposal for {company_name}", "Heading2"),
             p(f"Organised by: {event['organiser']}"), p(f"Date and place: {event['date']}, {event['place']}"),
             p(f"Expected attendance: {event['attendance']}"), p(f"Audience: {event['audience']}"),
             Spacer(1, 10), p("Why partner with us", "Heading2"), p(event["pitch"]),
             p("Sponsorship options", "Heading2"), p(event["tiers"]),
             p("Contact", "Heading2"), p(event["contact"])]
    SimpleDocTemplate(out, pagesize=A4).build(story)
    return out.getvalue()

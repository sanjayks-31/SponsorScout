# SponsorScout
Finds sponsors for events run by clubs, colleges, NGOs and community groups.

LLM picks categories -> OpenStreetMap search -> research -> score -> contact -> draft -> tracker

Features: tracker, proposal PDF, ranking from past yes/no, team assignment, contact finder.
Ask your tracker: a chat tab where the model calls list_pending, get_total or draft_followup.
Nothing is sent automatically.

## Run (Windows)
    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    copy .env.example .env      (then fill it in)
    streamlit run app.py

Tests: `python -m unittest discover -s tests -t .`

## Limits
- One event per database. For a new event, copy data/sponsors.db as a backup;
  drafts and statuses belong to the earlier event.
- On free hosting the SQLite file can be lost on restart. Export the CSV often.
- Verify every contact email before writing to it.
- Company data (c) OpenStreetMap contributors.

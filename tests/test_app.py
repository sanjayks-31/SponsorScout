import unittest
from unittest.mock import patch

import agent
import chat
import db
import proposal
import search
import tools

CO = {"name": "X", "area": "a", "category": "food", "website": "x.example", "email": ""}


class Tests(unittest.TestCase):
    def test_tracker_and_memory(self):
        con = db.connect(":memory:")
        db.add(con, {**CO, "score": 20})
        row = db.ranked(con)[0]
        self.assertEqual(row["bonus"], 0)
        db.update(con, row["id"], status="confirmed", amount=5000, assignee="A")
        db.add(con, {**CO, "score": 1})  # same company again must not overwrite
        self.assertEqual((len(db.ranked(con)), db.raised(con), db.ranked(con)[0]["bonus"]), (1, 5000, 1))
        self.assertRaises(ValueError, db.update, con, row["id"], score=30)

    def test_good_fit_gets_contact_and_draft(self):
        replies = [{"audience": 9, "locality": 9, "budget": 9, "reason": "r"}, {"subject": "s", "email": "e"}]
        with patch("tools.fetch_page", return_value="y" * 400), patch("tools.ask_llm", side_effect=replies), \
                patch("tools.find_email", return_value=("a@b.in", "u")):
            out = agent.evaluate(agent.build(), CO, {})
        self.assertEqual((out["email"], out["draft"], out["score"]), ("a@b.in", "e", 27))

    def test_find_email(self):
        with patch("tools.get_html", return_value='<a href="mailto:hi@shop.in">x</a>'):
            self.assertEqual(tools.find_email("shop.in")[0], "hi@shop.in")

    def test_planner_and_category(self):
        with patch("tools.ask_llm", return_value={"categories": ["banks", "junk"]}):
            self.assertEqual(search.plan({}, {})[0], ["banks"])
        self.assertEqual(search.to_company({"name": "B", "amenity": "bank"}, ["banks"])["category"], "banks")

    def test_pdf(self):
        keys = "name organiser date place attendance audience tiers pitch contact".split()
        self.assertTrue(proposal.make({k: "a & b <c> \u20b9500" for k in keys}, "X & Y").startswith(b"%PDF"))

    def test_chat_runs_chosen_tool(self):
        con = db.connect(":memory:")
        db.add(con, {**CO, "score": 20})
        db.update(con, 1, status="confirmed", amount=3000)
        replies = iter([{"tool_calls": [{"id": "1", "function": {"name": "get_total", "arguments": "{}"}}]},
                        {"content": "done"}])
        answer, used = chat.ask(con, 10000, "q", model=lambda m: next(replies))
        self.assertEqual((answer, used[0]["result"]["remaining"]), ("done", 7000))


if __name__ == "__main__":
    unittest.main()

"""The 8 assignment test cases. Run:  python -m unittest discover -s tests -v
Also runnable without pytest. Each test names the expected behaviour.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app.decision_agent import build_schedule, check_requested_slot
from app.graph import run_call
from app.mock_data import VISITS, WAITING_LIST


def base(**kw):
    s = {"visit_id": "V1", "customer_id": "C1", "customer_name": "Priya Nair",
         "appliance": "fridge", "slot": "09:00", "technician_id": "T1",
         "key_pressed": None, "transcript": "", "answered": True, "attempts": 1}
    s.update(kw)
    return s


class TestCases(unittest.TestCase):
    def test_1_presses_7_wrong_key(self):
        out = run_call(base(key_pressed="7"))
        self.assertEqual(out["call_status"], "wrong_key")          # saved
        self.assertIn("Press 1", out["agent_reply"])               # options repeated
        out2 = run_call(base(key_pressed="7", attempts=2))
        self.assertTrue(out2["human_handoff"])                     # then escalate

    def test_2_no_answer_retry_then_release(self):
        out = run_call(base(answered=False, attempts=1))
        self.assertEqual(out["call_status"], "no_answer")
        self.assertIn("retry", out["decision_reason"].lower())     # slot held, retry
        out2 = run_call(base(answered=False, attempts=2))
        self.assertTrue(out2["human_handoff"])
        self.assertEqual(out2["freed_slot"], {"technician_id": "T1", "slot": "09:00"})

    def test_3_confirm_then_not_home_cancels(self):
        out = run_call(base(key_pressed="1", transcript="Actually, I will not be home"))
        self.assertEqual(out["call_status"], "cancelled")
        self.assertEqual(out["freed_slot"]["slot"], "09:00")       # slot freed

    def test_4_vague_time_asks_clarification(self):
        out = run_call(base(key_pressed="3", transcript="Come sometime after lunch, maybe"))
        self.assertTrue(out["needs_clarification"])
        self.assertIsNone(out["details"]["preferred_slot"])        # never guessed

    def test_5_full_slot_offers_alternatives(self):
        out = run_call(base(key_pressed="3", requested_slot="09:00",
                            transcript="fridge not cooling, near metro station"))
        check = check_requested_slot(out, taken={"09:00", "11:00"})
        self.assertIn("already full", check["agent_reply"])
        self.assertIn("14:00", check["agent_reply"])               # alternative offered

    def test_6_burning_smell_urgent_human(self):
        out = run_call(base(key_pressed="1",
                            transcript="There is a burning smell from the fridge"))
        self.assertEqual(out["call_status"], "urgent")
        self.assertTrue(out["human_handoff"])
        self.assertIn("switch off", out["agent_reply"].lower())    # safety message

    def test_7_unknown_cost_not_invented(self):
        out = run_call(base(transcript="How much will the repair cost?"))
        self.assertFalse(out["rag_found"])                         # not in FAQ
        self.assertTrue(out["human_handoff"])
        self.assertIn("don't have that information", out["agent_reply"])

    def test_8_do_not_call_opt_out(self):
        out = run_call(base(transcript="Do not call me again"))
        self.assertEqual(out["call_status"], "opt_out")
        self.assertTrue(out["opt_out"])
        self.assertTrue(out["human_handoff"])                      # human review

    def test_schedule_no_double_booking_and_waitlist_fill(self):
        outcomes = {}
        for v in VISITS:  # everyone confirms except V1 cancels
            outcomes[v["visit_id"]] = run_call({
                "visit_id": v["visit_id"], "customer_id": v["customer_id"],
                "customer_name": v["customer_name"], "appliance": v["appliance"],
                "slot": v["slot"], "technician_id": v["technician_id"],
                "key_pressed": "2" if v["visit_id"] == "V1" else "1",
                "transcript": "fridge not cooling near metro, 9 am" if v["visit_id"] != "V1" else "",
                "answered": True, "attempts": 1})
        result = build_schedule(VISITS, outcomes, WAITING_LIST)
        keys = [(t, e["slot"]) for t, es in result["schedule_by_technician"].items() for e in es]
        self.assertEqual(len(keys), len(set(keys)))                # no double booking
        # V1 freed T1 09:00; W1 (fridge, prefers 09:00) should fill it
        t1_9 = [e for e in result["schedule_by_technician"]["T1"] if e["slot"] == "09:00"][0]
        self.assertEqual(t1_9["customer"], "Farhan Ali")


if __name__ == "__main__":
    unittest.main(verbosity=2)

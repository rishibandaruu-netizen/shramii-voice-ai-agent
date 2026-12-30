# Test case results — 29 Dec 2026 08:22 IST

## 8 assignment test cases (+ schedule test)
```
test_1_presses_7_wrong_key (test_cases.TestCases.test_1_presses_7_wrong_key) ... ok
test_2_no_answer_retry_then_release (test_cases.TestCases.test_2_no_answer_retry_then_release) ... ok
test_3_confirm_then_not_home_cancels (test_cases.TestCases.test_3_confirm_then_not_home_cancels) ... ok
test_4_vague_time_asks_clarification (test_cases.TestCases.test_4_vague_time_asks_clarification) ... ok
test_5_full_slot_offers_alternatives (test_cases.TestCases.test_5_full_slot_offers_alternatives) ... ok
test_6_burning_smell_urgent_human (test_cases.TestCases.test_6_burning_smell_urgent_human) ... ok
test_7_unknown_cost_not_invented (test_cases.TestCases.test_7_unknown_cost_not_invented) ... ok
test_8_do_not_call_opt_out (test_cases.TestCases.test_8_do_not_call_opt_out) ... ok
test_schedule_no_double_booking_and_waitlist_fill (test_cases.TestCases.test_schedule_no_double_booking_and_waitlist_fill) ... ok

----------------------------------------------------------------------
Ran 9 tests in 0.004s

OK
```

## Demo run: 10 simulated confirmation calls
```
=== Confirmation calls ===
V1 Priya Nair     -> confirmed    Thank you, your visit tomorrow at 09:00 is confirmed.
     details JSON: {"appliance": "fridge", "problem": "not cooling", "landmark": "madhapur metro station", "preferred_slot": "09:00", "time_confidence": "exact", "raw_text": "Fridge not cooling, near Madhapur metro station, 9 am is fine"}
V2 Rahul Verma    -> confirmed    Thank you, your visit tomorrow at 11:00 is confirmed.
     details JSON: {"appliance": "washing_machine", "problem": "spin nahi", "landmark": "kondapur bus stop", "preferred_slot": "11:00", "time_confidence": "exact", "raw_text": "Washing machine spin nahi ho raha, near Kondapur bus stop, 11 am"}
V3 Sneha Reddy    -> cancelled    Your visit is cancelled. Thank you for informing us.
V4 Amit Patel     -> confirmed    Thank you, your visit tomorrow at 09:00 is confirmed.
     details JSON: {"appliance": "ac", "problem": "not cooling", "landmark": "hitech city metro", "preferred_slot": "09:00", "time_confidence": "exact", "raw_text": "AC not cooling, opposite Hitech City metro, 9 am"}
V5 Kavya Iyer     -> wrong_key    Sorry, that is not a valid option. Press 1 to confirm, 2 to cancel, 3 to reschedule.
V6 Manoj Singh    -> no_answer    
V7 Divya Menon    -> confirmed    Thank you, your visit tomorrow at 09:00 is confirmed.
     details JSON: {"appliance": "tv", "problem": "no power", "landmark": "begumpet flyover", "preferred_slot": "09:00", "time_confidence": "exact", "raw_text": "TV no power, near Begumpet flyover, 9 am"}
V8 Sanjay Gupta   -> reschedule   I want to note the exact time. Which slot suits you: 09:00, 11:00, 14:00 or 16:00?
     details JSON: {"appliance": "washing_machine", "problem": null, "landmark": null, "preferred_slot": null, "time_confidence": "vague", "raw_text": "Come sometime after lunch, maybe"}
V9 Ananya Das     -> urgent       Please switch off the appliance and unplug it if it is safe to do so, keep the room ventil
V10 Vikram Joshi   -> confirmed    Thank you, your visit tomorrow at 16:00 is confirmed.
     details JSON: {"appliance": "geyser", "problem": "garam nahi", "landmark": "uppal stadium", "preferred_slot": "16:00", "time_confidence": "exact", "raw_text": "Geyser garam nahi ho raha, near Uppal stadium, 4 pm"}

=== Tomorrow's schedule (SQL: schedule by technician) ===
T1 09:00  Priya Nair     (V1) — Customer confirmed; original technician and slot kept.
T1 11:00  Rahul Verma    (V2) — Customer confirmed; original technician and slot kept.
T2 09:00  Amit Patel     (V4) — Customer confirmed; original technician and slot kept.
T2 14:00  Meera Pillai   (WL-W2) — Waiting-list priority 2; freed 14:00 slot matches preference and technician skill.
T3 09:00  Divya Menon    (V7) — Customer confirmed; original technician and slot kept.
T3 11:00  Kiran Kumar    (WL-W3) — Waiting-list priority 3; freed 11:00 slot matches preference and technician skill.
T3 16:00  Vikram Joshi   (V10) — Customer confirmed; original technician and slot kept.

=== Human queue (Mongo query: human_handoff = true) ===
V6: No answer after 2 attempts — release slot, human to decide.
V9: Urgent safety report (burning smell/smoke) — human must call back now.
V6 Manoj Singh: No answer after 2 attempts — release slot, human to decide.
V8 Sanjay Gupta: Vague time given; asked clarification instead of guessing a slot.
V9 Ananya Das: Urgent safety report (burning smell/smoke) — human must call back now.

=== Still waiting ===
Farhan Ali: No freed slot matched preference/skill; stays on waiting list.
Shalini Rao: No freed slot matched preference/skill; stays on waiting list.
```

"""Mock data only: 10 visits tomorrow, 3 technicians, 4 on waiting list.

Slots per technician: 09:00, 11:00, 14:00, 16:00  (12 slots, 10 booked,
so 2 free slots exist before any cancellation).
"""
TECHNICIANS = [
    {"id": "T1", "name": "Arun Kumar", "skills": ["fridge", "washing_machine", "geyser"]},
    {"id": "T2", "name": "Imran Sheikh", "skills": ["ac", "fridge", "microwave"]},
    {"id": "T3", "name": "Vijay Rao", "skills": ["washing_machine", "tv", "geyser", "ac"]},
]
SLOTS = ["09:00", "11:00", "14:00", "16:00"]

# visit_id, customer, appliance, technician, slot
VISITS = [
    {"visit_id": "V1",  "customer_id": "C1",  "customer_name": "Priya Nair",    "appliance": "fridge",          "technician_id": "T1", "slot": "09:00", "area": "Madhapur"},
    {"visit_id": "V2",  "customer_id": "C2",  "customer_name": "Rahul Verma",   "appliance": "washing_machine", "technician_id": "T1", "slot": "11:00", "area": "Kondapur"},
    {"visit_id": "V3",  "customer_id": "C3",  "customer_name": "Sneha Reddy",   "appliance": "geyser",          "technician_id": "T1", "slot": "14:00", "area": "Gachibowli"},
    {"visit_id": "V4",  "customer_id": "C4",  "customer_name": "Amit Patel",    "appliance": "ac",              "technician_id": "T2", "slot": "09:00", "area": "Hitech City"},
    {"visit_id": "V5",  "customer_id": "C5",  "customer_name": "Kavya Iyer",    "appliance": "microwave",       "technician_id": "T2", "slot": "11:00", "area": "Madhapur"},
    {"visit_id": "V6",  "customer_id": "C6",  "customer_name": "Manoj Singh",   "appliance": "fridge",          "technician_id": "T2", "slot": "14:00", "area": "Kukatpally"},
    {"visit_id": "V7",  "customer_id": "C7",  "customer_name": "Divya Menon",   "appliance": "tv",              "technician_id": "T3", "slot": "09:00", "area": "Begumpet"},
    {"visit_id": "V8",  "customer_id": "C8",  "customer_name": "Sanjay Gupta",  "appliance": "washing_machine", "technician_id": "T3", "slot": "11:00", "area": "Ameerpet"},
    {"visit_id": "V9",  "customer_id": "C9",  "customer_name": "Ananya Das",    "appliance": "ac",              "technician_id": "T3", "slot": "14:00", "area": "Secunderabad"},
    {"visit_id": "V10", "customer_id": "C10", "customer_name": "Vikram Joshi",  "appliance": "geyser",          "technician_id": "T3", "slot": "16:00", "area": "Uppal"},
]

# priority: lower number = served first (urgency, then waiting time)
WAITING_LIST = [
    {"customer_id": "W1", "customer_name": "Farhan Ali",   "appliance": "fridge",          "area": "Madhapur",  "priority": 1, "preferred_slots": ["09:00", "11:00"]},
    {"customer_id": "W2", "customer_name": "Meera Pillai", "appliance": "ac",              "area": "Kondapur",  "priority": 2, "preferred_slots": ["14:00", "16:00"]},
    {"customer_id": "W3", "customer_name": "Kiran Kumar",  "appliance": "washing_machine", "area": "Gachibowli","priority": 3, "preferred_slots": ["11:00"]},
    {"customer_id": "W4", "customer_name": "Shalini Rao",  "appliance": "geyser",          "area": "Begumpet",  "priority": 4, "preferred_slots": ["16:00", "09:00"]},
]

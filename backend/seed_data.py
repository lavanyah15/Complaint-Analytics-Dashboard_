# backend/seed_data.py
"""Run once to populate the database with 20 demo complaints."""

from database import SessionLocal
from models import Complaint
from datetime import datetime, timedelta
import random

AREAS = ["Anna Nagar", "T. Nagar", "Velachery", "Adyar", "Tambaram"]
TYPES = ["Road Damage", "Water Supply", "Electricity", "Garbage", "Street Light", "Sewage"]
PRIORITIES = ["High", "Medium", "Low"]
STATUSES = ["Open", "In Progress", "Closed"]
DEPTS = ["Public Works", "Water Board", "TANGEDCO", "Sanitation Dept", "TNEB"]
NAMES = [
    "Arun Kumar", "Priya Venkat", "Sundar Raj", "Meena Devi",
    "Karthik Murugan", "Lakshmi Nair", "Vijay Anand", "Deepa Selvan",
    "Ravi Shankar", "Anitha Bose"
]

db = SessionLocal()

for i in range(20):
    c = Complaint(
        citizen_name=random.choice(NAMES),
        phone_number=f"98765{str(i).zfill(5)}",
        area=random.choice(AREAS),
        complaint_type=random.choice(TYPES),
        priority_level=random.choice(PRIORITIES),
        status=random.choice(STATUSES),
        assigned_department=random.choice(DEPTS),
        complaint_description=f"Demo complaint #{i+1} — requires immediate follow-up.",
        created_at=datetime.now() - timedelta(days=random.randint(0, 30)),
    )
    db.add(c)

db.commit()
db.close()
print("✅  20 demo complaints inserted successfully.")
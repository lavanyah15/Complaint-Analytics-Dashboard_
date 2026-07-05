# backend/main.py

from fastapi import FastAPI, HTTPException, Header
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from database import engine, SessionLocal
from models import Base, Complaint
from datetime import datetime
import csv, io

try:
    from reportlab.lib.pagesizes import letter
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False

app = FastAPI()
Base.metadata.create_all(bind=engine)

# =========================
# ROLE CHECK HELPER
# =========================
VALID_ROLES = {"admin": "admin123", "viewer": "viewer123"}

def get_role(x_role: str = Header(default="viewer"),
             x_token: str = Header(default="")):
    expected = VALID_ROLES.get(x_role)
    if expected and x_token == expected:
        return x_role
    return "guest"

# =========================
# PYDANTIC MODELS
# =========================
class ComplaintCreate(BaseModel):
    citizen_name: str = Field(..., min_length=3)
    phone_number: str = Field(..., min_length=10, max_length=10)
    area: str
    complaint_type: str
    priority_level: str
    status: str = "Open"
    assigned_department: str
    complaint_description: str

class StatusUpdate(BaseModel):
    status: str

# =========================
# HOME
# =========================
@app.get("/")
def home():
    return {"message": "Complaint Dashboard API Running"}

# =========================
# GET ALL COMPLAINTS  (admin only)
# =========================
@app.get("/complaints")
def get_complaints(x_role: str = Header(default="viewer"),
                   x_token: str = Header(default="")):
    role = get_role(x_role, x_token)
    if role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")

    db = SessionLocal()
    complaints = db.query(Complaint).all()
    result = [
        {
            "id": c.id,
            "citizen_name": c.citizen_name,
            "phone_number": c.phone_number,
            "area": c.area,
            "complaint_type": c.complaint_type,
            "priority_level": c.priority_level,
            "status": c.status,
            "assigned_department": c.assigned_department,
            "complaint_description": c.complaint_description,
            "created_at": c.created_at,
        }
        for c in complaints
    ]
    db.close()
    return result

# =========================
# GET MY COMPLAINTS  (viewer — filtered by phone)
# =========================
@app.get("/my-complaints/{phone_number}")
def get_my_complaints(phone_number: str):
    db = SessionLocal()
    complaints = db.query(Complaint).filter(
        Complaint.phone_number == phone_number
    ).all()
    result = [
        {
            "id": c.id,
            "complaint_type": c.complaint_type,
            "area": c.area,
            "priority_level": c.priority_level,
            "status": c.status,
            "assigned_department": c.assigned_department,
            "complaint_description": c.complaint_description,
            "created_at": c.created_at,
        }
        for c in complaints
    ]
    db.close()
    return result

# =========================
# CREATE COMPLAINT  (viewer or admin)
# =========================
@app.post("/complaints")
def create_complaint(complaint: ComplaintCreate,
                     x_role: str = Header(default="viewer"),
                     x_token: str = Header(default="")):
    role = get_role(x_role, x_token)
    if role not in ("admin", "viewer"):
        raise HTTPException(status_code=403, detail="Login required to submit a complaint")

    db = SessionLocal()
    new_complaint = Complaint(
        citizen_name=complaint.citizen_name,
        phone_number=complaint.phone_number,
        area=complaint.area,
        complaint_type=complaint.complaint_type,
        priority_level=complaint.priority_level,
        status="Open",
        assigned_department=complaint.assigned_department,
        complaint_description=complaint.complaint_description,
        created_at=datetime.now(),
    )
    db.add(new_complaint)
    db.commit()
    db.close()
    return {"message": "Complaint submitted successfully"}

# =========================
# UPDATE STATUS  (admin only)
# =========================
@app.put("/complaints/{complaint_id}/status")
def update_status(complaint_id: int, body: StatusUpdate,
                  x_role: str = Header(default="viewer"),
                  x_token: str = Header(default="")):
    role = get_role(x_role, x_token)
    if role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")

    valid_status = ["Open", "In Progress", "Closed"]
    if body.status not in valid_status:
        raise HTTPException(status_code=400, detail="Invalid status value")

    db = SessionLocal()
    complaint = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if not complaint:
        db.close()
        raise HTTPException(status_code=404, detail="Complaint not found")

    complaint.status = body.status
    db.commit()
    db.close()
    return {"message": f"Status updated to {body.status}"}

# =========================
# EXPORT CSV  (admin only)
# =========================
@app.get("/export/csv")
def export_csv(x_role: str = Header(default="viewer"),
               x_token: str = Header(default="")):
    role = get_role(x_role, x_token)
    if role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")

    db = SessionLocal()
    complaints = db.query(Complaint).all()
    db.close()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["ID", "Citizen Name", "Phone", "Area",
                     "Complaint Type", "Priority", "Status",
                     "Department", "Description", "Created At"])
    for c in complaints:
        writer.writerow([c.id, c.citizen_name, c.phone_number, c.area,
                         c.complaint_type, c.priority_level, c.status,
                         c.assigned_department, c.complaint_description, c.created_at])
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=complaints.csv"}
    )

# =========================
# EXPORT PDF  (admin only)
# =========================
@app.get("/export/pdf")
def export_pdf(x_role: str = Header(default="viewer"),
               x_token: str = Header(default="")):
    role = get_role(x_role, x_token)
    if role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")

    if not PDF_AVAILABLE:
        raise HTTPException(status_code=501,
                            detail="PDF export requires: pip install reportlab")

    db = SessionLocal()
    complaints = db.query(Complaint).all()
    db.close()

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    styles = getSampleStyleSheet()
    elements = [Paragraph("Complaint Report", styles["Title"])]

    table_data = [["ID", "Citizen", "Area", "Type", "Priority", "Status", "Department"]]
    for c in complaints:
        table_data.append([str(c.id), c.citizen_name, c.area,
                           c.complaint_type, c.priority_level, c.status,
                           c.assigned_department])

    t = Table(table_data, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#6366f1")),
        ("TEXTCOLOR",  (0, 0), (-1, 0), colors.white),
        ("FONTNAME",   (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE",   (0, 0), (-1, -1), 8),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.whitesmoke, colors.white]),
        ("GRID",       (0, 0), (-1, -1), 0.3, colors.grey),
        ("VALIGN",     (0, 0), (-1, -1), "MIDDLE"),
    ]))
    elements.append(t)
    doc.build(elements)

    buffer.seek(0)
    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=complaints.pdf"}
    )
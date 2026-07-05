# frontend/app.py

import streamlit as st
import requests
import pandas as pd
import plotly.express as px
from datetime import datetime

# =========================
# PAGE CONFIG
# =========================
st.set_page_config(
    page_title="Complaint Dashboard",
    layout="wide",
    initial_sidebar_state="expanded",
)

# =========================
# CUSTOM CSS
# =========================
st.markdown("""
<style>
.stApp { background: linear-gradient(to right, #eef2f3, #dfe9f3); font-family: 'Segoe UI', sans-serif; }

.main-title {
    font-size: 36px; font-weight: 800; text-align: center;
    color: #1e293b; margin-bottom: 24px;
}
.role-badge-admin  { background:#dcfce7; color:#166534; padding:5px 14px; border-radius:20px; font-size:13px; font-weight:700; display:inline-block; }
.role-badge-viewer { background:#eff6ff; color:#1e3a8a; padding:5px 14px; border-radius:20px; font-size:13px; font-weight:700; display:inline-block; }

div[data-testid="stMetric"] {
    background:white; padding:20px; border-radius:18px;
    text-align:center; box-shadow:0 4px 12px rgba(0,0,0,.12);
    border-left:8px solid #6366f1;
}

.status-card {
    padding: 16px 20px; border-radius: 14px;
    margin-bottom: 10px; font-size: 15px; font-weight: 600;
}
.status-open       { background:#fef9c3; color:#854d0e; border-left:6px solid #eab308; }
.status-inprogress { background:#dbeafe; color:#1e3a8a; border-left:6px solid #3b82f6; }
.status-closed     { background:#dcfce7; color:#166534; border-left:6px solid #22c55e; }

.high-priority-card {
    background:linear-gradient(135deg,#ffe5e5,#ffb3b3);
    padding:16px; border-radius:16px; color:#7f1d1d;
    font-size:16px; font-weight:600; margin:12px 0 16px;
    box-shadow:0 4px 12px rgba(0,0,0,.12); border-left:6px solid #dc2626;
}
.area-alert  { background:linear-gradient(135deg,#fecaca,#fca5a5); padding:16px; border-radius:16px; color:#7f1d1d; font-size:15px; font-weight:600; margin:10px 0 16px; }
.normal-area { background:linear-gradient(135deg,#dbeafe,#bfdbfe); padding:16px; border-radius:16px; color:#1e3a8a; font-size:15px; font-weight:600; margin:10px 0 16px; }

.info-box { background:white; border-radius:14px; padding:18px 22px; margin-bottom:12px; box-shadow:0 2px 8px rgba(0,0,0,.08); }
</style>
""", unsafe_allow_html=True)

# =========================
# SESSION STATE INIT
# =========================
if "role" not in st.session_state:
    st.session_state.role = None
if "viewer_phone" not in st.session_state:
    st.session_state.viewer_phone = ""

# =========================
# SIDEBAR — LOGIN
# =========================
st.sidebar.markdown("## 🔐 Login")

if st.session_state.role is None:
    role_choice = st.sidebar.selectbox("Select role", ["viewer", "admin"])
    token_input = st.sidebar.text_input("Enter password", type="password",
                                         placeholder="Enter your password")

    if role_choice == "viewer":
        st.sidebar.caption("Password: viewer123")
    else:
        st.sidebar.caption("Password: admin123")

    VALID = {"admin": "admin123", "viewer": "viewer123"}

    if st.sidebar.button("Login", use_container_width=True):
        if VALID.get(role_choice) == token_input:
            st.session_state.role = role_choice
            st.rerun()
        else:
            st.sidebar.error("Wrong password. Try again.")

else:
    badge = "role-badge-admin" if st.session_state.role == "admin" else "role-badge-viewer"
    label = "ADMIN" if st.session_state.role == "admin" else "CITIZEN (VIEWER)"
    st.sidebar.markdown(f'<span class="{badge}">✓ Logged in as {label}</span>',
                        unsafe_allow_html=True)
    st.sidebar.divider()
    if st.sidebar.button("Logout", use_container_width=True):
        st.session_state.role = None
        st.session_state.viewer_phone = ""
        st.rerun()

# =========================
# NOT LOGGED IN — LANDING
# =========================
if st.session_state.role is None:
    st.markdown('<div class="main-title">🏛️ Citizen Complaint Portal</div>', unsafe_allow_html=True)
    st.info("Please login from the sidebar to continue.")
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("""
        <div class="info-box">
            <h4>👤 For Citizens (Viewer)</h4>
            <p style="color:#475569;margin-top:8px">
            • Submit a new complaint<br>
            • Track your own complaints<br>
            • View current status updates
            </p>
        </div>
        """, unsafe_allow_html=True)
    with col2:
        st.markdown("""
        <div class="info-box">
            <h4>🛡️ For Municipality Admin</h4>
            <p style="color:#475569;margin-top:8px">
            • View all complaints<br>
            • Update complaint status<br>
            • Analytics dashboard &amp; exports
            </p>
        </div>
        """, unsafe_allow_html=True)
    st.stop()

# =========================
# ██████  VIEWER PORTAL  ██████
# =========================
if st.session_state.role == "viewer":

    st.markdown('<div class="main-title">📋 Citizen Complaint Portal</div>',
                unsafe_allow_html=True)

    tab1, tab2 = st.tabs(["➕ Submit a Complaint", "🔍 Track My Complaints"])

    # ── TAB 1: SUBMIT ──
    with tab1:
        st.subheader("Submit a New Complaint")
        st.caption("Fill in your details below. Your complaint will be assigned to the relevant department.")

        with st.form("citizen_form", clear_on_submit=True):
            col_a, col_b = st.columns(2)
            with col_a:
                name  = st.text_input("Your full name *")
                phone = st.text_input("Phone number * (10 digits)")
                area  = st.text_input("Your area * (e.g. Anna Nagar, Velachery, T. Nagar)")
            with col_b:
                ctype = st.selectbox("Complaint type *",
                    ["Road Damage", "Water Supply", "Electricity",
                     "Garbage", "Street Light", "Sewage", "Other"])
                priority = st.selectbox("How urgent is this?",
                    ["High", "Medium", "Low"])
                dept = st.selectbox("Department (auto-suggested)",
                    ["Public Works", "Water Board", "TANGEDCO",
                     "Sanitation Dept", "TNEB", "Other"])
            desc = st.text_area("Describe the issue in detail *", height=120)
            submitted = st.form_submit_button("Submit Complaint", use_container_width=True)

        if submitted:
            errors = []
            if len(name.strip()) < 3:
                errors.append("Name must be at least 3 characters.")
            if not phone.isdigit() or len(phone) != 10:
                errors.append("Phone number must be exactly 10 digits.")
            if not area.strip():
                errors.append("Please enter your area.")
            if not desc.strip():
                errors.append("Please describe the issue.")

            if errors:
                for e in errors:
                    st.error(e)
            else:
                payload = {
                    "citizen_name": name.strip(),
                    "phone_number": phone.strip(),
                    "area": area.strip(),
                    "complaint_type": ctype,
                    "priority_level": priority,
                    "status": "Open",
                    "assigned_department": dept,
                    "complaint_description": desc.strip(),
                }
                resp = requests.post(
                    "http://127.0.0.1:8000/complaints",
                    json=payload,
                    headers={"x-role": "viewer", "x-token": "viewer123"}
                )
                if resp.status_code == 200:
                    st.success("✅ Complaint submitted successfully! Note your phone number to track it.")
                    st.session_state.viewer_phone = phone.strip()
                else:
                    st.error(f"Error: {resp.json().get('detail', 'Something went wrong.')}")

    # ── TAB 2: TRACK ──
    with tab2:
        st.subheader("Track Your Complaints")
        st.caption("Enter the phone number you used when submitting the complaint.")

        phone_track = st.text_input("Your phone number",
                                     value=st.session_state.viewer_phone,
                                     placeholder="10-digit number")
        search_btn = st.button("Search")

        if search_btn and phone_track:
            if not phone_track.isdigit() or len(phone_track) != 10:
                st.error("Enter a valid 10-digit phone number.")
            else:
                resp = requests.get(
                    f"http://127.0.0.1:8000/my-complaints/{phone_track}"
                )
                if resp.status_code == 200:
                    records = resp.json()
                    if not records:
                        st.warning("No complaints found for this phone number.")
                    else:
                        st.success(f"Found {len(records)} complaint(s) for your number.")
                        for r in records:
                            status = r["status"]
                            if status == "Open":
                                css = "status-open"
                                icon = "🟡"
                            elif status == "In Progress":
                                css = "status-inprogress"
                                icon = "🔵"
                            else:
                                css = "status-closed"
                                icon = "🟢"

                            st.markdown(f"""
                            <div class="status-card {css}">
                                {icon} <strong>#{r['id']} — {r['complaint_type']}</strong>
                                &nbsp;&nbsp;|&nbsp;&nbsp; Status: <strong>{status}</strong>
                                &nbsp;&nbsp;|&nbsp;&nbsp; Area: {r['area']}
                                &nbsp;&nbsp;|&nbsp;&nbsp; Priority: {r['priority_level']}<br>
                                <span style="font-weight:400;font-size:13px;margin-top:4px;display:block">
                                    {r['complaint_description']}
                                </span>
                                <span style="font-size:12px;opacity:.7">
                                    Assigned to: {r['assigned_department']}
                                </span>
                            </div>
                            """, unsafe_allow_html=True)
                else:
                    st.error("Could not fetch complaints. Make sure the backend is running.")


# =========================
# ██████  ADMIN PORTAL  ██████
# =========================
elif st.session_state.role == "admin":

    st.markdown('<div class="main-title">🛡️ Admin — Complaint Management</div>',
                unsafe_allow_html=True)

    ADMIN_HEADERS = {"x-role": "admin", "x-token": "admin123"}

    @st.cache_data(ttl=15)
    def fetch_all():
        try:
            r = requests.get("http://127.0.0.1:8000/complaints",
                             headers=ADMIN_HEADERS, timeout=5)
            r.raise_for_status()
            return pd.DataFrame(r.json())
        except Exception as e:
            st.error(f"Cannot reach API: {e}")
            return pd.DataFrame()

    df = fetch_all()

    # Sidebar filters
    st.sidebar.header("🔍 Filters")
    if not df.empty:
        status_f   = st.sidebar.multiselect("Status",
                         df["status"].unique(),
                         default=list(df["status"].unique()))
        priority_f = st.sidebar.multiselect("Priority",
                         df["priority_level"].unique(),
                         default=list(df["priority_level"].unique()))
        area_f     = st.sidebar.multiselect("Area",
                         df["area"].unique(),
                         default=list(df["area"].unique()))
        fdf = df[
            df["status"].isin(status_f) &
            df["priority_level"].isin(priority_f) &
            df["area"].isin(area_f)
        ]
    else:
        fdf = df

    tab_a, tab_b, tab_c = st.tabs(["📊 Analytics", "📋 All Complaints", "⚙️ Update Status"])

    # ── TAB A: ANALYTICS ──
    with tab_a:
        if fdf.empty:
            st.warning("No data available.")
        else:
            col1, col2, col3, col4 = st.columns(4)
            with col1: st.metric("Total",       len(fdf))
            with col2: st.metric("Open",        len(fdf[fdf["status"] == "Open"]))
            with col3: st.metric("In Progress", len(fdf[fdf["status"] == "In Progress"]))
            with col4: st.metric("Closed",      len(fdf[fdf["status"] == "Closed"]))

            st.divider()
            c1, c2 = st.columns(2)
            with c1:
                st.subheader("Status distribution")
                fig = px.pie(fdf, names="status", hole=0.4,
                             color_discrete_sequence=px.colors.qualitative.Pastel)
                st.plotly_chart(fig, use_container_width=True)
            with c2:
                st.subheader("Priority breakdown")
                fig2 = px.bar(
                    fdf.groupby(["priority_level", "status"]).size().reset_index(name="count"),
                    x="priority_level", y="count", color="status", barmode="group",
                    color_discrete_sequence=px.colors.qualitative.Set2
                )
                st.plotly_chart(fig2, use_container_width=True)

            st.subheader("Complaints by area & department")
            fig3 = px.bar(
                fdf, x="area", color="assigned_department", barmode="group",
                hover_data=["complaint_type", "priority_level", "status"],
                labels={"area": "Area", "assigned_department": "Department"}
            )
            fig3.update_layout(
                xaxis_tickangle=-35,
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)"
            )
            st.plotly_chart(fig3, use_container_width=True)

            st.subheader("Smart insights")
            top_list      = ", ".join(fdf["complaint_type"].mode())
            high_priority = len(fdf[fdf["priority_level"] == "High"])
            area_counts   = fdf["area"].value_counts()
            max_count     = area_counts.max()

            st.info(f"Most common complaint types: **{top_list}**")
            st.markdown(
                f'<div class="high-priority-card">⚠️ {high_priority} high-priority complaints need immediate attention.</div>',
                unsafe_allow_html=True)
            if max_count > 1:
                top_areas = ", ".join(area_counts[area_counts == max_count].index.tolist())
                st.markdown(f'<div class="area-alert">📍 Most affected area(s): {top_areas}</div>',
                            unsafe_allow_html=True)
            else:
                st.markdown('<div class="normal-area">✅ All areas have similar complaint counts.</div>',
                            unsafe_allow_html=True)

            # ── EXPORT ──
            st.subheader("Export reports")
            e1, e2 = st.columns(2)
            with e1:
                csv_bytes = fdf.to_csv(index=False).encode("utf-8")
                st.download_button(
                    "⬇️ Download CSV",
                    data=csv_bytes,
                    file_name=f"complaints_{datetime.now().strftime('%Y%m%d')}.csv",
                    mime="text/csv",
                    use_container_width=True
                )
            with e2:
                pdf_resp = requests.get(
                    "http://127.0.0.1:8000/export/pdf",
                    headers=ADMIN_HEADERS,
                    timeout=10
                )
                if pdf_resp.status_code == 200:
                    st.download_button(
                        "⬇️ Download PDF",
                        data=pdf_resp.content,
                        file_name=f"complaints_{datetime.now().strftime('%Y%m%d')}.pdf",
                        mime="application/pdf",
                        use_container_width=True
                    )
                else:
                    st.error("PDF export failed. Run: pip install reportlab")

    # ── TAB B: ALL COMPLAINTS ──
    with tab_b:
        st.subheader("All complaint records")
        if not fdf.empty:
            st.dataframe(fdf, use_container_width=True)
        else:
            st.warning("No records found.")

    # ── TAB C: UPDATE STATUS ──
    with tab_c:
        st.subheader("Update Complaint Status")
        st.caption("Change the status of any complaint — the citizen will see this when they track their complaint.")

        if df.empty:
            st.warning("No complaints loaded.")
        else:
            complaint_options = {
                f"#{row['id']} — {row['citizen_name']} | {row['complaint_type']} | {row['area']} | Current: {row['status']}": row['id']
                for _, row in df.iterrows()
            }
            selected_label = st.selectbox("Select complaint",
                                           list(complaint_options.keys()))
            selected_id    = complaint_options[selected_label]

            current_row = df[df["id"] == selected_id].iloc[0]
            new_status  = st.selectbox(
                "Set new status",
                ["Open", "In Progress", "Closed"],
                index=["Open", "In Progress", "Closed"].index(current_row["status"])
            )

            if st.button("Update Status"):
                resp = requests.put(
                    f"http://127.0.0.1:8000/complaints/{selected_id}/status",
                    json={"status": new_status},
                    headers=ADMIN_HEADERS
                )
                if resp.status_code == 200:
                    st.success(f"✅ Complaint #{selected_id} updated to **{new_status}**")
                    st.cache_data.clear()
                    st.rerun()
                else:
                    st.error(f"Failed: {resp.json().get('detail')}")
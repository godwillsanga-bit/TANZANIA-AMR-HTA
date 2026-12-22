from datetime import datetime
import hashlib
import io
import sqlite3
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="Tanzania One Health AMR HTA DSS | HEPIA Consultancy",
    page_icon="🇹🇿",
    layout="wide",
    initial_sidebar_state="collapsed",
,
)

DB_PATH = "tanzania_amr_hta.db"


def hash_pwd(password: str) -> str:
  return hashlib.sha256(password.encode("utf-8")).hexdigest()


def init_db():
  conn = sqlite3.connect(DB_PATH)
  cur = conn.cursor()

  cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            username TEXT PRIMARY KEY,
            password_hash TEXT NOT NULL,
            full_name TEXT NOT NULL,
            organization TEXT NOT NULL,
            role TEXT NOT NULL,
            assigned_facility TEXT
        )
    """)

  cur.execute("""
        CREATE TABLE IF NOT EXISTS facilities (
            facility_id INTEGER PRIMARY KEY AUTOINCREMENT,
            facility_name TEXT UNIQUE NOT NULL,
            region TEXT NOT NULL,
            tier TEXT NOT NULL,
            catchment_pop REAL NOT NULL,
            livestock_herd REAL NOT NULL,
            annual_susc_cases REAL NOT NULL,
            annual_res_cases REAL NOT NULL,
            susc_cost_tzs REAL NOT NULL,
            res_cost_tzs REAL NOT NULL,
            updated_by TEXT,
            updated_at TEXT
        )
    """)

  cur.execute("""
        CREATE TABLE IF NOT EXISTS audit_log (
            log_id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            username TEXT NOT NULL,
            organization TEXT NOT NULL,
            action TEXT NOT NULL,
            details TEXT NOT NULL
        )
    """)

  cur.execute("SELECT COUNT(*) FROM users")
  if cur.fetchone()[0] == 0:
    seed_users = [
        (
            "hepia_admin",
            hash_pwd("HEPIA2026"),
            "Lead Health Economist",
            "HEPIA Consultancy",
            "Admin",
            "ALL",
        ),
        (
            "moh_tanzania",
            hash_pwd("MOH2026"),
            "NAP-AMR Coordinator",
            "Ministry of Health (MoH)",
            "Executive",
            "ALL",
        ),
        (
            "cdc_who_partner",
            hash_pwd("PARTNER2026"),
            "AMR Technical Advisor",
            "CDC / WHO Country Office",
            "Executive",
            "ALL",
        ),
        (
            "dodoma_rrh",
            hash_pwd("DODOMA2026"),
            "Hospital Pharmacist & AMS Lead",
            "Dodoma Regional Referral Hospital",
            "Facility",
            "Dodoma Regional Referral Hospital",
        ),
        (
            "mnh_dar",
            hash_pwd("MNH2026"),
            "Clinical Microbiologist",
            "Muhimbili National Hospital (MNH)",
            "Facility",
            "Muhimbili National Hospital (MNH)",
        ),
    ]
    cur.executemany("INSERT INTO users VALUES (?, ?, ?, ?, ?, ?)", seed_users)

  cur.execute("SELECT COUNT(*) FROM facilities")
  if cur.fetchone()[0] == 0:
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    seed_facs = [
        (
            "Dodoma Regional Referral Hospital",
            "Dodoma",
            "Regional Referral",
            18000,
            6000,
            3240,
            2340,
            262200,
            1131600,
            "hepia_admin",
            now,
        ),
        (
            "Muhimbili National Hospital (MNH)",
            "Dar es Salaam",
            "National/Zonal",
            35000,
            4000,
            6300,
            4900,
            285000,
            1250000,
            "hepia_admin",
            now,
        ),
        (
            "Bugando Medical Centre (BMC)",
            "Mwanza",
            "National/Zonal",
            28000,
            5000,
            5040,
            3780,
            270000,
            1180000,
            "hepia_admin",
            now,
        ),
        (
            "Kilimanjaro Christian Medical Centre (KCMC)",
            "Kilimanjaro",
            "National/Zonal",
            24000,
            4500,
            4320,
            3120,
            265000,
            1150000,
            "hepia_admin",
            now,
        ),
    ]
    cur.executemany(
        """
            INSERT INTO facilities (
                facility_name, region, tier, catchment_pop, livestock_herd,
                annual_susc_cases, annual_res_cases, susc_cost_tzs, res_cost_tzs,
                updated_by, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        seed_facs,
    )
    cur.execute(
        "INSERT INTO audit_log (timestamp, username, organization, action,"
        " details) VALUES (?, ?, ?, ?, ?)",
        (
            now,
            "hepia_admin",
            "HEPIA Consultancy",
            "SYSTEM_INIT",
            "Initialized Tanzania One Health AMR HTA database with 4 pilot"
            " facilities.",
        ),
    )

  conn.commit()
  conn.close()


def log_action(username: str, org: str, action: str, details: str):
  conn = sqlite3.connect(DB_PATH)
  cur = conn.cursor()
  now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
  cur.execute(
      "INSERT INTO audit_log (timestamp, username, organization, action,"
      " details) VALUES (?, ?, ?, ?, ?)",
      (now, username, org, action, details),
  )
  conn.commit()
  conn.close()


def load_facilities_df() -> pd.DataFrame:
  conn = sqlite3.connect(DB_PATH)
  df = pd.read_sql_query(
      "SELECT * FROM facilities ORDER BY facility_name", conn
  )
  conn.close()
  return df


def load_audit_df() -> pd.DataFrame:
  conn = sqlite3.connect(DB_PATH)
  df = pd.read_sql_query(
      "SELECT timestamp AS Timestamp, username AS User, organization AS"
      " Organization, action AS Action, details AS Details FROM audit_log ORDER"
      " BY log_id DESC LIMIT 100",
      conn,
  )
  conn.close()
  return df


init_db()


def login_screen():
  st.markdown("## 🇹🇿 Tanzania One Health AMR HTA — Decision Support System")
  st.caption(
      "Developed by HEPIA Consultancy | Aligned with Tanzania NAP-AMR, iDSI"
      " Reference Case & CHEERS 2022"
  )

  col1, col2 = st.columns([1.1, 1])
  with col1:
    with st.form("login_form"):
      st.subheader("Institutional Sign In")
      username = st.text_input("Username", placeholder="e.g., moh_tanzania")
      password = st.text_input("Password", type="password")
      submitted = st.form_submit_button("Sign In", use_container_width=True)

      if submitted:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute(
            "SELECT username, password_hash, full_name, organization, role,"
            " assigned_facility FROM users WHERE username = ?",
            (username.strip(),),
        )
        row = cur.fetchone()
        conn.close()

        if row and row[1] == hash_pwd(password):
          st.session_state["user"] = {
              "username": row[0],
              "full_name": row[2],
              "organization": row[3],
              "role": row[4],
              "assigned_facility": row[5],
          }
          log_action(
              row[0],
              row[3],
              "USER_LOGIN",
              f"Signed into portal ({row[4]} role).",
          )
          st.rerun()
        else:
          st.error("Invalid username or password.")

  with col2:
    st.info("""
            **Institutional Demo Accounts:**
            * **HEPIA Admin:** `hepia_admin` / `HEPIA2026`
            * **Ministry of Health (MoH):** `moh_tanzania` / `MOH2026`
            * **CDC / WHO Partner:** `cdc_who_partner` / `PARTNER2026`
            * **Dodoma RRH (Hospital):** `dodoma_rrh` / `DODOMA2026`
            * **Muhimbili (MNH):** `mnh_dar` / `MNH2026`
            """)


if "user" not in st.session_state:
  login_screen()
  st.stop()

user = st.session_state["user"]

INTERVENTIONS = {
    "IPC Bundle": {
        "rr": 0.72,
        "cost_person": 6.8,
        "cost_animal": 0.0,
        "spillover_red": 0.00,
        "fixed_cost": 14000.0,
    },
    "Hospital AMS": {
        "rr": 0.68,
        "cost_person": 8.5,
        "cost_animal": 0.0,
        "spillover_red": 0.00,
        "fixed_cost": 16500.0,
    },
    "Rapid Diagnostics": {
        "rr": 0.64,
        "cost_person": 13.2,
        "cost_animal": 0.0,
        "spillover_red": 0.00,
        "fixed_cost": 24000.0,
    },
    "Veterinary Biosecurity": {
        "rr": 0.84,
        "cost_person": 0.0,
        "cost_animal": 3.2,
        "spillover_red": 0.45,
        "fixed_cost": 18000.0,
    },
    "Integrated One Health": {
        "rr": 0.54,
        "cost_person": 19.5,
        "cost_animal": 3.2,
        "spillover_red": 0.65,
        "fixed_cost": 36000.0,
    },
}

DEFAULT_SCALING_TIERS = pd.DataFrame([
    {
        "Facility Tier": "National & Zonal Referral Hospitals",
        "Total Facilities": 6,
        "Target Coverage (%)": 100.0,
        "Avg. Annual Cohort / Facility": 35000,
    },
    {
        "Facility Tier": "Regional Referral Hospitals (26 Regions)",
        "Total Facilities": 28,
        "Target Coverage (%)": 85.0,
        "Avg. Annual Cohort / Facility": 18000,
    },
    {
        "Facility Tier": "District & Council Hospitals",
        "Total Facilities": 184,
        "Target Coverage (%)": 50.0,
        "Avg. Annual Cohort / Facility": 8000,
    },
    {
        "Facility Tier": "Zonal Veterinary & Abattoir Hubs",
        "Total Facilities": 12,
        "Target Coverage (%)": 75.0,
        "Avg. Annual Cohort / Facility": 5000,
    },
])


def run_markov_model(params: dict) -> dict:
  horizon = 10
  cohort = float(params["cohort"])
  herd = float(params["herd"])
  disc_c, disc_e = 0.03, 0.03
  societal = params["perspective"] == "Societal (One Health)"

  p_s_is = float(params["p_s_is"])
  p_s_ir_sq = float(params["p_s_ir"])

from datetime import datetime
import hashlib, io, sqlite3
import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Tanzania AMR HTA DSS",
    page_icon="🇹🇿",
    layout="wide",
    initial_sidebar_state="collapsed",
)
DB = "amr_hta.db"


def hp(p):
  return hashlib.sha256(p.encode()).hexdigest()


def init_db():
  c = sqlite3.connect(DB)
  cur = c.cursor()
  cur.execute(
      "CREATE TABLE IF NOT EXISTS users(u TEXT PRIMARY KEY, p TEXT, name TEXT,"
      " org TEXT, role TEXT, fac TEXT)"
  )
  cur.execute(
      "CREATE TABLE IF NOT EXISTS facs(name TEXT PRIMARY KEY, reg TEXT, tier"
      " TEXT, pop REAL, herd REAL, susc REAL, res REAL, cs REAL, cr REAL, by"
      " TEXT, at TEXT)"
  )
  cur.execute(
      "CREATE TABLE IF NOT EXISTS logs(id INTEGER PRIMARY KEY AUTOINCREMENT, ts"
      " TEXT, u TEXT, org TEXT, act TEXT, det TEXT)"
  )
  if cur.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
    cur.executemany(
        "INSERT INTO users VALUES(?,?,?,?,?,?)",
        [
            (
                "hepia_admin",
                hp("HEPIA2026"),
                "Lead Health Economist",
                "HEPIA Consultancy",
                "Admin",
                "ALL",
            ),
            (
                "moh_tanzania",
                hp("MOH2026"),
                "NAP-AMR Coordinator",
                "Ministry of Health",
                "Executive",
                "ALL",
            ),
            (
                "cdc_who_partner",
                hp("PARTNER2026"),
                "AMR Advisor",
                "CDC / WHO",
                "Executive",
                "ALL",
            ),
            (
                "dodoma_rrh",
                hp("DODOMA2026"),
                "Hospital Pharmacist",
                "Dodoma Regional Referral Hospital",
                "Facility",
                "Dodoma Regional Referral Hospital",
            ),
            (
                "mnh_dar",
                hp("MNH2026"),
                "Clinical Microbiologist",
                "Muhimbili National Hospital",
                "Facility",
                "Muhimbili National Hospital",
            ),
        ],
    )
  if cur.execute("SELECT COUNT(*) FROM facs").fetchone()[0] == 0:
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    cur.executemany(
        "INSERT INTO facs VALUES(?,?,?,?,?,?,?,?,?,?,?)",
        [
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
                "Muhimbili National Hospital",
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
                "Bugando Medical Centre",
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
                "KCMC Referral Hospital",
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
        ],
    )
    cur.execute(
        "INSERT INTO logs(ts,u,org,act,det) VALUES(?,?,?,?,?)",
        (
            now,
            "hepia_admin",
            "HEPIA",
            "INIT",
            "Loaded 4 Tanzania pilot hospitals",
        ),
    )
  c.commit()
  c.close()


init_db()

if "usr" not in st.session_state:
  st.title("🇹🇿 Tanzania One Health AMR HTA DSS")
  st.caption(
      "HEPIA Consultancy | NAP-AMR, iDSI Reference Case & CHEERS 2022"
      " Compliant"
  )
  u_in = st.text_input("Username", placeholder="hepia_admin")
  p_in = st.text_input("Password", type="password")
  if st.button("Sign In", type="primary"):
    c = sqlite3.connect(DB)
    row = c.execute(
        "SELECT u,p,name,org,role,fac FROM users WHERE u=?", (u_in.strip(),)
    ).fetchone()
    c.close()
    if row and row[1] == hp(p_in):
      st.session_state["usr"] = {
          "u": row[0],
          "name": row[2],
          "org": row[3],
          "role": row[4],
          "fac": row[5],
      }
      st.rerun()
    else:
      st.error("Invalid username or password")
  st.info(
      "**Demo Logins:** `hepia_admin` / `HEPIA2026` | `moh_tanzania` /"
      " `MOH2026` | `cdc_who_partner` / `PARTNER2026` | `dodoma_rrh` /"
      " `DODOMA2026`"
  )
  st.stop()

usr = st.session_state["usr"]
PKGS = {
    "IPC Bundle": (0.72, 6.8, 0.0, 0.00, 14000.0),
    "Hospital AMS": (0.68, 8.5, 0.0, 0.00, 16500.0),
    "Rapid Diagnostics": (0.64, 13.2, 0.0, 0.00, 24000.0),
    "Veterinary Biosecurity": (0.84, 0.0, 3.2, 0.45, 18000.0),
    "Integrated One Health": (0.54, 19.5, 3.2, 0.65, 36000.0),
}


def run_markov(pop, herd, ps, pr, rr, cp, ca, sr, fc, mis, mir, soc, met, wtp):
  pr_int = min(0.95, pr * rr * (1 - 0.1 * sr))
  prog = pop * cp + herd * ca + fc
  prod = 580.0 if soc else 0.0
  live = 42000.0 * sr if soc else 0.0
  s0, is0, ir0, r0, d0 = pop, 0.0, 0.0, 0.0, 0.0
  s1, is1, ir1, r1, d1 = pop, 0.0, 0.0, 0.0, 0.0
  dalys, qalys, c_disc, c_undisc = 0.0, 0.0, 0.0, 0.0
  rows = []
  for t in range(1, 11):
    ns0, ni0, nr0 = (
        max(0.0, s0 * (0.988 - ps - pr)),
        s0 * ps,
        s0 * pr,
    )
    s0, is0, ir0, r0, d0 = (
        ns0 + r0 * 0.1,
        ni0,
        nr0,
        r0 * 0.888 + is0 * 0.943 + ir0 * 0.748,
        d0 + s0 * 0.012 + is0 * 0.057 + ir0 * 0.252 + r0 * 0.012,
    )
    ns1, ni1, nr1 = (
        max(0.0, s1 * (0.988 - ps - pr_int)),
        s1 * ps,
        s1 * pr_int,
    )
    s1, is1, ir1, r1, d1 = (
        ns1 + r1 * 0.1,
        ni1,
        nr1,
        r1 * 0.888 + is1 * 0.943 + ir1 * 0.748,
        d1 + s1 * 0.012 + is1 * 0.057 + ir1 * 0.252 + r1 * 0.012,
    )
    df = 1.0 / (1.03 ** (t - 0.5))
    da = ((ir0 * 4.8 + is0 * 0.45) - (ir1 * 4.8 + is1 * 0.45)) * df
    qg = (
        (s1 * 0.88 + is1 * 0.72 + ir1 * 0.5 + r1 * 0.88)
        - (s0 * 0.88 + is0 * 0.72 + ir0 * 0.5 + r0 * 0.88)
    ) * df
    off = (
        (is0 * mis + ir0 * (mir + prod)) - (is1 * mis + ir1 * (mir + prod))
    ) + live
    nu = prog - off
    nd = nu * df
    dalys += da
    qalys += qg
    c_disc += nd
    c_undisc += nu
    rows.append({
        "Year": f"Yr {t:02d}",
        "Ir_SQ": round(ir0, 1),
        "Ir_Int": round(ir1, 1),
        "DALYs": round(da, 1),
        "Prog_USD": round(prog, 1),
        "Offsets_USD": round(off, 1),
        "Net_USD": round(nu, 1),
    })
  eff = dalys if met == "DALYs Averted" else qalys
  return {
      "cd": c_disc,
      "cu": c_undisc,
      "dalys": dalys,
      "eff": eff,
      "icer": c_disc / dalys if dalys > 0 else 0.0,
      "nmb": eff * wtp - c_disc,
      "df": pd.DataFrame(rows),
  }


st.title("🇹🇿 Tanzania One Health AMR HTA DSS")
st.caption(f"User: **{usr['name']}** | {usr['org']} (`{usr['role']}`)")
if st.button("🚪 Sign Out"):
  del st.session_state["usr"]
  st.rerun()

c = sqlite3.connect(DB)
all_df = pd.read_sql_query("SELECT * FROM facs", c)
c.close()

opts = (
    [usr["fac"]]
    if usr["role"] == "Facility"
    else ["ALL FACILITIES"] + all_df["name"].tolist()
)
c1, c2 = st.columns(2)
scope = c1.selectbox("🏥 Facility Scope", opts)
pkg = c1.selectbox("💊 Intervention", list(PKGS.keys()), index=4)
curr = c1.selectbox("💱 Currency", ["TZS", "USD"])
persp = c2.selectbox(
    "🌐 Perspective", ["Societal (One Health)", "Healthcare Payer"]
)
met = c2.selectbox("📊 Metric", ["DALYs Averted", "QALYs Gained"])
fx = c2.number_input("BoT FX (TZS/USD)", value=2760, step=10)

sub = all_df if scope == "ALL FACILITIES" else all_df[all_df["name"] == scope]
pop, herd = float(sub["pop"].sum()), float(sub["herd"].sum())
susc, res_c = float(sub["susc"].sum()), float(sub["res"].sum())
ps, pr = np.clip(susc / max(1, pop), 0.01, 0.6), np.clip(
    res_c / max(1, pop), 0.01, 0.5
)
mis = float((sub["susc"] * sub["cs"]).sum() / max(1, susc)) / fx
mir = float((sub["res"] * sub["cr"]).sum() / max(1, res_c)) / fx
rr, cp, ca, sr, fc = PKGS[pkg]
soc = persp == "Societal (One Health)"

r = run_markov(
    pop, herd, ps, pr, rr, cp, ca, sr, fc * len(sub), mis, mir, soc, met, 1250
)
rng = np.random.default_rng(42)
psa_nmb = [
    run_markov(
        pop,
        herd,
        ps,
        np.clip(pr + rng.normal(0, 0.02), 0.02, 0.45),
        np.clip(rr * np.exp(rng.normal(0, 0.12)), 0.25, 0.98),
        cp,
        ca,
        sr,
        fc * len(sub),
        mis,
        mir * np.exp(rng.normal(0, 0.15)),
        soc,
        met,
        1250,
    )["nmb"]
    for _ in range(300)
]
prob = np.mean([x > 0 for x in psa_nmb]) * 100


def fmt(v):
  return f"TZS {v*fx:,.0f}" if curr == "TZS" else f"${v:,.1f}"


st.divider()
m1, m2, m3 = st.columns(3)
m1.metric("10-Yr Inc. Cost", fmt(r["cd"]))
m2.metric(f"10-Yr {met}", f"{r['eff']:,.1f}")
m3.metric("ICER / DALY", fmt(r["icer"]))
m4, m5 = st.columns(2)
m4.metric("Net Monetary Benefit", fmt(r["nmb"]))
m5.metric("Prob. Cost-Effective", f"{prob:.1f}%")

st.divider()
sec = st.radio(
    "Module",
    ["1. Facilities", "2. Frontier", "3. 10-Yr Markov", "4. Export"],
    horizontal=True,
)

if sec == "1. Facilities":
  st.table(sub[["name", "reg", "tier", "pop", "res", "cr"]])
  if usr["role"] != "Executive":
    txt = st.text_area(
        "Paste Excel rows (Name, Region, Tier, Pop, Herd, Susc, Res, Susc_TZS,"
        " Res_TZS)"
    )

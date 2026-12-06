"""MARKETING HQ — Streamlit Cloud Entrypoint wrapping the existing multi-agent backend."""

from __future__ import annotations

import asyncio
import hmac
import importlib
import os
import streamlit as st
import streamlit.components.v1 as components

from app.agents.employees import (
    chat_with_employee,
    discuss_approval_request,
    execute_employee_assignment,
    run_office_collaboration,
    run_virtual_meeting,
    seed_permanent_employees,
)
from app.config import RBAC_ROLES, settings
from app.db.database import init_db
from app.db.repository import Repository
from app.db.zeus_loader import ensure_zeus_workspace, get_zeus_market_portfolio, get_zeus_sales_analytics
from app.integrations.adapters import get_all_integration_statuses
from app.orchestrator.engine import OrchestratorEngine
from app.services.country_discovery import TARGET_CATEGORY_OPTIONS, run_country_ivf_discovery
import app.services.marketing_analysis as _marketing_analysis_mod
import app.services.social_audit as _social_audit_mod

importlib.reload(_marketing_analysis_mod)
run_marketing_analysis_and_development = _marketing_analysis_mod.run_marketing_analysis_and_development
importlib.reload(_social_audit_mod)
RECOMMENDED_CONTENT_QUEUE = _social_audit_mod.RECOMMENDED_CONTENT_QUEUE
ZEUS_SOCIAL_CHANNELS = _social_audit_mod.ZEUS_SOCIAL_CHANNELS
auto_run_daily_social_check_if_due = _social_audit_mod.auto_run_daily_social_check_if_due
get_daily_social_checks = _social_audit_mod.get_daily_social_checks
run_social_media_audit = _social_audit_mod.run_social_media_audit

st.set_page_config(
    page_title="MARKETING HQ — Virtual AI Marketing Office",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_resource
def bootstrap_backend() -> Repository:
    init_db()
    ensure_zeus_workspace()
    seed_permanent_employees()
    r = Repository()
    if not r.list_missions(company_id="comp_zeus"):
        engine = OrchestratorEngine(repo=r)
        asyncio.run(
            engine.execute_mission(
                company_id="comp_zeus",
                title="ZEUS 20-Market MDR & Weak-Market Recovery",
                objective="Expand Piezo Pulse (ZPS 26) & 1-Year Lyophilized Powder across all 20 markets under EU MDR Class IIa governance.",
            )
        )
    if not r.list_assignments(company_id="comp_zeus"):
        for eid, title, instr in [
            ("emp_alex", "Q1 20-Market Executive Growth Strategy", "Consolidate Q1 strategy across Tier 1-4 markets."),
            ("emp_daniel", "20-Market & Weak-Market Demand Analysis", "Analyze demand gaps in weak markets and Algeria."),
            ("emp_isabella", "YouTube & LinkedIn Audit Fix Proposal", "Propose YouTube/LinkedIn SEO & Carousel updates (gated)."),
            ("emp_charlotte", "EU MDR Class IIa & Approval Gate Audit", "Enforce EU MDR Class IIa & MEA >= 80% citations."),
        ]:
            asyncio.run(execute_employee_assignment(r, "comp_zeus", eid, title, instr))
    return r


repo = bootstrap_backend()


def run_async(coro):
    return asyncio.run(coro)


def has_perm(role: str, perm: str) -> bool:
    return perm in RBAC_ROLES.get(role, set())


def _get_auth_credentials() -> tuple[str, str]:
    """Read login credentials from Streamlit Secrets or env vars with initial fallback."""
    expected_user = os.getenv("APP_LOGIN_USERNAME", "sireen")
    expected_pass = os.getenv("APP_LOGIN_PASSWORD", "zeus2026")
    try:
        if "AUTH_USERNAME" in st.secrets:
            expected_user = str(st.secrets["AUTH_USERNAME"])
        if "AUTH_PASSWORD" in st.secrets:
            expected_pass = str(st.secrets["AUTH_PASSWORD"])
    except Exception:
        pass
    return expected_user, expected_pass


def _render_login_gate() -> None:
    """Require username & password before accessing MARKETING HQ."""
    if st.session_state.get("authenticated"):
        return

    st.markdown(
        """
        <style>
        [data-testid="stSidebar"] { display: none !important; }
        .stApp { background-color: #0b1220 !important; color: #f8fafc !important; }
        [data-testid="stMain"] h1, [data-testid="stMain"] h2, [data-testid="stMain"] p, [data-testid="stMain"] label {
            color: #f8fafc !important;
        }
        [data-testid="stMain"] input {
            background-color: #1e293b !important; color: #f8fafc !important; border: 1px solid #334155 !important;
        }
        [data-testid="stMain"] input::placeholder {
            color: #94a3b8 !important; opacity: 1 !important;
        }
        [data-testid="stMain"] [data-testid="stTextInput"] button {
            background-color: #1e293b !important; color: #f8fafc !important; border: 1px solid #334155 !important;
        }
        [data-testid="stMain"] [data-testid="stTextInput"] button svg {
            fill: #f8fafc !important; color: #f8fafc !important;
        }
        .stButton > button, [data-testid="stFormSubmitButton"] > button {
            background: linear-gradient(180deg, #0284c7 0%, #1d4ed8 100%) !important;
            color: #ffffff !important; border: 1px solid #38bdf8 !important; width: 100%;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
    _, col_mid, _ = st.columns([1, 1.5, 1])
    with col_mid:
        if os.path.exists("assets/zeus_virtual_office_logo.jpg"):
            st.image("assets/zeus_virtual_office_logo.jpg", use_container_width=True)
        if os.path.exists("assets/sireen_khemesh_logo.png"):
            _, sk_c, _ = st.columns([1, 1.1, 1])
            with sk_c:
                st.image("assets/sireen_khemesh_logo.png", use_container_width=True)
        st.markdown(
            '<div style="text-align:center;font-size:16px;font-weight:600;color:#93c5fd;letter-spacing:0.6px;margin:-4px 0 10px 0;">Virtual Office — Sireen Khemesh</div>',
            unsafe_allow_html=True,
        )
        st.title("MARKETING HQ")
        st.caption("ZEUS Bioscience — Virtual AI Marketing Office")
        with st.form("login_form"):
            u_in = st.text_input("Username", placeholder="Enter username")
            p_in = st.text_input("Password", type="password", placeholder="Enter password")
            submitted = st.form_submit_button("Sign In")
        if submitted:
            exp_u, exp_p = _get_auth_credentials()
            if hmac.compare_digest(u_in.strip(), exp_u) and hmac.compare_digest(p_in, exp_p):
                st.session_state["authenticated"] = True
                st.session_state["auth_user"] = u_in.strip()
                st.rerun()
            else:
                st.error("Invalid username or password.")
        st.caption("Conceived & Directed by Sireen Khemesh")
    st.stop()


_render_login_gate()


# --- Sidebar ---
with st.sidebar:
    from pathlib import Path as _Path
    if _Path("assets/zeus_virtual_office_logo.jpg").exists():
        st.image("assets/zeus_virtual_office_logo.jpg", use_container_width=True)
    if _Path("assets/sireen_khemesh_logo.png").exists():
        _, sb_sk, _ = st.columns([0.35, 1.3, 0.35])
        with sb_sk:
            st.image("assets/sireen_khemesh_logo.png", use_container_width=True)
    st.markdown(
        '<div style="text-align:center;background:#060d1a;border:1px solid rgba(56,189,248,0.28);border-radius:8px;padding:6px 10px;margin:-4px 0 10px 0;font-size:14px;font-weight:600;color:#f1f5f9;letter-spacing:0.4px;">Virtual Office — Sireen Khemesh</div>',
        unsafe_allow_html=True,
    )
    st.title("MARKETING HQ")
    st.caption("Virtual AI Marketing Agency")
    dark_mode = st.toggle("Dark Mode", value=False)

    companies = repo.list_companies()
    comp_map = {c["id"]: c for c in companies}
    workspace_options = ["global"] + [c["id"] for c in companies]

    def _fmt_ws(cid: str) -> str:
        if cid == "global":
            return "Global Overview (All Workspaces)"
        c = comp_map[cid]
        return f"{c['name']} ({c['industry']})"

    default_idx = workspace_options.index("comp_zeus") if "comp_zeus" in workspace_options else 0
    active_cid = st.selectbox("Active Workspace", workspace_options, index=default_idx, format_func=_fmt_ws)

    if active_cid != "global" and comp_map[active_cid].get("is_medtech"):
        st.markdown(
            '<div style="background:rgba(245,158,11,0.18);border:1px solid rgba(245,158,11,0.55);color:#fef3c7;padding:10px 12px;border-radius:8px;font-size:13px;font-weight:500;margin:6px 0 10px 0;">⚠️ MedTech Governance Active (MDR/IVDR)</div>',
            unsafe_allow_html=True,
        )

    nav = st.radio(
        "Navigation",
        [
            "Virtual Office",
            "CEO Office",
            "Global Markets",
            "Meetings",
            "Mission Control",
            "Approval Center",
            "CRM & Leads",
            "Knowledge Base",
            "Integrations",
            "Analytics & Audit",
        ],
    )

    role = st.selectbox(
        "CEO / RBAC Role",
        ["admin", "marketing_director", "analyst", "viewer"],
        format_func=lambda r: "Sireen (CEO / admin)" if r == "admin" else r,
    )
    st.code(f"Mode: {settings.execution_mode} ({settings.llm_provider})")
    st.caption(f"Signed in as: {st.session_state.get('auth_user', 'sireen')}")
    if st.button("Sign Out", use_container_width=True):
        st.session_state["authenticated"] = False
        st.session_state.pop("auth_user", None)
        st.rerun()
    st.caption("Conceived & Directed by Sireen Khemesh")

# Apply unified Light / Dark Theme CSS + uniform tab sizing + crisp selectbox contrast
_main_bg = "#0b1220" if dark_mode else "#f8fafc"
_main_fg = "#f1f5f9" if dark_mode else "#0f172a"
_card_bg = "#111827" if dark_mode else "#ffffff"
_card_bd = "#1e293b" if dark_mode else "#cbd5e1"
st.markdown(
    f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
    html, body, [class*="css"] {{ font-family: "Inter", -apple-system, BlinkMacSystemFont, sans-serif; }}
    .stApp {{ background-color: {_main_bg} !important; color: {_main_fg} !important; }}
    header[data-testid="stHeader"] {{ background-color: {_main_bg} !important; color: {_main_fg} !important; }}
    header[data-testid="stHeader"] * {{ color: {_main_fg} !important; }}
    [data-testid="stMain"] h1,
    [data-testid="stMain"] h2,
    [data-testid="stMain"] h3,
    [data-testid="stMain"] h4,
    [data-testid="stMain"] p,
    [data-testid="stMain"] label,
    [data-testid="stMain"] span,
    [data-testid="stMain"] li {{ color: {_main_fg}; }}
    [data-testid="stMain"] [data-baseweb="select"] > div,
    [data-testid="stMain"] [data-baseweb="select"] > div > div,
    [data-testid="stMain"] [data-baseweb="select"] span,
    [data-testid="stMain"] [data-baseweb="select"] input,
    [data-testid="stMain"] .react-aria-ComboBox [role="group"],
    [data-testid="stMain"] .react-aria-ComboBox input,
    [data-testid="stMain"] .react-aria-ComboBox button,
    [data-testid="stMain"] input,
    [data-testid="stMain"] textarea {{
        background-color: {_card_bg} !important;
        color: {_main_fg} !important;
        border-color: {_card_bd} !important;
    }}
    [data-testid="stMain"] [data-baseweb="select"] svg,
    [data-testid="stMain"] .react-aria-ComboBox svg {{ fill: {_main_fg} !important; color: {_main_fg} !important; }}
    [data-testid="stMain"] [data-baseweb="tag"],
    [data-testid="stMain"] [data-baseweb="tag"] span {{
        color: #ffffff !important;
    }}
    [data-testid="stMain"] [data-testid="stExpander"] details,
    [data-testid="stMain"] [data-testid="stExpander"] summary {{
        background-color: {_card_bg} !important;
        color: {_main_fg} !important;
        border-color: {_card_bd} !important;
    }}
    [data-testid="stMain"] [data-testid="stButtonGroup"] button[data-variant="segmented_control"],
    [data-testid="stMain"] [data-testid="stSegmentedControl"] button,
    [data-testid="stMain"] [data-testid="stBaseButton-segmented_control"],
    [data-testid="stMain"] [data-testid="stBaseButton-segmented_controlActive"] {{
        background-color: {_card_bg} !important;
        color: {_main_fg} !important;
        border-color: {_card_bd} !important;
    }}
    [data-testid="stMain"] [data-testid="stButtonGroup"] button[data-variant="segmented_control"][aria-checked="true"] {{
        background: linear-gradient(180deg, #0284c7 0%, #1d4ed8 100%) !important;
        color: #ffffff !important;
        border-color: #38bdf8 !important;
    }}
    [data-testid="stMain"] [data-testid="stButtonGroup"] button[data-variant="segmented_control"][aria-checked="true"] * {{
        color: #ffffff !important;
    }}
    [data-testid="stBottom"],
    [data-testid="stBottom"] > div,
    [data-testid="stChatInput"],
    [data-testid="stChatInput"] > div {{
        background-color: {_main_bg} !important;
        color: {_main_fg} !important;
    }}
    [data-testid="stChatInput"] textarea {{
        background-color: {_card_bg} !important;
        color: {_main_fg} !important;
        border: 1px solid {_card_bd} !important;
    }}
    [data-testid="stChatInput"] textarea::placeholder {{
        color: #94a3b8 !important;
        opacity: 1 !important;
    }}
    [data-baseweb="popover"] [data-baseweb="menu"],
    [data-baseweb="popover"] ul[role="listbox"],
    [data-baseweb="popover"] ul[role="listbox"] li {{
        background-color: {_card_bg} !important;
        color: {_main_fg} !important;
    }}
    [data-testid="stMain"] [data-testid="stVerticalBlockBorderWrapper"] {{
        background-color: {_card_bg};
        border-color: {_card_bd};
        border-radius: 10px;
    }}
    section[data-testid="stSidebar"] {{
        background: #0f172a !important;
        border-right: 1px solid #1e293b;
        min-width: 340px !important;
        max-width: 340px !important;
    }}
    section[data-testid="stSidebar"] [data-testid="stImage"] img {{
        border-radius: 10px;
        border: 1px solid rgba(56, 189, 248, 0.25);
        width: 100% !important;
    }}
    section[data-testid="stSidebar"] * {{ color: #e2e8f0; }}
    section[data-testid="stSidebar"] h1,
    section[data-testid="stSidebar"] h2,
    section[data-testid="stSidebar"] h3 {{ color: #ffffff !important; }}
    section[data-testid="stSidebar"] .stSelectbox .react-aria-ComboBox [role="group"],
    section[data-testid="stSidebar"] [data-testid="stSelectbox"] .react-aria-ComboBox [role="group"],
    section[data-testid="stSidebar"] .stSelectbox div[data-baseweb="select"],
    section[data-testid="stSidebar"] .stSelectbox div[data-baseweb="select"] > div,
    [data-testid="stSidebar"] div[data-baseweb="select"],
    [data-testid="stSidebar"] div[data-baseweb="select"] > div {{
        background: #1e293b !important;
        background-color: #1e293b !important;
        border-color: #334155 !important;
    }}
    section[data-testid="stSidebar"] .stSelectbox .react-aria-ComboBox input,
    section[data-testid="stSidebar"] .stSelectbox .react-aria-ComboBox button,
    section[data-testid="stSidebar"] .stSelectbox .react-aria-ComboBox *,
    section[data-testid="stSidebar"] .stSelectbox div[data-baseweb="select"] > div *,
    [data-testid="stSidebar"] div[data-baseweb="select"] > div * {{
        color: #f8fafc !important;
        -webkit-text-fill-color: #f8fafc !important;
        background-color: transparent !important;
    }}
    section[data-testid="stSidebar"] .stSelectbox svg,
    [data-testid="stSidebar"] div[data-baseweb="select"] svg {{ fill: #f8fafc !important; color: #f8fafc !important; }}
    section[data-testid="stSidebar"] code, section[data-testid="stSidebar"] pre {{
        background-color: #0b1220 !important; color: #93c5fd !important; border: 1px solid #1e293b !important;
    }}
    section[data-testid="stSidebar"] [data-testid="stElementContainer"]:has([data-testid="stRadio"]),
    section[data-testid="stSidebar"] .stRadio,
    section[data-testid="stSidebar"] [data-testid="stRadio"],
    section[data-testid="stSidebar"] [data-testid="stRadio"] > div,
    section[data-testid="stSidebar"] div[role="radiogroup"],
    section[data-testid="stSidebar"] div[role="radiogroup"] > div {{
        width: 100% !important;
        max-width: 100% !important;
        display: flex !important;
        flex-direction: column !important;
        align-items: stretch !important;
    }}
    section[data-testid="stSidebar"] div[role="radiogroup"] label {{
        width: 100% !important;
        max-width: 100% !important;
        height: 44px !important;
        min-height: 44px !important;
        max-height: 44px !important;
        box-sizing: border-box !important;
        display: flex !important;
        align-items: center !important;
        background: linear-gradient(180deg, #162238 0%, #0f172a 100%) !important;
        border: 1px solid rgba(56, 189, 248, 0.25) !important;
        border-radius: 8px !important;
        padding: 0 12px !important;
        margin: 0 0 6px 0 !important;
        box-shadow: 0 3px 0 #050a14, 0 0 8px rgba(56, 189, 248, 0.15) !important;
        transition: all 0.15s ease;
    }}
    section[data-testid="stSidebar"] div[role="radiogroup"] label > div:last-child {{
        flex: 1 1 auto !important;
        white-space: nowrap !important;
        overflow: hidden !important;
        text-overflow: ellipsis !important;
    }}
    [data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) {{
        background: linear-gradient(180deg, #0284c7 0%, #1d4ed8 100%) !important;
        border-color: #38bdf8 !important;
        box-shadow: 0 4px 0 #0f2964, 0 0 16px rgba(56, 189, 248, 0.65) !important;
    }}
    [data-testid="stSidebar"] div[role="radiogroup"] label,
    [data-testid="stSidebar"] div[role="radiogroup"] label * {{ color: #f8fafc !important; }}
    [data-testid="stSidebar"] div[role="radiogroup"] label:hover {{
        border-color: #38bdf8;
        box-shadow: 0 4px 0 #050a14, 0 0 14px rgba(56, 189, 248, 0.45);
    }}
    .stTabs [data-baseweb="tab"] {{
        background: linear-gradient(180deg, #1e293b 0%, #0f172a 100%);
        color: #cbd5e1 !important; border: 1px solid rgba(56, 189, 248, 0.25);
        border-radius: 8px; padding: 6px 14px; margin-right: 6px;
        box-shadow: 0 3px 0 #020617;
    }}
    .stTabs [aria-selected="true"] {{
        background: linear-gradient(180deg, #0284c7 0%, #1d4ed8 100%) !important;
        color: #ffffff !important; border-color: #7dd3fc !important;
        box-shadow: 0 3px 0 #1e3a8a, 0 0 14px rgba(56, 189, 248, 0.65) !important;
    }}
    .stButton > button {{
        background: linear-gradient(180deg, #0284c7 0%, #1d4ed8 100%) !important;
        color: #ffffff !important; border: 1px solid #38bdf8 !important;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)


# --- Views ---
if nav == "Virtual Office":
    st.header("Virtual Office — Head Manager: Sireen (15 AI Employees)")
    employees = repo.list_employees()
    employees.sort(key=lambda e: (0 if e["id"] == "emp_alex" else 1, e["name"]))

    view_mode = st.segmented_control("Office View", ["3D WebGL Office", "Department Directory"], default="3D WebGL Office")
    if view_mode == "3D WebGL Office":
        import json as _json

        emp_json = _json.dumps([
            {"id": e["id"], "name": e["name"], "status": e["status"], "color": e.get("avatar_color", "#1d4ed8")}
            for e in employees
        ])
        three_html = f"""
        <style>
          .pill-bar {{ display:flex; gap:8px; flex-wrap:wrap; margin-bottom:10px; font-family:Inter,sans-serif; }}
          .rpill {{
            background:linear-gradient(180deg,#1e293b 0%,#0f172a 100%); color:#e2e8f0;
            border:1px solid rgba(56,189,248,0.35); padding:6px 12px; border-radius:8px;
            font-size:12px; font-weight:600; cursor:pointer; box-shadow:0 3px 0 #020617;
          }}
          .rpill:hover, .rpill.active {{
            background:linear-gradient(180deg,#0ea5e9 0%,#2563eb 100%); color:#fff;
            border-color:#7dd3fc; box-shadow:0 3px 0 #1e3a8a, 0 0 14px rgba(56,189,248,0.65);
          }}
          .dtag {{
            position:absolute; transform:translate(-50%,-50%); pointer-events:none;
            background:rgba(255,255,255,0.92); color:#0f172a; border:1px solid #cbd5e1;
            border-radius:5px; padding:2px 8px; font:700 10px Inter,sans-serif;
            box-shadow:0 2px 6px rgba(15,23,42,0.18); white-space:nowrap;
          }}
        </style>
        <div class="pill-bar">
          <button class="rpill active" onclick="fly('full', this)">Full 3D HQ</button>
          <button class="rpill" onclick="fly('exec', this)">Executive Suite</button>
          <button class="rpill" onclick="fly('intel', this)">Intel &amp; Growth</button>
          <button class="rpill" onclick="fly('creative', this)">Creative Studio</button>
          <button class="rpill" onclick="fly('digital', this)">Digital Marketing</button>
          <button class="rpill" onclick="fly('ops', this)">Ops &amp; Compliance</button>
          <button class="rpill" onclick="fly('conf', this)">Conference Room</button>
        </div>
        <div style="position:relative;width:100%;height:560px;border-radius:12px;overflow:hidden;background:#0f172a;border:1px solid #334155;box-shadow:0 12px 30px rgba(15,23,42,0.2);">
          <canvas id="c3d" style="width:100%;height:100%;display:block;"></canvas>
          <div id="lbls" style="position:absolute;inset:0;pointer-events:none;"></div>
          <div style="position:absolute;bottom:10px;left:12px;background:rgba(15,23,42,0.82);color:#cbd5e1;font-family:Inter,sans-serif;font-size:11px;padding:4px 10px;border-radius:6px;">Drag to rotate 360° &bull; Scroll to zoom &bull; Use pills to fly camera</div>
        </div>
        <script src="https://cdn.jsdelivr.net/npm/three@0.128.0/build/three.min.js"></script>
        <script src="https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/controls/OrbitControls.js"></script>
        <script>
        (function(){{
          const emps = {emp_json};
          const canvas = document.getElementById('c3d');
          const lbls = document.getElementById('lbls');
          const renderer = new THREE.WebGLRenderer({{canvas, antialias:true}});
          renderer.setSize(canvas.clientWidth||960, 560, false);
          renderer.shadowMap.enabled = true;
          const scene = new THREE.Scene();
          scene.background = new THREE.Color(0x0f172a);
          scene.fog = new THREE.FogExp2(0x0f172a, 0.012);
          const camera = new THREE.PerspectiveCamera(44, (canvas.clientWidth||960)/560, 0.1, 150);
          camera.position.set(0, 22, 26);
          const controls = new THREE.OrbitControls(camera, canvas);
          controls.enableDamping = true; controls.maxPolarAngle = Math.PI/2.15;
          scene.add(new THREE.HemisphereLight(0xe0f2fe, 0x1e293b, 0.85));
          const dl = new THREE.DirectionalLight(0xffffff, 1.05); dl.position.set(16,26,18); dl.castShadow=true; scene.add(dl);
          const fl = new THREE.Mesh(new THREE.BoxGeometry(28,0.4,22), new THREE.MeshStandardMaterial({{color:0xe2e8f0,roughness:0.75}}));
          fl.position.y=-0.2; fl.receiveShadow=true; scene.add(fl);
          scene.add(new THREE.GridHelper(28,28,0xcbd5e1,0xcbd5e1));

          const addZone = (x,z,w,d,c)=>{{ const m=new THREE.Mesh(new THREE.BoxGeometry(w,0.05,d),new THREE.MeshStandardMaterial({{color:c,roughness:0.85}})); m.position.set(x,0.02,z); m.receiveShadow=true; scene.add(m); }};
          const addWall = (x,z,w,d,h,gl)=>{{ const m=new THREE.Mesh(new THREE.BoxGeometry(w,h,d), gl?new THREE.MeshStandardMaterial({{color:0x93c5fd,transparent:true,opacity:0.28,roughness:0.1}}):new THREE.MeshStandardMaterial({{color:0xf8fafc,roughness:0.7}})); m.position.set(x,h/2,z); m.castShadow=!gl; scene.add(m); }};
          addZone(-7.5,-6.5,11.5,6.2,0xe0e7ff); addZone(0.5,-6.5,4.2,6.2,0xf1f5f9); addZone(7.5,-6.5,9.2,6.2,0xdbeafe);
          addZone(-7.5,1.8,12.2,7.6,0xecfdf5); addZone(7.5,1.8,12.2,7.6,0xf5f3ff);
          addZone(-7.5,8.0,11.5,4.6,0xeff6ff); addZone(7.5,8.0,12.2,4.6,0xfdf2f8);
          addWall(0,-10.8,28,0.25,2.8,false); addWall(-13.8,0,0.25,21.6,2.8,false); addWall(13.8,0,0.25,21.6,2.8,false);
          addWall(-1.8,-6.5,0.14,6.2,2.4,true); addWall(2.8,-6.5,0.14,6.2,2.4,true); addWall(0,-3.2,27.4,0.14,2.2,true);
          addWall(0,5.7,27.4,0.14,2.0,true);
          const pod=new THREE.Mesh(new THREE.CylinderGeometry(2.3,2.5,0.16,32),new THREE.MeshStandardMaterial({{color:0x1e293b}})); pod.position.set(0,0.08,0.2); scene.add(pod);
          const pr=new THREE.Mesh(new THREE.TorusGeometry(2.35,0.05,12,48),new THREE.MeshStandardMaterial({{color:0x38bdf8,emissive:0x0284c7,emissiveIntensity:0.6}})); pr.rotation.x=Math.PI/2; pr.position.set(0,0.17,0.2); scene.add(pr);
          const ct=new THREE.Mesh(new THREE.CylinderGeometry(1.6,1.6,0.1,24),new THREE.MeshStandardMaterial({{color:0xf8fafc}})); ct.scale.set(1,1,1.5); ct.position.set(0.5,0.78,-6.6); scene.add(ct);
          const ws=new THREE.Mesh(new THREE.BoxGeometry(2.8,1.4,0.08),new THREE.MeshStandardMaterial({{color:0x0f172a,emissive:0x1d4ed8,emissiveIntensity:0.4}})); ws.position.set(0.5,1.7,-10.55); scene.add(ws);

          const posMap = {{emp_alex:[0.0,0.2],emp_morgan:[-6.5,-6.5],emp_daniel:[-10.5,0.2],emp_victoria:[-6,0.2],emp_adrian:[-10.5,3.6],emp_emma:[-6,3.6],emp_sophia:[5.8,0.2],emp_olivia:[10.3,0.2],emp_mia:[5.8,3.6],emp_lucas:[10.3,3.6],emp_james:[-9.5,7.6],emp_charlotte:[-5.2,7.6],emp_isabella:[4.2,7.6],emp_noah:[8,7.6],emp_ethan:[11.6,7.6]}};
          const hairs = [0x1e293b, 0x92400e, 0xd97706, 0x451a03, 0x334155, 0xb45309];
          const ties = [0xfca5a5, 0x93c5fd, 0x86efac, 0xfde047, 0xc4b5fd];
          const fem = new Set(['emp_alex','emp_victoria','emp_emma','emp_sophia','emp_olivia','emp_mia','emp_isabella','emp_charlotte']);
          const sCols = {{available:'#16a34a',completed:'#16a34a',working:'#d97706','awaiting approval':'#ea580c'}};
          const items = [];
          emps.forEach((e,i)=>{{
            const [gx,gz] = posMap[e.id] || [-8+(i%5)*4, 2+Math.floor(i/5)*3];
            const d = new THREE.Mesh(new THREE.BoxGeometry(2.1,0.1,1.05), new THREE.MeshStandardMaterial({{color:0xd6b088}}));
            d.position.set(gx,0.75,gz); d.castShadow=true; scene.add(d);
            const m = new THREE.Mesh(new THREE.BoxGeometry(1.15,0.58,0.06), new THREE.MeshStandardMaterial({{color:0x0f172a,emissive:0x1e3a8a,emissiveIntensity:0.5}}));
            m.position.set(gx,1.12,gz-0.2); scene.add(m);
            const g = new THREE.Group(); g.position.set(gx,0,gz+0.65);
            const suitM = new THREE.MeshStandardMaterial({{color:parseInt(e.color.replace('#',''),16),roughness:0.65}});
            const skinM = new THREE.MeshStandardMaterial({{color:0xfde0c6,roughness:0.7}});
            const hairM = new THREE.MeshStandardMaterial({{color:hairs[i%hairs.length],roughness:0.75}});
            const body = new THREE.Mesh(new THREE.CylinderGeometry(0.27,0.34,0.78,20), suitM); body.position.y=0.66; g.add(body);
            const colr = new THREE.Mesh(new THREE.CylinderGeometry(0.16,0.19,0.14,16), new THREE.MeshStandardMaterial({{color:0xf8fafc}})); colr.position.set(0,1.03,0.03); g.add(colr);
            const tie = new THREE.Mesh(new THREE.ConeGeometry(0.065,0.34,12), new THREE.MeshStandardMaterial({{color:ties[i%ties.length]}})); tie.rotation.x=Math.PI; tie.position.set(0,0.84,0.26); g.add(tie);
            const head = new THREE.Mesh(new THREE.SphereGeometry(0.26,20,20), skinM); head.position.y=1.34; g.add(head);
            [-0.085,0.085].forEach(ex=>{{ const eye=new THREE.Mesh(new THREE.SphereGeometry(0.028,8,8), new THREE.MeshStandardMaterial({{color:0x0f172a}})); eye.position.set(ex,1.36,0.235); g.add(eye); }});
            const hcap = new THREE.Mesh(new THREE.SphereGeometry(0.275,18,14,0,Math.PI*2,0,Math.PI*0.55), hairM); hcap.position.set(0,1.37,-0.02); hcap.rotation.x=-0.22; g.add(hcap);
            if(fem.has(e.id)){{ const bh=new THREE.Mesh(new THREE.SphereGeometry(0.22,14,14), hairM); bh.scale.set(1.1,1.35,0.8); bh.position.set(0,1.24,-0.15); g.add(bh); }}
            scene.add(g);
            const tag = document.createElement('div');
            const dc = sCols[(e.status||'available').toLowerCase()] || '#16a34a';
            const bCol = e.id==='emp_alex' ? '#f59e0b' : 'rgba(148,163,184,0.45)';
            const nm = e.id==='emp_alex' ? e.name+' (Head Mgr)' : e.name;
            tag.style.cssText = 'position:absolute;transform:translate(-50%,-100%);background:rgba(15,23,42,0.92);color:#fff;padding:3px 9px 3px 6px;border-radius:999px;font:600 11px Inter,sans-serif;border:1px solid '+bCol+';white-space:nowrap;display:inline-flex;align-items:center;gap:5px;';
            tag.innerHTML = '<span style="width:8px;height:8px;border-radius:50%;background:'+dc+'"></span><span>'+nm+'</span>';
            lbls.appendChild(tag);
            items.push({{el:tag, g:g, home:new THREE.Vector3(gx,0,gz+0.65), tgt:new THREE.Vector3(gx,0,gz+0.65), ph:i*1.7, head:e.id==='emp_alex', v:new THREE.Vector3(gx,1.95,gz+0.65)}});
          }});
          const depts = [
            ['SIREEN — HEAD MANAGER',0.0,2.7,0.2],['EXECUTIVE SUITE',-7.5,2.9,-9.2],['CONFERENCE ROOM',0.5,2.9,-9.2],['MISSION CONTROL',7.8,2.9,-9.2],
            ['INTELLIGENCE & GROWTH',-8.5,2.6,-1.6],['CREATIVE STUDIO',8.5,2.6,-1.6],
            ['OPS & COMPLIANCE',-7.5,2.4,6.2],['DIGITAL MARKETING',7.5,2.4,6.2]
          ];
          depts.forEach(d=>{{
            const el=document.createElement('div'); el.className='dtag'; el.textContent=d[0]; lbls.appendChild(el);
            items.push({{el, v:new THREE.Vector3(d[1],d[2],d[3])}});
          }});
          const spots = [new THREE.Vector3(-1.4,0,-5.6),new THREE.Vector3(2.2,0,-5.6),new THREE.Vector3(-2.6,0,0.2),new THREE.Vector3(2.6,0,0.2),new THREE.Vector3(0,0,3.2)];
          const t0 = performance.now();
          const presets = {{full:[[0,22,26],[0,0,0]],exec:[[-9,10,4],[-8,1,-6]],conf:[[0,10,4],[0,1,-7]],intel:[[-12,11,10],[-8,1,1]],creative:[[12,11,10],[8,1,1]],digital:[[11,11,16],[6,1,7]],ops:[[-11,11,16],[-6,1,7]]}};
          let flyTo = null;
          window.fly = (k, btn)=>{{
            document.querySelectorAll('.rpill').forEach(b=>b.classList.remove('active'));
            if(btn) btn.classList.add('active');
            const p = presets[k]||presets.full;
            flyTo = {{pos:new THREE.Vector3(...p[0]), tgt:new THREE.Vector3(...p[1])}};
          }};
          function anim(){{
            requestAnimationFrame(anim);
            const ts = (performance.now()-t0)*0.001;
            items.forEach((it, idx)=>{{
              if(!it.g) return;
              if(!it.head){{
                const cyc = (ts+it.ph)%16;
                if(cyc>=6 && cyc<11){{ const sp=spots[(idx+Math.floor(ts/16))%spots.length]; it.tgt.set(sp.x+((idx%3)-1)*0.8,0,sp.z+((idx%2)-0.5)*0.6); }}
                else {{ it.tgt.copy(it.home); }}
                const dist = it.g.position.distanceTo(it.tgt);
                if(dist>0.08){{ const dir=it.tgt.clone().sub(it.g.position).normalize(); it.g.position.addScaledVector(dir,Math.min(dist,0.032)); it.g.position.y=Math.abs(Math.sin(ts*8+idx))*0.06; it.g.rotation.y=Math.atan2(dir.x,dir.z); }}
                else {{ it.g.position.y=0; if(cyc>=6 && cyc<11) it.g.lookAt(0,0,0.2); else it.g.rotation.y=Math.PI; }}
              }} else {{ it.g.rotation.y = Math.sin(ts*0.5)*0.6; }}
              it.v.set(it.g.position.x, 1.95+it.g.position.y, it.g.position.z);
            }});
            if(flyTo){{
              camera.position.lerp(flyTo.pos,0.08); controls.target.lerp(flyTo.tgt,0.08);
              if(camera.position.distanceTo(flyTo.pos)<0.15) flyTo=null;
            }}
            controls.update(); renderer.render(scene,camera);
            const cw = canvas.clientWidth||960, ch = 560;
            items.forEach(it=>{{
              const p = it.v.clone().project(camera);
              it.el.style.display = p.z<1 ? 'inline-flex' : 'none';
              it.el.style.left = ((p.x*0.5+0.5)*cw)+'px';
              it.el.style.top = ((-p.y*0.5+0.5)*ch)+'px';
            }});
          }}
          anim();
        }})();
        </script>
        """
        components.html(three_html, height=620)
    else:
        st.dataframe(
            [
                {
                    "Name": e["name"],
                    "Role": e["role"],
                    "Department": e["department"],
                    "Status": e["status"],
                    "Model": e["model_name"],
                }
                for e in employees
            ],
            use_container_width=True,
        )

    st.subheader("Live Office Collaboration & Strategy Huddle")
    h_cid = "comp_zeus" if active_cid == "global" else active_cid
    h_topic = st.text_input("Huddle Topic", "20-Market Growth, Weak-Market Recovery & Social Strategy")
    if st.button("Hold Office Strategy Huddle") and has_perm(role, "missions:create"):
        run_async(run_office_collaboration(repo, h_cid, h_topic))
        st.rerun()
    huddles = repo.list_meetings(h_cid)
    if huddles:
        latest_h = huddles[0]
        with st.expander(f"Latest Discussion: {latest_h['title']}", expanded=True):
            st.caption(latest_h["executive_summary"])
            for t in latest_h.get("transcript_json", []):
                st.markdown(f"**{t['name']} ({t['role']}):** {t['statement']}")

    st.subheader("Social Media Audit & Daily Feedback Hub (YouTube · Instagram · Facebook)")
    st.caption("Daily Auto-Check Enabled — YouTube @ZeusBioscience | Instagram @zeus.bioscience | Facebook ID 61584302085998")
    if f"daily_social_checked_{h_cid}" not in st.session_state:
        auto_res = run_async(auto_run_daily_social_check_if_due(repo, h_cid))
        st.session_state[f"daily_social_checked_{h_cid}"] = True
        if auto_res:
            st.session_state["last_social_audit"] = auto_res

    sm_focus = st.text_input("Optional Social Focus (e.g., Mismatch Blocker Reels, distributor leads)", "")
    if st.button("Run Daily Social Media Check Now (Isabella, Sophia, Noah, Olivia & Charlotte)") and has_perm(role, "missions:create"):
        with st.spinner("Social Media team is checking YouTube, Instagram & Facebook..."):
            sm_res = run_async(run_social_media_audit(repo, h_cid, sm_focus))
        st.session_state["last_social_audit"] = sm_res
        st.success(sm_res["executive_summary"])

    sm_res = st.session_state.get("last_social_audit")
    if sm_res:
        if sm_res.get("live_snapshots"):
            st.markdown("**Live Channel Check Snapshots**")
            st.dataframe(sm_res["live_snapshots"], use_container_width=True)
        st.markdown("**Today's Social Media Team Feedback**")
        for sw in sm_res["employee_work_log"]:
            with st.container(border=True):
                st.markdown(f"**{sw['name']}** — *{sw['role']}* (`{sw['task']}` · Conf: `{sw['confidence']}`)")
                st.write(sw["output_summary"])

    with st.expander("Channel Audit: What to Improve, How to Improve & What to Share", expanded=True):
        for ch in ZEUS_SOCIAL_CHANNELS:
            with st.container(border=True):
                st.markdown(f"**{ch['platform']}** (`{ch['handle']}`) — {ch['observed_stats']}")
                st.markdown(f"- **What to Improve:** {ch['what_to_improve']}")
                st.markdown(f"- **How to Improve:** {ch['how_to_improve']}")
                st.markdown(f"- **What to Share:** {ch['what_to_share']}")
        st.markdown("**Ready-to-Share MDR-Compliant Posts & Reels**")
        for post in RECOMMENDED_CONTENT_QUEUE:
            with st.container(border=True):
                st.markdown(f"**{post['title']}** (`{post['platform']}`)")
                st.markdown(f"- **Hook:** {post['hook']}")
                st.caption(f"Compliance: {post['compliance_note']}")

    daily_logs = get_daily_social_checks(repo, h_cid)
    if daily_logs:
        with st.expander(f"Daily Social Check & Feedback History ({len(daily_logs)} check(s))", expanded=False):
            for dl in daily_logs[:7]:
                st.markdown(f"**{dl['title']}** — {dl['executive_summary']}")
                for t in dl.get("transcript_json", []):
                    st.markdown(f"- **{t['name']} ({t['role']}):** {t['statement']}")

    st.subheader("Departments & AI Employee Responsibilities")
    for dept in ["Executive Management", "Intelligence & Growth", "Creative & Communications", "Digital Marketing", "Operations & Quality"]:
        members = [e for e in employees if e["department"] == dept]
        if members:
            with st.expander(f"{dept} ({len(members)} AI Employees)", expanded=True):
                for m in members:
                    st.markdown(f"**{m['name']} — {m['role']}** (`{m['status']}`): {m['system_instructions']}")

    st.subheader("Employee Desk Interaction")
    target_cid = "comp_zeus" if active_cid == "global" else active_cid
    emp_names = {e["id"]: f"{e['name']} — {e['role']} ({e['department']})" for e in employees}
    sel_emp_id = st.selectbox("Select AI Employee Workstation", list(emp_names.keys()), format_func=lambda x: emp_names[x])
    emp = repo.get_employee(sel_emp_id)

    tab_chat, tab_assign, tab_work, tab_cfg = st.tabs(["Direct Chat", "Assign Task", "Deliverables", "Profile & Settings"])
    with tab_chat:
        chats = repo.list_employee_messages(target_cid, sel_emp_id)
        for m in chats:
            with st.chat_message("user" if m["sender"] == "ceo" else "assistant"):
                st.markdown(m["message"])
        prompt = st.chat_input(f"Message {emp['name']} directly...")
        if prompt and has_perm(role, "missions:create"):
            run_async(chat_with_employee(repo, target_cid, sel_emp_id, prompt))
            st.rerun()

    with tab_assign:
        with st.form("assign_form"):
            t_title = st.text_input("Assignment Title", placeholder="e.g., Saudi Arabia MedTech Market Report")
            t_instr = st.text_area("Instruction", placeholder=f"{emp['name']}, analyze...")
            if st.form_submit_button("Assign & Execute") and t_title and t_instr:
                if has_perm(role, "missions:create"):
                    run_async(execute_employee_assignment(repo, target_cid, sel_emp_id, t_title, t_instr))
                    st.success("Assignment executed.")
                    st.rerun()
                else:
                    st.error("Current role lacks missions:create permission.")

    with tab_work:
        asgs = repo.list_assignments(company_id=target_cid, employee_id=sel_emp_id)
        for a in asgs:
            with st.expander(f"{a['title']} — {a['status']} (Conf: {a.get('confidence')})"):
                st.write(a.get("deliverable_json", {}).get("summary", a["instruction"]))
                st.caption(f"Stage: {a['progress_stage']}")

    with tab_cfg:
        st.write(f"**Personality:** {emp['personality']}")
        st.write(f"**Skills:** {', '.join(emp.get('skills_json', []))}")
        st.write(f"**Tools:** {', '.join(emp.get('tools_json', []))}")

elif nav == "CEO Office":
    st.header("CEO Control Center")
    if active_cid == "global":
        zs = get_zeus_sales_analytics()
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Workspaces", len(companies))
        c2.metric("Missions", len(repo.list_missions()))
        c3.metric("Pending Approvals", len(repo.list_approvals(status="pending")))
        c4.metric("ZEUS Audited Revenue", f"${zs.get('total_revenue_usd', 0):,.2f}")
        if zs.get("available"):
            col_a, col_b = st.columns(2)
            col_a.subheader("ZEUS Revenue by Country (USD)")
            col_a.bar_chart(zs["by_country_usd"])
            col_b.subheader("ZEUS Revenue by Product (USD)")
            col_b.bar_chart(zs["by_product_usd"])
    else:
        missions = repo.list_missions(company_id=active_cid)
        approvals = repo.list_approvals(company_id=active_cid, status="pending")
        leads = repo.list_leads(company_id=active_cid)
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Missions Executed", len(missions))
        c2.metric("Pending Approvals", len(approvals))
        c3.metric("Pipeline Leads", len(leads))
        c4.metric("API Cost (USD)", f"${repo.get_usage_summary()['total_cost_usd']:.4f}")

    portfolio = get_zeus_market_portfolio()
    if portfolio:
        import plotly.graph_objects as go

        st.subheader("Global Market Intelligence — 3D Globe & Weak Markets")
        tier_colors = {
            "Tier 1 (Stronghold)": "#1d4ed8",
            "Tier 2 (Mid-Market)": "#0d9488",
            "Tier 2 (Remediation)": "#d97706",
            "Tier 3 (Weak Market)": "#dc2626",
            "Tier 4 (Prospective)": "#7c3aed",
        }
        fig = go.Figure()
        for tier, color in tier_colors.items():
            pts = [p for p in portfolio if p["tier"] == tier]
            if not pts:
                continue
            fig.add_trace(
                go.Scattergeo(
                    name=tier,
                    lat=[p["lat"] for p in pts],
                    lon=[p["lon"] for p in pts],
                    text=[f"{p['country']}: ${p['revenue_usd']:,.2f} — {p['strategy']}" for p in pts],
                    marker=dict(size=12 if "Tier 3" in tier else 10, color=color),
                )
            )
        fig.update_geos(
            projection_type="orthographic",
            projection_rotation=dict(lon=35, lat=28),
            showcountries=True,
            showland=True,
            landcolor="#1e293b" if dark_mode else "#e2e8f0",
            showocean=True,
            oceancolor="#0b1220" if dark_mode else "#dbeafe",
            countrycolor="#475569" if dark_mode else "#94a3b8",
            bgcolor="rgba(0,0,0,0)",
        )
        fig.update_layout(
            height=460,
            margin=dict(t=10, b=10, l=10, r=10),
            paper_bgcolor="rgba(0,0,0,0)",
            font=dict(color=_main_fg),
            legend=dict(font=dict(color=_main_fg)),
        )
        st.plotly_chart(fig, use_container_width=True, theme=None)

        weak = [p for p in portfolio if "Tier 3" in p["tier"] or "Tier 4" in p["tier"]]
        st.subheader("Weak & Prospective Markets — Strategies to Implement")
        st.dataframe(weak, use_container_width=True)

elif nav == "Global Markets":
    st.header("Global Marketing, Finding New Customers & Weak-Market Recovery")
    portfolio = get_zeus_market_portfolio()
    if portfolio:
        import plotly.graph_objects as go

        tier_colors = {
            "Tier 1 (Stronghold)": "#3b82f6",
            "Tier 2 (Mid-Market)": "#14b8a6",
            "Tier 2 (Remediation)": "#f59e0b",
            "Tier 3 (Weak Market)": "#ef4444",
            "Tier 4 (Prospective)": "#a855f7",
        }
        fig = go.Figure()
        for tier, color in tier_colors.items():
            pts = [p for p in portfolio if p["tier"] == tier]
            if pts:
                fig.add_trace(go.Scattergeo(name=tier, lat=[p["lat"] for p in pts], lon=[p["lon"] for p in pts], text=[f"{p['country']}: ${p['revenue_usd']:,.2f} — {p['strategy']}" for p in pts], marker=dict(size=12 if "Tier 3" in tier else 10, color=color)))
        fig.update_geos(
            projection_type="orthographic",
            projection_rotation=dict(lon=35, lat=28),
            showcountries=True,
            showland=True,
            landcolor="#1e293b" if dark_mode else "#e2e8f0",
            showocean=True,
            oceancolor="#0b1220" if dark_mode else "#dbeafe",
            countrycolor="#475569" if dark_mode else "#94a3b8",
            bgcolor="rgba(0,0,0,0)",
        )
        fig.update_layout(
            height=460,
            margin=dict(t=10, b=10, l=10, r=10),
            paper_bgcolor="rgba(0,0,0,0)",
            font=dict(color=_main_fg),
            legend=dict(font=dict(color=_main_fg)),
        )
        st.plotly_chart(fig, use_container_width=True, theme=None)

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Finding New Customers (IVF Clinics & Distributors)")
        extra_global = [
            "Germany", "France", "Italy", "Spain", "Poland", "Netherlands", "Switzerland", "Austria",
            "Egypt", "Morocco", "Tunisia", "Lebanon", "Bahrain", "Kenya", "South Africa",
            "India", "Malaysia", "Indonesia", "Thailand", "Vietnam", "Japan", "Australia",
            "Brazil", "Mexico", "Colombia", "Argentina", "United States", "Canada",
        ]
        all_countries = sorted({p["country"] for p in portfolio} | set(extra_global))
        default_c_idx = all_countries.index("Algeria") if "Algeria" in all_countries else 0
        target_mkt = st.selectbox("Target Country / Region (All Countries)", all_countries, index=default_c_idx)
        custom_mkt = st.text_input("Or Enter Any Custom Country / City", "")
        target_cats = st.multiselect(
            "Target Segments (IVF Ecosystem)",
            TARGET_CATEGORY_OPTIONS,
            default=TARGET_CATEGORY_OPTIONS[:2],
        )
        kw_filter = st.text_input("Optional Keyword / City (e.g., Algiers, ICSI, vitrification)", "")
        final_target = custom_mkt.strip() or target_mkt
        if st.button("Search Country & Dispatch AI Employees") and has_perm(role, "missions:create"):
            cid_t = "comp_zeus" if active_cid == "global" else active_cid
            with st.spinner(f"Emma, Daniel, Adrian, Charlotte & Olivia are researching {final_target}..."):
                discovery = run_async(
                    run_country_ivf_discovery(
                        repo,
                        cid_t,
                        final_target,
                        target_types=target_cats or TARGET_CATEGORY_OPTIONS[:2],
                        custom_query=kw_filter,
                    )
                )
            st.session_state["last_country_discovery"] = discovery
            st.success(discovery["executive_summary"])
    with c2:
        st.subheader("Solving Weak Markets (Recovery Playbook)")
        weak = [p for p in portfolio if "Tier 3" in p["tier"] or "Tier 4" in p["tier"]]
        for wm in weak:
            with st.container(border=True):
                st.markdown(f"**{wm['country']}** — `{wm['tier']}` · Revenue: `${wm['revenue_usd']:,.2f}`")
                st.write(wm["strategy"])

    disc = st.session_state.get("last_country_discovery")
    if disc:
        st.divider()
        st.subheader(f"Country Discovery Results — {disc['country']}")
        m1, m2, m3 = st.columns(3)
        m1.metric("Live Directory Hits", disc["live_hits_count"])
        m2.metric("New Leads Saved to CRM", disc["saved_leads_count"])
        m3.metric("Approval Pack Queued", "Pending CEO" if disc.get("approval_request") else "None")
        st.info(f"**Regulatory Pathway:** {disc['regulatory_pathway']}  \n**Market Context:** {disc['market_context']}")

        st.markdown("**Discovered IVF Clinics, Distributors & Target Accounts**")
        for acc in disc["discovered_accounts"]:
            with st.container(border=True):
                st.markdown(
                    f"**{acc['account_name']}** · `{acc['category']}` · {acc['city_region']} "
                    f"(Fit: `{acc['fit_score']}`, Intent: `{acc['intent_score']}`, {acc.get('saved_to_crm', 'CRM')})"
                )
                st.caption(f"Source: {acc['source']} — {acc['reference']}")

        st.markdown("**AI Employee Team Work Log (Executed by Employees)**")
        for wl in disc["employee_work_log"]:
            with st.container(border=True):
                st.markdown(f"**{wl['name']}** — *{wl['role']}* (`{wl['task']}` · Conf: `{wl['confidence']}`)")
                st.write(wl["output_summary"])

    st.divider()
    st.subheader("Marketing Analysis & Development — Team Report to CEO")
    st.caption("Dispatch Daniel, Victoria, Emma, Adrian, Olivia & Charlotte to analyze all 20 markets, develop recovery/growth plans, and report to Sireen.")
    ma_scope = st.text_input(
        "Analysis & Development Focus",
        "20-Market Portfolio, Weak-Market Recovery & IVF Distributor Development",
    )
    if st.button("Run Team Marketing Analysis & Report to CEO") and has_perm(role, "missions:create"):
        cid_ma = "comp_zeus" if active_cid == "global" else active_cid
        with st.spinner("6 AI Specialists are analyzing markets, competitors, distributors & MDR gates..."):
            ma_res = run_async(run_marketing_analysis_and_development(repo, cid_ma, ma_scope))
        st.session_state["last_marketing_analysis"] = ma_res
        st.success(ma_res["ceo_summary"])

    ma_res = st.session_state.get("last_marketing_analysis")
    if ma_res:
        k1, k2, k3 = st.columns(3)
        k1.metric("Markets Analyzed", ma_res["markets_analyzed"])
        k2.metric("Weak / Prospective Markets", ma_res["weak_markets_count"])
        k3.metric("Employee Reports Submitted", len(ma_res["employee_reports"]))

        if ma_res.get("market_upgrade_actions"):
            st.markdown("**How to Make Current & Growth Markets Stronger (4 Strategic Pillars)**")
            for act in ma_res["market_upgrade_actions"]:
                with st.container(border=True):
                    st.markdown(f"**{act['pillar']}**")
                    st.write(act["what_to_do"])

        if ma_res.get("weak_market_playbooks"):
            st.markdown("**How to Reach & Recover Each Weak / Prospective Market**")
            for pb in ma_res["weak_market_playbooks"]:
                with st.expander(f"{pb['country']} — {pb['tier']} (Revenue: {pb['current_revenue']})", expanded=True):
                    st.markdown(f"- **Target Buyers:** {pb['target_buyers']}")
                    st.markdown(f"- **Regulatory Gate:** {pb['regulatory_gate']}")
                    st.markdown(f"- **How to Reach & Convert:** {pb['how_to_reach']}")
                    st.markdown(f"- **90-Day Milestone:** {pb['milestone_90d']}")

        st.markdown("**Employee Analysis & Development Reports to CEO**")
        for er in ma_res["employee_reports"]:
            with st.container(border=True):
                st.markdown(f"**{er['employee']}** — *{er['role']}* (`{er['workstream']}` · Conf: `{er['confidence']}`)")
                st.markdown(f"**Finding:** {er['finding']}")
                st.markdown(f"**Recommendation:** {er['recommendation']}")

        st.markdown("**Recommended CEO Action Items**")
        for ai in ma_res["action_items"]:
            with st.container(border=True):
                st.markdown(f"**{ai['owner']}** (`{ai['employee_id']}`): {ai['action']}")

elif nav == "Meetings":
    st.header("Virtual Conference Room")
    if active_cid == "global":
        st.info("Select a specific company workspace in the sidebar to convene a meeting.")
    else:
        employees = repo.list_employees()
        with st.form("mtg_form"):
            m_title = st.text_input("Meeting Title", "Q1 Market Entry & Compliance Review")
            m_type = st.selectbox("Meeting Type", ["Strategic Planning", "Weekly Marketing Meeting", "Market Entry Discussion", "Competitor Review"])
            m_agenda = st.text_area("Agenda", "Review distributor pipeline, regional priorities, and EU MDR compliance.")
            part_ids = st.multiselect("Participants", [e["id"] for e in employees], default=[e["id"] for e in employees[:4]])
            if st.form_submit_button("Start AI Conference Session") and part_ids:
                run_async(run_virtual_meeting(repo, active_cid, m_title, m_type, m_agenda, part_ids))
                st.rerun()
        for m in repo.list_meetings(active_cid):
            with st.expander(f"{m['title']} ({m['meeting_type']})"):
                st.write(m["executive_summary"])
                for t in m.get("transcript_json", []):
                    st.markdown(f"**{t['name']} ({t['role']}):** {t['statement']}")

elif nav == "Mission Control":
    st.header("Central Mission Control")
    if active_cid == "global":
        st.info("Select a specific company workspace in the sidebar to launch a mission.")
    else:
        with st.form("msn_form"):
            title = st.text_input("Mission Title", "Q1 Regional Growth & Compliance Mission")
            obj = st.text_area("Business Objective", "Expand regional distributor pipeline while enforcing regulatory gates.")
            if st.form_submit_button("Execute 12-Agent Mission") and has_perm(role, "missions:create"):
                engine = OrchestratorEngine(repo=repo)
                run_async(engine.execute_mission(company_id=active_cid, title=title, objective=obj))
                st.rerun()
        for ms in repo.list_missions(company_id=active_cid):
            with st.expander(f"{ms['title']} — {ms['status']}"):
                st.json(ms.get("executive_report_json") or {})

elif nav == "Approval Center":
    st.header("CEO Approval Center")
    cid_filter = None if active_cid == "global" else active_cid
    for a in repo.list_approvals(company_id=cid_filter):
        with st.container(border=True):
            st.markdown(f"**{a['title']}** (`{a['action_type']}`) — Status: `{a['status']}`")
            st.write(a["summary"])
            for c in repo.list_approval_comments(a["id"]):
                st.markdown(f"> **{c['sender_name']}:** {c['message']}")
            cmt = st.text_input("Comment / Ask AI", key=f"cmt_{a['id']}", placeholder="Ask the AI employee or add review notes...")
            if st.button("Ask AI / Comment", key=f"ask_{a['id']}") and cmt:
                run_async(discuss_approval_request(repo, a["id"], cmt))
                st.rerun()
            if a["status"] == "pending" and has_perm(role, "approvals:decide"):
                c1, c2 = st.columns(2)
                if c1.button("Approve & Apply", key=f"app_{a['id']}"):
                    repo.decide_approval(a["id"], "approved", f"Sireen ({role})", review_notes=cmt)
                    st.rerun()
                if c2.button("Reject", key=f"rej_{a['id']}"):
                    repo.decide_approval(a["id"], "rejected", f"Sireen ({role})", review_notes=cmt)
                    st.rerun()

elif nav == "CRM & Leads":
    st.header("CRM & Lead Pipeline")
    if active_cid == "global":
        st.info("Select a specific company workspace.")
    else:
        st.dataframe(repo.list_leads(active_cid), use_container_width=True)

elif nav == "Knowledge Base":
    st.header("Isolated Company Knowledge Base")
    if active_cid == "global":
        st.info("Select a specific company workspace.")
    else:
        st.dataframe(repo.list_kb_docs(active_cid), use_container_width=True)

elif nav == "Integrations":
    st.header("External Integration Adapters")
    st.dataframe(get_all_integration_statuses(), use_container_width=True)

elif nav == "Analytics & Audit":
    st.header("API Usage & Governance Audit Logs")
    st.json(repo.get_usage_summary())
    cid_filter = None if active_cid == "global" else active_cid
    st.dataframe(repo.list_audit_logs(company_id=cid_filter), use_container_width=True)

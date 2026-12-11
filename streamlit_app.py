"""MARKETING HQ — Streamlit Cloud Entrypoint wrapping the existing multi-agent backend."""

from __future__ import annotations

import asyncio
import hmac
import importlib
import importlib.util
import os
from pathlib import Path
import sys
import streamlit as st
import streamlit.components.v1 as components

# Sync Streamlit Cloud secrets into os.environ before app.config loads settings
try:
    for _k in (
        "GEMINI_API_KEY",
        "GOOGLE_API_KEY",
        "GEMINI_MODEL",
        "OPENAI_API_KEY",
        "OPENAI_MODEL",
        "APP_LOGIN_USERNAME",
        "APP_LOGIN_PASSWORD",
        "METRICOOL_API_TOKEN",
        "METRICOOL_USER_ID",
        "METRICOOL_BLOG_ID",
        "ELEVENLABS_API_KEY",
        "ELEVENLABS_VOICE_ID",
        "APIFY_API_TOKEN",
        "YOUTUBE_API_KEY",
    ):
        if _k in st.secrets and not os.getenv(_k):
            os.environ[_k] = str(st.secrets[_k])
except Exception:
    pass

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


def _load_service_module(mod_name: str):
    """Reliably load & hot-reload app.services.<mod_name> even across Streamlit Cloud namespace cache updates."""
    root_dir = Path(__file__).resolve().parent
    if str(root_dir) not in sys.path:
        sys.path.insert(0, str(root_dir))
    importlib.invalidate_caches()
    full_name = f"app.services.{mod_name}"
    svc_pkg = sys.modules.get("app.services")
    if svc_pkg is not None and getattr(svc_pkg, "__file__", None) is None:
        sys.modules.pop("app.services", None)
    try:
        mod = importlib.import_module(full_name)
        return importlib.reload(mod)
    except Exception:
        file_path = root_dir / "app" / "services" / f"{mod_name}.py"
        spec = importlib.util.spec_from_file_location(full_name, file_path)
        if spec is None or spec.loader is None:
            raise
        mod = importlib.util.module_from_spec(spec)
        sys.modules[full_name] = mod
        spec.loader.exec_module(mod)
        return mod


_country_discovery_mod = _load_service_module("country_discovery")
TARGET_CATEGORY_OPTIONS = _country_discovery_mod.TARGET_CATEGORY_OPTIONS
run_country_ivf_discovery = _country_discovery_mod.run_country_ivf_discovery

_impl_chat_mod = _load_service_module("implementation_chat")
ask_implementation_coach = _impl_chat_mod.ask_implementation_coach

_marketing_analysis_mod = _load_service_module("marketing_analysis")
run_marketing_analysis_and_development = _marketing_analysis_mod.run_marketing_analysis_and_development

_social_audit_mod = _load_service_module("social_audit")
HIGH_ATTENTION_VIDEO_SCENARIOS = getattr(_social_audit_mod, "HIGH_ATTENTION_VIDEO_SCENARIOS", [])
RECOMMENDED_CONTENT_QUEUE = _social_audit_mod.RECOMMENDED_CONTENT_QUEUE
ZEUS_SOCIAL_CHANNELS = _social_audit_mod.ZEUS_SOCIAL_CHANNELS
ZEUS_DEVICE_SOCIAL_PLAYBOOK = _social_audit_mod.ZEUS_DEVICE_SOCIAL_PLAYBOOK
auto_run_daily_social_check_if_due = _social_audit_mod.auto_run_daily_social_check_if_due
detect_social_accounts_from_website = _social_audit_mod.detect_social_accounts_from_website
generate_device_social_pack = _social_audit_mod.generate_device_social_pack
get_daily_social_checks = _social_audit_mod.get_daily_social_checks
run_social_media_audit = _social_audit_mod.run_social_media_audit

_zeus_kb_mod = _load_service_module("zeus_product_kb")
ZEUS_BRAND_KIT = _zeus_kb_mod.ZEUS_BRAND_KIT
load_six_products_kb = _zeus_kb_mod.load_six_products_kb
update_product_kb_entry = _zeus_kb_mod.update_product_kb_entry
run_scientific_brand_qc = _zeus_kb_mod.run_scientific_brand_qc

_strat_conv_mod = _load_service_module("strategy_and_conversion")
DEFAULT_SCORING_WEIGHTS = _strat_conv_mod.DEFAULT_SCORING_WEIGHTS
fetch_social_intelligence_report = _strat_conv_mod.fetch_social_intelligence_report
generate_dual_objective_strategy = _strat_conv_mod.generate_dual_objective_strategy
build_utm_link = _strat_conv_mod.build_utm_link
record_sales_conversion_event = _strat_conv_mod.record_sales_conversion_event
get_conversion_analytics = _strat_conv_mod.get_conversion_analytics

_creative_studio_mod = _load_service_module("creative_video_studio")
generate_carousel_pack = _creative_studio_mod.generate_carousel_pack
generate_product_brochure = _creative_studio_mod.generate_product_brochure
produce_zeus_video_package = _creative_studio_mod.produce_zeus_video_package
list_studio_versions = _creative_studio_mod.list_studio_versions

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
            "Social Media Expert",
            "Social & Creative Studio",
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
            {"id": e["id"], "name": e["name"], "role": e.get("role", ""), "status": e["status"], "color": e.get("avatar_color", "#1d4ed8")}
            for e in employees
        ])
        three_html = f"""
        <style>
          .pill-bar {{ display:flex; gap:8px; flex-wrap:wrap; margin-bottom:10px; font-family:Inter,sans-serif; }}
          .rpill {{
            background:linear-gradient(180deg,#1e293b 0%,#0f172a 100%); color:#e2e8f0;
            border:1px solid rgba(212,175,55,0.42); padding:6px 12px; border-radius:999px;
            font-size:12px; font-weight:600; cursor:pointer; box-shadow:0 3px 0 #020617;
            transition:all 0.15s ease;
          }}
          .rpill:hover, .rpill.active {{
            background:linear-gradient(180deg,#d97706 0%,#b45309 100%); color:#fff;
            border-color:#fde68a; box-shadow:0 3px 0 #78350f, 0 0 14px rgba(245,158,11,0.55);
          }}
          .etag {{
            position:absolute; transform:translate(-50%,-100%); pointer-events:none;
            background:rgba(20, 27, 42, 0.88); backdrop-filter:blur(6px);
            color:#f8fafc; padding:3px 4px 3px 9px; border-radius:999px;
            font:600 11px Inter,sans-serif; border:1.5px solid rgba(212,175,55,0.72);
            box-shadow:0 4px 12px rgba(0,0,0,0.35), 0 0 8px rgba(212,175,55,0.22);
            white-space:nowrap; display:inline-flex; align-items:center; gap:6px;
          }}
          .etag.head {{
            background:rgba(120, 53, 15, 0.92); border-color:#fde047;
            box-shadow:0 4px 16px rgba(245,158,11,0.45);
          }}
          .eav {{
            width:20px; height:20px; border-radius:50%; display:inline-flex;
            align-items:center; justify-content:center; font:700 9px Inter,sans-serif;
            color:#fff; border:1px solid rgba(255,255,255,0.65); flex-shrink:0;
          }}
          .zctrl {{
            position:absolute; right:14px; bottom:14px; display:flex; flex-direction:column; gap:6px; z-index:5;
          }}
          .zbtn {{
            width:32px; height:32px; border-radius:8px; border:1px solid rgba(255,255,255,0.2);
            background:rgba(15,23,42,0.82); color:#f8fafc; font:700 16px Inter,sans-serif;
            cursor:pointer; display:flex; align-items:center; justify-content:center;
            box-shadow:0 3px 10px rgba(0,0,0,0.35);
          }}
          .zbtn:hover {{ background:#d97706; border-color:#fde68a; }}
        </style>
        <div class="pill-bar">
          <button class="rpill active" onclick="fly('full', this)">Full 3D HQ</button>
          <button class="rpill" onclick="fly('exec', this)">Sireen (Head Mgr)</button>
          <button class="rpill" onclick="fly('cafe', this)">☕ Heritage Cafe</button>
          <button class="rpill" onclick="fly('conf', this)">Glass Conference</button>
          <button class="rpill" onclick="fly('intel', this)">Intel &amp; Growth</button>
          <button class="rpill" onclick="fly('creative', this)">Creative Studio</button>
          <button class="rpill" onclick="fly('digital', this)">Digital Marketing</button>
          <button class="rpill" onclick="fly('ops', this)">Ops &amp; Compliance</button>
        </div>
        <div style="position:relative;width:100%;height:600px;border-radius:14px;overflow:hidden;background:#131c2e;border:1px solid rgba(212,175,55,0.35);box-shadow:0 16px 36px rgba(15,23,42,0.28);">
          <canvas id="c3d" style="width:100%;height:100%;display:block;"></canvas>
          <div id="lbls" style="position:absolute;inset:0;pointer-events:none;"></div>
          <div class="zctrl">
            <button class="zbtn" onclick="zoomCam(0.84)" title="Zoom In">+</button>
            <button class="zbtn" onclick="zoomCam(1.18)" title="Zoom Out">&minus;</button>
          </div>
          <div style="position:absolute;bottom:12px;left:14px;background:rgba(15,23,42,0.78);color:#fde68a;font-family:Inter,sans-serif;font-size:11px;padding:5px 11px;border-radius:999px;border:1px solid rgba(212,175,55,0.35);">
            ZEUS Bioscience Virtual HQ &bull; Drag to Orbit 360&deg; &bull; Scroll or +/&minus; to Zoom
          </div>
        </div>
        <script src="https://cdn.jsdelivr.net/npm/three@0.128.0/build/three.min.js"></script>
        <script src="https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/controls/OrbitControls.js"></script>
        <script>
        (function(){{
          const emps = {emp_json};
          const canvas = document.getElementById('c3d');
          const lbls = document.getElementById('lbls');
          const renderer = new THREE.WebGLRenderer({{canvas, antialias:true}});
          renderer.setPixelRatio(Math.min(window.devicePixelRatio||1, 2));
          renderer.setSize(canvas.clientWidth||960, 600, false);
          renderer.shadowMap.enabled = true;
          renderer.shadowMap.type = THREE.PCFSoftShadowMap;
          renderer.toneMapping = THREE.ACESFilmicToneMapping;
          renderer.toneMappingExposure = 1.08;

          const scene = new THREE.Scene();
          scene.background = new THREE.Color(0x131d31);
          const camera = new THREE.PerspectiveCamera(38, (canvas.clientWidth||960)/600, 0.1, 160);
          camera.position.set(-14, 15.5, 21.5);
          const controls = new THREE.OrbitControls(camera, canvas);
          controls.enableDamping = true;
          controls.dampingFactor = 0.07;
          controls.maxPolarAngle = Math.PI/2.18;
          controls.minDistance = 7;
          controls.maxDistance = 42;
          controls.target.set(0.5, 0.6, 0.5);

          // Warm architectural studio lighting (matches bright wood-floor executive office)
          scene.add(new THREE.HemisphereLight(0xfff8eb, 0xb88b5a, 0.92));
          const sun = new THREE.DirectionalLight(0xfff4e0, 0.95);
          sun.position.set(14, 24, 16);
          sun.castShadow = true;
          sun.shadow.mapSize.width = 2048;
          sun.shadow.mapSize.height = 2048;
          sun.shadow.camera.left = -22; sun.shadow.camera.right = 22;
          sun.shadow.camera.top = 18; sun.shadow.camera.bottom = -18;
          sun.shadow.bias = -0.0005;
          scene.add(sun);
          const fillL = new THREE.DirectionalLight(0xdbeafe, 0.35);
          fillL.position.set(-16, 12, -10);
          scene.add(fillL);

          // Procedural Warm Natural Oak Wood Plank Floor Texture
          function makeWoodTexture(){{
            const tc = document.createElement('canvas'); tc.width=512; tc.height=512;
            const cx = tc.getContext('2d');
            cx.fillStyle = '#e3b884'; cx.fillRect(0,0,512,512);
            const tones = ['#e4ba86','#deb079','#e9c392','#d8a76e','#e6be8c'];
            const rows = 8; const rh = 512/rows;
            for(let r=0; r<rows; r++){{
              const off = (r%2)*128;
              for(let k=-1; k<3; k++){{
                cx.fillStyle = tones[(r*3+k+5)%tones.length];
                cx.fillRect(k*256+off, r*rh, 254, rh-2);
                cx.strokeStyle = 'rgba(130,85,40,0.12)';
                cx.lineWidth = 1;
                for(let g=0; g<6; g++){{
                  cx.beginPath();
                  cx.moveTo(k*256+off, r*rh + (g+1)*(rh/7));
                  cx.lineTo(k*256+off+254, r*rh + (g+1)*(rh/7) + ((g%2)?2:-2));
                  cx.stroke();
                }}
              }}
              cx.fillStyle = 'rgba(120,76,34,0.22)';
              cx.fillRect(0, r*rh+rh-2, 512, 2);
            }}
            const tex = new THREE.CanvasTexture(tc);
            tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
            tex.repeat.set(7, 5.5);
            return tex;
          }}
          function makeScreenTexture(accent){{
            const sc = document.createElement('canvas'); sc.width=256; sc.height=144;
            const cx = sc.getContext('2d');
            cx.fillStyle = '#f8fafc'; cx.fillRect(0,0,256,144);
            cx.fillStyle = '#0f172a'; cx.fillRect(0,0,256,20);
            cx.fillStyle = accent; cx.fillRect(10,30,72,44);
            cx.fillStyle = '#e2e8f0'; cx.fillRect(92,30,152,18);
            cx.fillStyle = '#cbd5e1'; cx.fillRect(92,56,118,12);
            cx.fillStyle = '#93c5fd'; cx.fillRect(10,84,234,48);
            cx.fillStyle = '#ffffff'; cx.fillRect(18,92,68,32); cx.fillRect(94,92,68,32); cx.fillRect(170,92,66,32);
            return new THREE.CanvasTexture(sc);
          }}
          const screenTexA = makeScreenTexture('#3b82f6');
          const screenTexB = makeScreenTexture('#0ea5e9');
          const screenMatA = new THREE.MeshStandardMaterial({{map:screenTexA, emissive:0xe0f2fe, emissiveIntensity:0.32, roughness:0.2}});
          const screenMatB = new THREE.MeshStandardMaterial({{map:screenTexB, emissive:0xf0f9ff, emissiveIntensity:0.28, roughness:0.2}});

          // Warm Wood Floor Slab
          const floorMesh = new THREE.Mesh(
            new THREE.BoxGeometry(31, 0.4, 24),
            new THREE.MeshStandardMaterial({{map:makeWoodTexture(), roughness:0.58, metalness:0.04}})
          );
          floorMesh.position.set(0, -0.2, 0); floorMesh.receiveShadow = true; scene.add(floorMesh);

          // Architectural Cream Walls & Floor-to-Ceiling Panoramic Night-Sky Windows
          const wallCream = new THREE.MeshStandardMaterial({{color:0xf3efe6, roughness:0.82}});
          const darkFrame = new THREE.MeshStandardMaterial({{color:0x1e293b, roughness:0.4, metalness:0.35}});
          const winGlass = new THREE.MeshStandardMaterial({{color:0x0f1f3d, emissive:0x0b162e, emissiveIntensity:0.4, roughness:0.12, metalness:0.55}});
          const glassPartM = new THREE.MeshStandardMaterial({{color:0xdbeafe, transparent:true, opacity:0.22, roughness:0.08, metalness:0.15}});
          const woodSlatM = new THREE.MeshStandardMaterial({{color:0xa87643, roughness:0.55}});
          const oakTopM = new THREE.MeshStandardMaterial({{color:0xedd3b0, roughness:0.46}});
          const blackSteelM = new THREE.MeshStandardMaterial({{color:0x1c222d, roughness:0.45, metalness:0.3}});
          const meshChairM = new THREE.MeshStandardMaterial({{color:0x222936, roughness:0.75}});
          const dividerM = new THREE.MeshStandardMaterial({{color:0xd6d3cb, roughness:0.85}});

          // Back wall left: Warm Wooden Slat Feature Wall + ZEUS Backlit Brand Sign
          const slatBack = new THREE.Mesh(new THREE.BoxGeometry(7.2, 4.4, 0.22), new THREE.MeshStandardMaterial({{color:0x2b1d12}}));
          slatBack.position.set(-11.4, 2.2, -11.9); scene.add(slatBack);
          for(let s=0; s<22; s++){{
            const slat = new THREE.Mesh(new THREE.BoxGeometry(0.16, 4.3, 0.14), woodSlatM);
            slat.position.set(-14.8 + s*0.32, 2.2, -11.74); slat.castShadow=true; scene.add(slat);
          }}
          // High-Contrast 3D Backlit ZEUS BIOSCIENCE Architectural Plaque on Wooden Slats
          const signC = document.createElement('canvas'); signC.width=1024; signC.height=320;
          const scx = signC.getContext('2d');
          scx.fillStyle='#08101f'; scx.fillRect(0,0,1024,320);
          scx.strokeStyle='#d4af37'; scx.lineWidth=10; scx.strokeRect(10,10,1004,300);
          scx.strokeStyle='#38bdf8'; scx.lineWidth=4;
          scx.beginPath(); scx.moveTo(56,64); scx.lineTo(310,64); scx.moveTo(714,64); scx.lineTo(968,64); scx.stroke();
          scx.textAlign='center';
          scx.font='800 108px Inter,sans-serif'; scx.fillStyle='#ffffff';
          scx.shadowColor='rgba(56,189,248,0.65)'; scx.shadowBlur=18;
          scx.fillText('ZEUS', 512, 132);
          scx.font='700 58px Inter,sans-serif'; scx.fillStyle='#e0f2fe'; scx.shadowBlur=10;
          scx.fillText('B I O S C I E N C E', 512, 212);
          scx.font='600 30px Inter,sans-serif'; scx.fillStyle='#fde68a'; scx.shadowBlur=6;
          scx.fillText('MARKETING HQ  •  VIRTUAL OFFICE', 512, 272);
          const signTex = new THREE.CanvasTexture(signC);
          signTex.anisotropy = renderer.capabilities.getMaxAnisotropy();
          const signPlaque = new THREE.Mesh(
            new THREE.BoxGeometry(5.8, 1.75, 0.16),
            [
              darkFrame, darkFrame, darkFrame, darkFrame,
              new THREE.MeshBasicMaterial({{map:signTex}}),
              darkFrame
            ]
          );
          signPlaque.position.set(-11.4, 2.75, -11.54);
          signPlaque.castShadow = true;
          scene.add(signPlaque);

          // Credenza table under wooden slat wall
          const cred = new THREE.Mesh(new THREE.BoxGeometry(3.4, 0.85, 0.65), new THREE.MeshStandardMaterial({{color:0x3f2e21, roughness:0.6}}));
          cred.position.set(-11.4, 0.42, -11.2); cred.castShadow=true; scene.add(cred);

          // Reception Desk & Secretary in front of ZEUS BIOSCIENCE Sign (answering phone calls)
          const recX = -11.4, recZ = -9.1;
          const recTop = new THREE.Mesh(new THREE.BoxGeometry(2.45, 0.08, 0.96), oakTopM);
          recTop.position.set(recX, 0.76, recZ); recTop.castShadow=true; recTop.receiveShadow=true; scene.add(recTop);
          const recModesty = new THREE.Mesh(new THREE.BoxGeometry(2.35, 0.72, 0.08), new THREE.MeshStandardMaterial({{color:0x5c3a21, roughness:0.52}}));
          recModesty.position.set(recX, 0.38, recZ + 0.42); recModesty.castShadow=true; scene.add(recModesty);
          [[-1.12,-0.38],[1.12,-0.38]].forEach(([lx,lz])=>{{
            const rl = new THREE.Mesh(new THREE.BoxGeometry(0.06,0.74,0.06), blackSteelM);
            rl.position.set(recX+lx, 0.37, recZ+lz); scene.add(rl);
          }});
          // Reception monitor, keyboard & office desk phone with active call LED
          const recMonStand = new THREE.Mesh(new THREE.BoxGeometry(0.18, 0.24, 0.14), blackSteelM);
          recMonStand.position.set(recX + 0.35, 0.90, recZ + 0.12); scene.add(recMonStand);
          const recMon = new THREE.Mesh(new THREE.BoxGeometry(0.78, 0.44, 0.04), blackSteelM);
          recMon.position.set(recX + 0.35, 1.12, recZ + 0.14); scene.add(recMon);
          const recPhoneBase = new THREE.Mesh(new THREE.BoxGeometry(0.24, 0.06, 0.20), blackSteelM);
          recPhoneBase.position.set(recX - 0.55, 0.83, recZ - 0.05); scene.add(recPhoneBase);
          const recCallLed = new THREE.Mesh(new THREE.SphereGeometry(0.025, 8, 8), new THREE.MeshBasicMaterial({{color:0x22c55e}}));
          recCallLed.position.set(recX - 0.50, 0.87, recZ - 0.10); scene.add(recCallLed);

          // Secretary figure seated behind Reception Desk answering phone calls
          const secG = new THREE.Group();
          secG.position.set(recX, -0.28, recZ - 0.68);
          const secSuitM = new THREE.MeshStandardMaterial({{color:0x0f766e, roughness:0.6}});
          const secSkinM = new THREE.MeshStandardMaterial({{color:0xf6d3b5, roughness:0.68}});
          const secHairM = new THREE.MeshStandardMaterial({{color:0x3b2314, roughness:0.75}});
          const secShirtM = new THREE.MeshStandardMaterial({{color:0xf8fafc, roughness:0.55}});
          [-0.09, 0.09].forEach(lx=>{{
            const sl = new THREE.Mesh(new THREE.CylinderGeometry(0.066,0.052,0.44,10), new THREE.MeshStandardMaterial({{color:0x1e293b}}));
            sl.position.set(lx, 0.65, 0.22); sl.rotation.x = -1.42; secG.add(sl);
          }});
          const secTorso = new THREE.Mesh(new THREE.BoxGeometry(0.35, 0.54, 0.20), secSuitM);
          secTorso.position.y = 1.12; secTorso.castShadow=true; secG.add(secTorso);
          const secShirt = new THREE.Mesh(new THREE.BoxGeometry(0.12, 0.32, 0.214), secShirtM);
          secShirt.position.set(0, 1.19, 0.005); secG.add(secShirt);
          const secArmL = new THREE.Group(); secArmL.position.set(-0.22, 1.35, 0);
          const secSlL = new THREE.Mesh(new THREE.CylinderGeometry(0.052,0.044,0.44,10), secSuitM); secSlL.position.y=-0.22; secArmL.add(secSlL);
          const secHdL = new THREE.Mesh(new THREE.SphereGeometry(0.042,8,8), secSkinM); secHdL.position.y=-0.46; secArmL.add(secHdL);
          secArmL.rotation.x = -0.82; secG.add(secArmL);
          const secArmR = new THREE.Group(); secArmR.position.set(0.22, 1.35, 0);
          const secSlR = new THREE.Mesh(new THREE.CylinderGeometry(0.052,0.044,0.44,10), secSuitM); secSlR.position.y=-0.22; secArmR.add(secSlR);
          const secHdR = new THREE.Mesh(new THREE.SphereGeometry(0.042,8,8), secSkinM); secHdR.position.y=-0.46; secArmR.add(secHdR);
          // Telephone handset held to ear
          const handset = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.20, 0.05), blackSteelM);
          handset.position.set(-0.04, -0.44, 0.05); handset.rotation.z = 0.25; secArmR.add(handset);
          secArmR.rotation.x = -2.05; secArmR.rotation.z = -0.28; secG.add(secArmR);
          const secHead = new THREE.Mesh(new THREE.SphereGeometry(0.165,16,16), secSkinM);
          secHead.position.y = 1.62; secHead.castShadow=true; secG.add(secHead);
          const secHair = new THREE.Mesh(new THREE.SphereGeometry(0.174,14,10,0,Math.PI*2,0,Math.PI*0.56), secHairM);
          secHair.position.set(0,1.65,-0.015); secG.add(secHair);
          const secBun = new THREE.Mesh(new THREE.SphereGeometry(0.13,12,12), secHairM);
          secBun.scale.set(1.05,1.25,0.8); secBun.position.set(0,1.54,-0.13); secG.add(secBun);
          scene.add(secG);

          const secTag = document.createElement('div');
          secTag.className = 'etag';
          secTag.innerHTML =
            '<span style="width:7px;height:7px;border-radius:50%;background:#22c55e;box-shadow:0 0 6px #22c55e;"></span>' +
            '<span>Reception &bull; Phone Calls</span>' +
            '<span class="eav" style="background:#0f766e;">SC</span>';
          lbls.appendChild(secTag);

          // Back wall center-right: Panoramic Floor-to-Ceiling Windows with Dark Mullions
          const winBack = new THREE.Mesh(new THREE.BoxGeometry(23.2, 4.2, 0.18), winGlass);
          winBack.position.set(3.9, 2.1, -11.9); scene.add(winBack);
          const headerBeam = new THREE.Mesh(new THREE.BoxGeometry(31.2, 0.45, 0.45), darkFrame);
          headerBeam.position.set(0, 4.4, -11.85); scene.add(headerBeam);
          for(let m=-7.5; m<=15.3; m+=3.8){{
            const mul = new THREE.Mesh(new THREE.BoxGeometry(0.16, 4.4, 0.28), darkFrame);
            mul.position.set(m, 2.2, -11.82); scene.add(mul);
          }}
          // Left cream architectural wall + dark entrance door
          const leftWall = new THREE.Mesh(new THREE.BoxGeometry(0.26, 4.4, 24), wallCream);
          leftWall.position.set(-15.4, 2.2, 0); leftWall.receiveShadow=true; scene.add(leftWall);
          const doorF = new THREE.Mesh(new THREE.BoxGeometry(0.32, 3.0, 2.0), darkFrame);
          doorF.position.set(-15.35, 1.5, -7.8); scene.add(doorF);
          // Right panoramic glass window wall
          const rightWin = new THREE.Mesh(new THREE.BoxGeometry(0.18, 4.2, 24), winGlass);
          rightWin.position.set(15.4, 2.1, 0); scene.add(rightWin);
          for(let rz=-11.5; rz<=11.5; rz+=4.6){{
            const rm = new THREE.Mesh(new THREE.BoxGeometry(0.28, 4.4, 0.16), darkFrame);
            rm.position.set(15.35, 2.2, rz); scene.add(rm);
          }}

          // Executive Lounge Corner (Rug + 2 Cognac Leather Armchairs + Black Coffee Table)
          const lRug = new THREE.Mesh(new THREE.BoxGeometry(4.6, 0.04, 3.4), new THREE.MeshStandardMaterial({{color:0x9ca3af, roughness:0.95}}));
          lRug.position.set(-4.6, 0.02, -8.8); lRug.receiveShadow=true; scene.add(lRug);
          const leatherM = new THREE.MeshStandardMaterial({{color:0x92400e, roughness:0.48}});
          [[-6.0,-9.0,0.45],[-3.2,-9.0,-0.45]].forEach(([lx,lz,ry])=>{{
            const ch = new THREE.Group(); ch.position.set(lx,0,lz); ch.rotation.y=ry;
            const seat = new THREE.Mesh(new THREE.BoxGeometry(1.0,0.22,0.9), leatherM); seat.position.y=0.42; seat.castShadow=true; ch.add(seat);
            const back = new THREE.Mesh(new THREE.BoxGeometry(1.0,0.75,0.2), leatherM); back.position.set(0,0.78,-0.38); back.rotation.x=-0.18; back.castShadow=true; ch.add(back);
            [[-0.4,-0.35],[0.4,-0.35],[-0.4,0.35],[0.4,0.35]].forEach(([cx,cz])=>{{
              const lg = new THREE.Mesh(new THREE.CylinderGeometry(0.03,0.025,0.38,8), blackSteelM); lg.position.set(cx,0.19,cz); ch.add(lg);
            }});
            scene.add(ch);
          }});
          const cTbl = new THREE.Mesh(new THREE.CylinderGeometry(0.62,0.62,0.06,20), blackSteelM);
          cTbl.position.set(-4.6,0.45,-8.6); cTbl.castShadow=true; scene.add(cTbl);
          const cStem = new THREE.Mesh(new THREE.CylinderGeometry(0.08,0.22,0.44,12), blackSteelM);
          cStem.position.set(-4.6,0.22,-8.6); scene.add(cStem);

          // Heritage Cafe Corner (Between Lounge & Glass Conference Room) — Şef: Mengli
          const cafeX = 1.6, cafeZ = -8.6;
          const cafeRug = new THREE.Mesh(
            new THREE.BoxGeometry(5.2, 0.045, 4.4),
            new THREE.MeshStandardMaterial({{color:0x6b4f3a, roughness:0.88}})
          );
          cafeRug.position.set(cafeX, 0.022, cafeZ); cafeRug.receiveShadow=true; scene.add(cafeRug);
          const walnutM = new THREE.MeshStandardMaterial({{color:0x5c3a21, roughness:0.52}});
          const marbleM = new THREE.MeshStandardMaterial({{color:0xf8fafc, roughness:0.25}});
          const brassM  = new THREE.MeshStandardMaterial({{color:0xd4af37, roughness:0.3, metalness:0.65}});
          const chromeM = new THREE.MeshStandardMaterial({{color:0xdbe4ee, roughness:0.22, metalness:0.8}});
          // Main Espresso Counter + Marble Top + Brass Kickplate
          const cBar = new THREE.Mesh(new THREE.BoxGeometry(3.8, 1.02, 0.92), walnutM);
          cBar.position.set(cafeX, 0.51, cafeZ + 0.65); cBar.castShadow=true; cBar.receiveShadow=true; scene.add(cBar);
          const cTop = new THREE.Mesh(new THREE.BoxGeometry(3.96, 0.08, 1.04), marbleM);
          cTop.position.set(cafeX, 1.06, cafeZ + 0.65); cTop.castShadow=true; scene.add(cTop);
          const cTrim = new THREE.Mesh(new THREE.BoxGeometry(3.84, 0.08, 0.96), brassM);
          cTrim.position.set(cafeX, 0.08, cafeZ + 0.65); scene.add(cTrim);
          // Back Coffee Bar Credenza & Shelves
          const bShelf = new THREE.Mesh(new THREE.BoxGeometry(3.6, 0.9, 0.6), walnutM);
          bShelf.position.set(cafeX, 0.45, cafeZ - 1.55); bShelf.castShadow=true; scene.add(bShelf);
          // Commercial Chrome Espresso Machine on Counter
          const espBody = new THREE.Mesh(new THREE.BoxGeometry(0.76, 0.50, 0.46), chromeM);
          espBody.position.set(cafeX - 0.95, 1.35, cafeZ + 0.60); espBody.castShadow=true; scene.add(espBody);
          const espGlow = new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.06, 0.04), new THREE.MeshBasicMaterial({{color:0xfbbf24}}));
          espGlow.position.set(cafeX - 0.95, 1.48, cafeZ + 0.84); scene.add(espGlow);
          // Glass Pastry Display Case + Golden Croissants/Pastries
          const pBase = new THREE.Mesh(new THREE.BoxGeometry(0.86, 0.06, 0.48), walnutM);
          pBase.position.set(cafeX + 1.0, 1.13, cafeZ + 0.62); scene.add(pBase);
          const pGlass = new THREE.Mesh(new THREE.BoxGeometry(0.84, 0.36, 0.46), glassPartM);
          pGlass.position.set(cafeX + 1.0, 1.34, cafeZ + 0.62); scene.add(pGlass);
          [-0.22, 0.0, 0.22].forEach(px=>{{
            const pastry = new THREE.Mesh(new THREE.SphereGeometry(0.08, 10, 8), new THREE.MeshStandardMaterial({{color:0xd97706, roughness:0.6}}));
            pastry.scale.set(1.2, 0.7, 0.9); pastry.position.set(cafeX + 1.0 + px, 1.22, cafeZ + 0.62); scene.add(pastry);
          }});
          // Ceramic Coffee Mugs on Bar
          [-0.25, 0.05].forEach(mx=>{{
            const mug = new THREE.Mesh(new THREE.CylinderGeometry(0.055, 0.048, 0.11, 10), marbleM);
            mug.position.set(cafeX + mx, 1.16, cafeZ + 0.82); scene.add(mug);
          }});
          // 2 Brass & Leather Bar Stools in Front of Heritage Cafe
          [cafeX - 0.85, cafeX + 0.85].forEach(sx=>{{
            const st = new THREE.Group(); st.position.set(sx, 0, cafeZ + 1.55);
            const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.16, 0.72, 12), blackSteelM);
            pole.position.y = 0.36; st.add(pole);
            const cush = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.22, 0.09, 14), leatherM);
            cush.position.y = 0.75; cush.castShadow=true; st.add(cush);
            scene.add(st);
          }});
          // Backlit "HERITAGE CAFE" Canopy Sign above the Bar
          const cafeSignC = document.createElement('canvas'); cafeSignC.width=512; cafeSignC.height=128;
          const cscx = cafeSignC.getContext('2d');
          cscx.fillStyle='#2b1d12'; cscx.fillRect(0,0,512,128);
          cscx.strokeStyle='#d4af37'; cscx.lineWidth=6; cscx.strokeRect(6,6,500,116);
          cscx.font='700 40px Inter,sans-serif'; cscx.textAlign='center'; cscx.fillStyle='#fde68a';
          cscx.shadowColor='#f59e0b'; cscx.shadowBlur=14;
          cscx.fillText('HERITAGE CAFE', 256, 62);
          cscx.font='600 22px Inter,sans-serif'; cscx.fillStyle='#fef3c7'; cscx.shadowBlur=4;
          cscx.fillText('ŞEF: MENGLİ', 256, 100);
          const cafeSign = new THREE.Mesh(
            new THREE.BoxGeometry(3.4, 0.82, 0.12),
            new THREE.MeshBasicMaterial({{map:new THREE.CanvasTexture(cafeSignC)}})
          );
          cafeSign.position.set(cafeX, 3.05, cafeZ - 1.65); scene.add(cafeSign);
          [cafeX - 1.4, cafeX + 1.4].forEach(px=>{{
            const rod = new THREE.Mesh(new THREE.CylinderGeometry(0.03,0.03,1.2,8), brassM);
            rod.position.set(px, 3.75, cafeZ - 1.65); scene.add(rod);
          }});

          // Chef Mengli (Şef: Mengli) standing behind the Heritage Cafe bar!
          const chefG = new THREE.Group();
          chefG.position.set(cafeX, 0, cafeZ - 0.35);
          const chefCoatM = new THREE.MeshStandardMaterial({{color:0xf8fafc, roughness:0.5}});
          const apronM    = new THREE.MeshStandardMaterial({{color:0x3f2e21, roughness:0.7}});
          const chefSkinM = new THREE.MeshStandardMaterial({{color:0xf6d3b5, roughness:0.68}});
          const chefHairM = new THREE.MeshStandardMaterial({{color:0x1e293b, roughness:0.75}});
          [-0.10, 0.10].forEach(lx=>{{
            const cl = new THREE.Mesh(new THREE.CylinderGeometry(0.072,0.056,0.78,10), blackSteelM);
            cl.position.set(lx, 0.39, 0); chefG.add(cl);
          }});
          const cTorso = new THREE.Mesh(new THREE.BoxGeometry(0.39, 0.56, 0.22), chefCoatM);
          cTorso.position.y = 1.10; cTorso.castShadow=true; chefG.add(cTorso);
          const cApron = new THREE.Mesh(new THREE.BoxGeometry(0.36, 0.54, 0.24), apronM);
          cApron.position.set(0, 0.80, 0.01); chefG.add(cApron);
          const cArmL = new THREE.Group(); cArmL.position.set(-0.24, 1.34, 0);
          const cSlL = new THREE.Mesh(new THREE.CylinderGeometry(0.056,0.046,0.44,10), chefCoatM); cSlL.position.y=-0.22; cArmL.add(cSlL);
          const cHdL = new THREE.Mesh(new THREE.SphereGeometry(0.044,8,8), chefSkinM); cHdL.position.y=-0.46; cArmL.add(cHdL);
          chefG.add(cArmL);
          const cArmR = new THREE.Group(); cArmR.position.set(0.24, 1.34, 0);
          const cSlR = new THREE.Mesh(new THREE.CylinderGeometry(0.056,0.046,0.44,10), chefCoatM); cSlR.position.y=-0.22; cArmR.add(cSlR);
          const cHdR = new THREE.Mesh(new THREE.SphereGeometry(0.044,8,8), chefSkinM); cHdR.position.y=-0.46; cArmR.add(cHdR);
          chefG.add(cArmR);
          const cHead = new THREE.Mesh(new THREE.SphereGeometry(0.165,16,16), chefSkinM);
          cHead.position.y = 1.61; cHead.castShadow=true; chefG.add(cHead);
          const cHair = new THREE.Mesh(new THREE.SphereGeometry(0.172,14,10,0,Math.PI*2,0,Math.PI*0.5), chefHairM);
          cHair.position.set(0,1.63,-0.01); chefG.add(cHair);
          // Classic White Chef Hat (Toque)
          const toqueBand = new THREE.Mesh(new THREE.CylinderGeometry(0.155, 0.155, 0.14, 16), chefCoatM);
          toqueBand.position.y = 1.77; chefG.add(toqueBand);
          const toquePuff = new THREE.Mesh(new THREE.SphereGeometry(0.19, 14, 12), chefCoatM);
          toquePuff.scale.set(1.05, 0.78, 1.05); toquePuff.position.y = 1.92; chefG.add(toquePuff);
          scene.add(chefG);

          const chefTag = document.createElement('div');
          chefTag.className = 'etag head';
          chefTag.innerHTML =
            '<span style="width:7px;height:7px;border-radius:50%;background:#fbbf24;box-shadow:0 0 6px #fbbf24;"></span>' +
            '<span>Heritage Cafe &bull; Şef: Mengli</span>' +
            '<span class="eav" style="background:#92400e;">ME</span>';
          lbls.appendChild(chefTag);

          // Frameless Glass Conference Room (Right-Back Corner)
          const confCarpet = new THREE.Mesh(new THREE.BoxGeometry(8.8, 0.04, 6.8), new THREE.MeshStandardMaterial({{color:0x8e9fae, roughness:0.95}}));
          confCarpet.position.set(10.2, 0.02, -7.8); confCarpet.receiveShadow=true; scene.add(confCarpet);
          const gFront = new THREE.Mesh(new THREE.BoxGeometry(8.8, 3.6, 0.08), glassPartM);
          gFront.position.set(10.2, 1.8, -4.4); scene.add(gFront);
          const gLeft = new THREE.Mesh(new THREE.BoxGeometry(0.08, 3.6, 6.8), glassPartM);
          gLeft.position.set(5.8, 1.8, -7.8); scene.add(gLeft);
          [[5.8,-4.4],[8.8,-4.4],[11.6,-4.4],[14.6,-4.4],[5.8,-7.8],[5.8,-11.2]].forEach(([px,pz])=>{{
            const post = new THREE.Mesh(new THREE.BoxGeometry(0.09, 3.65, 0.09), darkFrame);
            post.position.set(px, 1.82, pz); scene.add(post);
          }});
          // Conference Table + 6 Ergonomic Swivel Chairs
          const confTbl = new THREE.Mesh(new THREE.BoxGeometry(4.4, 0.1, 2.0), oakTopM);
          confTbl.position.set(10.2, 0.78, -7.8); confTbl.castShadow=true; confTbl.receiveShadow=true; scene.add(confTbl);
          [[-1.6,0],[1.6,0]].forEach(([tx,tz])=>{{
            const tlg = new THREE.Mesh(new THREE.BoxGeometry(0.22, 0.74, 1.3), blackSteelM);
            tlg.position.set(10.2+tx, 0.37, -7.8+tz); scene.add(tlg);
          }});

          // Helper: Realistic Ergonomic Black Mesh Swivel Office Chair
          function addOfficeChair(x, z, rotY){{
            const cg = new THREE.Group(); cg.position.set(x, 0, z); cg.rotation.y = rotY;
            const stem = new THREE.Mesh(new THREE.CylinderGeometry(0.045,0.045,0.40,10), blackSteelM);
            stem.position.y = 0.22; cg.add(stem);
            for(let w=0; w<5; w++){{
              const ang = (w/5)*Math.PI*2;
              const arm = new THREE.Mesh(new THREE.BoxGeometry(0.045,0.035,0.34), blackSteelM);
              arm.position.set(Math.sin(ang)*0.16, 0.05, Math.cos(ang)*0.16);
              arm.rotation.y = ang; cg.add(arm);
            }}
            const seat = new THREE.Mesh(new THREE.BoxGeometry(0.56,0.08,0.52), meshChairM);
            seat.position.set(0, 0.46, 0); seat.castShadow=true; cg.add(seat);
            const back = new THREE.Mesh(new THREE.BoxGeometry(0.52,0.62,0.07), meshChairM);
            back.position.set(0, 0.80, -0.24); back.rotation.x = -0.10; back.castShadow=true; cg.add(back);
            [-0.29,0.29].forEach(ax=>{{
              const ar = new THREE.Mesh(new THREE.BoxGeometry(0.05,0.05,0.36), blackSteelM);
              ar.position.set(ax, 0.64, -0.02); cg.add(ar);
            }});
            scene.add(cg);
            return cg;
          }}
          // 6 chairs around Glass Conference Table
          [[8.8,-6.5,Math.PI],[10.2,-6.5,Math.PI],[11.6,-6.5,Math.PI],[8.8,-9.1,0],[10.2,-9.1,0],[11.6,-9.1,0]].forEach(([cx,cz,ry])=>addOfficeChair(cx,cz,ry));

          // Helper: Lush Peach/Terracotta Potted Plant (exact aesthetic from reference)
          function addTerracottaPlant(x, z, sc){{
            const pg = new THREE.Group(); pg.position.set(x, 0, z);
            const pot = new THREE.Mesh(
              new THREE.SphereGeometry(0.48*sc, 16, 12),
              new THREE.MeshStandardMaterial({{color:0xf0bfa0, roughness:0.72}})
            );
            pot.scale.set(1, 0.85, 1); pot.position.y = 0.36*sc; pot.castShadow=true; pg.add(pot);
            const leafCols = [0x86efac, 0x4ade80, 0x22c55e, 0xa7f3d0];
            for(let l=0; l<9; l++){{
              const ang = (l/9)*Math.PI*2 + (l%2)*0.3;
              const rad = (0.28 + (l%3)*0.14)*sc;
              const leaf = new THREE.Mesh(
                new THREE.SphereGeometry(0.28*sc, 10, 8),
                new THREE.MeshStandardMaterial({{color:leafCols[l%leafCols.length], roughness:0.65}})
              );
              leaf.scale.set(1.35, 0.32, 0.78);
              leaf.position.set(Math.cos(ang)*rad, (0.86 + (l%3)*0.18)*sc, Math.sin(ang)*rad);
              leaf.rotation.set(0.35, -ang, 0.25);
              leaf.castShadow = true;
              pg.add(leaf);
            }}
            scene.add(pg);
          }}
          // Strategic lush plants at pod ends & architectural corners (removed bottom-left plant for Full Camera Studio)
          [
            [-8.4,-10.8,1.15],[-13.8,-3.2,1.25],[-3.6,-2.5,1.05],[3.4,-1.0,1.15],
            [6.6,-5.6,1.05],[13.8,-1.8,1.15],[-13.5,6.6,1.2],[-0.5,6.8,1.05],
            [14.2,8.8,1.2]
          ].forEach(([px,pz,s])=>addTerracottaPlant(px,pz,s));

          // Full Video & Content Studio (Bottom-Left: Backdrop, Studio Chair, Key/Fill Softbox Lights & Camera in the middle)
          const stX = -12.7, stZ = 9.6;
          const stRug = new THREE.Mesh(
            new THREE.BoxGeometry(4.0, 0.04, 3.4),
            new THREE.MeshStandardMaterial({{color:0x1e293b, roughness:0.9}})
          );
          stRug.position.set(stX, 0.02, stZ); stRug.receiveShadow=true; scene.add(stRug);
          // Studio Backdrop Stand & Seamless Screen (along left side)
          [-1.35, 1.35].forEach(bz=>{{
            const bPole = new THREE.Mesh(new THREE.CylinderGeometry(0.035,0.04,2.55,10), blackSteelM);
            bPole.position.set(stX - 1.75, 1.28, stZ + bz); scene.add(bPole);
          }});
          const bBar = new THREE.Mesh(new THREE.CylinderGeometry(0.03,0.03,2.85,10), blackSteelM);
          bBar.rotation.x = Math.PI/2; bBar.position.set(stX - 1.75, 2.52, stZ); scene.add(bBar);
          const bScreen = new THREE.Mesh(
            new THREE.BoxGeometry(0.06, 2.35, 2.6),
            new THREE.MeshStandardMaterial({{color:0x0f2942, roughness:0.85}})
          );
          bScreen.position.set(stX - 1.72, 1.25, stZ); bScreen.castShadow=true; scene.add(bScreen);
          // Studio Presenter / Director Chair in front of Backdrop
          const stChair = new THREE.Group(); stChair.position.set(stX - 1.05, 0, stZ); stChair.rotation.y = Math.PI/2;
          const stCBase = new THREE.Mesh(new THREE.CylinderGeometry(0.045,0.22,0.44,12), blackSteelM);
          stCBase.position.y = 0.22; stChair.add(stCBase);
          const stCSeat = new THREE.Mesh(new THREE.BoxGeometry(0.56,0.09,0.52), new THREE.MeshStandardMaterial({{color:0x0f172a, roughness:0.6}}));
          stCSeat.position.y = 0.48; stCSeat.castShadow=true; stChair.add(stCSeat);
          const stCBack = new THREE.Mesh(new THREE.BoxGeometry(0.54,0.56,0.08), new THREE.MeshStandardMaterial({{color:0x0f172a, roughness:0.6}}));
          stCBack.position.set(0, 0.78, -0.23); stCBack.castShadow=true; stChair.add(stCBack);
          [-0.29,0.29].forEach(ax=>{{
            const stAr = new THREE.Mesh(new THREE.BoxGeometry(0.05,0.05,0.36), blackSteelM);
            stAr.position.set(ax, 0.65, -0.02); stChair.add(stAr);
          }});
          scene.add(stChair);
          // 2 Studio Softbox Lights on Stands (Key + Fill lights angled toward Studio Chair)
          [[stX + 0.35, stZ - 1.25, -0.65], [stX + 0.35, stZ + 1.25, -2.45]].forEach(([lx, lz, lrot])=>{{
            const lg = new THREE.Group(); lg.position.set(lx, 0, lz); lg.rotation.y = lrot;
            const lStand = new THREE.Mesh(new THREE.CylinderGeometry(0.03,0.045,1.95,10), blackSteelM);
            lStand.position.y = 0.98; lg.add(lStand);
            const lBox = new THREE.Mesh(new THREE.BoxGeometry(0.46,0.36,0.28), blackSteelM);
            lBox.position.set(0, 1.98, 0); lBox.rotation.x = 0.22; lg.add(lBox);
            const lDiff = new THREE.Mesh(new THREE.PlaneGeometry(0.42,0.32), new THREE.MeshBasicMaterial({{color:0xfef9c3}}));
            lDiff.position.set(0, 1.95, 0.145); lDiff.rotation.x = 0.22; lg.add(lDiff);
            scene.add(lg);
          }});
          // Cinema / Studio Camera on Tripod in the middle of the Studio (aimed at Studio Chair)
          const camG = new THREE.Group();
          camG.position.set(stX + 0.55, 0, stZ);
          camG.rotation.y = -Math.PI/2;
          [[0,0.42],[-0.36,-0.22],[0.36,-0.22]].forEach(([tx,tz])=>{{
            const tLeg = new THREE.Mesh(new THREE.CylinderGeometry(0.028,0.022,1.38,8), blackSteelM);
            tLeg.position.set(tx*0.5, 0.66, tz*0.5);
            tLeg.rotation.z = -tx*0.42; tLeg.rotation.x = tz*0.42;
            tLeg.castShadow=true; camG.add(tLeg);
          }});
          const camHead = new THREE.Mesh(new THREE.CylinderGeometry(0.10,0.10,0.14,12), blackSteelM);
          camHead.position.y = 1.32; camG.add(camHead);
          const camBody = new THREE.Mesh(new THREE.BoxGeometry(0.32,0.28,0.48), new THREE.MeshStandardMaterial({{color:0x111827, roughness:0.35, metalness:0.4}}));
          camBody.position.set(0, 1.50, 0.02); camBody.castShadow=true; camG.add(camBody);
          const camLens = new THREE.Mesh(new THREE.CylinderGeometry(0.11,0.095,0.28,16), blackSteelM);
          camLens.rotation.x = Math.PI/2; camLens.position.set(0, 1.50, 0.36); camG.add(camLens);
          const camMatte = new THREE.Mesh(new THREE.BoxGeometry(0.28,0.22,0.12), blackSteelM);
          camMatte.position.set(0, 1.50, 0.50); camG.add(camMatte);
          const camHandle = new THREE.Mesh(new THREE.BoxGeometry(0.06,0.06,0.34), blackSteelM);
          camHandle.position.set(0, 1.70, 0.02); camG.add(camHandle);
          const camRec = new THREE.Mesh(new THREE.SphereGeometry(0.035, 10, 10), new THREE.MeshBasicMaterial({{color:0xef4444}}));
          camRec.position.set(0.14, 1.64, 0.24); camG.add(camRec);
          scene.add(camG);

          const studioTag = document.createElement('div');
          studioTag.className = 'etag';
          studioTag.innerHTML =
            '<span style="width:7px;height:7px;border-radius:50%;background:#ef4444;box-shadow:0 0 6px #ef4444;"></span>' +
            '<span>Video Studio &bull; Cam &amp; Lights</span>' +
            '<span class="eav" style="background:#dc2626;">VS</span>';
          lbls.appendChild(studioTag);

          // CEO Prof. Dr. Volkan Baltacı seated at a Big Executive Desk at bottom-center
          const ceoX = 0.4, ceoZ = 9.2;
          const ceoDeskTop = new THREE.Mesh(
            new THREE.BoxGeometry(3.6, 0.10, 1.35),
            new THREE.MeshStandardMaterial({{color:0x5c3a21, roughness:0.38}})
          );
          ceoDeskTop.position.set(ceoX, 0.78, ceoZ); ceoDeskTop.castShadow=true; ceoDeskTop.receiveShadow=true; scene.add(ceoDeskTop);
          const ceoDeskFront = new THREE.Mesh(
            new THREE.BoxGeometry(3.4, 0.72, 0.10),
            new THREE.MeshStandardMaterial({{color:0x3f2e21, roughness:0.55}})
          );
          ceoDeskFront.position.set(ceoX, 0.38, ceoZ - 0.58); ceoDeskFront.castShadow=true; scene.add(ceoDeskFront);
          const ceoDeskTrim = new THREE.Mesh(
            new THREE.BoxGeometry(3.62, 0.04, 1.37),
            brassM
          );
          ceoDeskTrim.position.set(ceoX, 0.73, ceoZ); scene.add(ceoDeskTrim);
          [[-1.65,0.52],[1.65,0.52],[-1.65,-0.52],[1.65,-0.52]].forEach(([lx,lz])=>{{
            const cLeg = new THREE.Mesh(new THREE.BoxGeometry(0.08,0.74,0.08), blackSteelM);
            cLeg.position.set(ceoX+lx, 0.37, ceoZ+lz); cLeg.castShadow=true; scene.add(cLeg);
          }});
          // Ultrawide CEO Monitor + Brass Executive Lamp
          const ceoMonSt = new THREE.Mesh(new THREE.BoxGeometry(0.14,0.26,0.12), blackSteelM);
          ceoMonSt.position.set(ceoX, 0.94, ceoZ - 0.34); scene.add(ceoMonSt);
          const ceoMon = new THREE.Mesh(new THREE.BoxGeometry(1.55,0.56,0.05), blackSteelM);
          ceoMon.position.set(ceoX, 1.18, ceoZ - 0.32); ceoMon.castShadow=true; scene.add(ceoMon);
          const ceoScr = new THREE.Mesh(new THREE.PlaneGeometry(1.46,0.48), screenMatA);
          ceoScr.position.set(ceoX, 1.18, ceoZ - 0.29); scene.add(ceoScr);
          const ceoLamp = new THREE.Mesh(new THREE.CylinderGeometry(0.16,0.06,0.28,12), brassM);
          ceoLamp.position.set(ceoX + 1.35, 0.96, ceoZ - 0.25); scene.add(ceoLamp);
          // Executive Leather Swivel Chair behind CEO Desk
          const ceoChair = new THREE.Group(); ceoChair.position.set(ceoX, 0, ceoZ + 0.84); ceoChair.rotation.y = Math.PI;
          const ccStem = new THREE.Mesh(new THREE.CylinderGeometry(0.05,0.22,0.44,12), blackSteelM);
          ccStem.position.y = 0.22; ceoChair.add(ccStem);
          const ccSeat = new THREE.Mesh(new THREE.BoxGeometry(0.66,0.10,0.58), leatherM);
          ccSeat.position.y = 0.48; ccSeat.castShadow=true; ceoChair.add(ccSeat);
          const ccBack = new THREE.Mesh(new THREE.BoxGeometry(0.62,0.78,0.10), leatherM);
          ccBack.position.set(0, 0.88, -0.26); ccBack.castShadow=true; ceoChair.add(ccBack);
          scene.add(ceoChair);

          const ceoHalo = new THREE.Mesh(
            new THREE.TorusGeometry(1.22, 0.04, 12, 48),
            new THREE.MeshBasicMaterial({{color:0xfbbf24, transparent:true, opacity:0.88}})
          );
          ceoHalo.rotation.x = Math.PI/2; ceoHalo.position.set(ceoX, 0.035, ceoZ + 0.84); scene.add(ceoHalo);
          const ceoG = new THREE.Group();
          ceoG.position.set(ceoX, -0.28, ceoZ + 0.84);
          ceoG.rotation.y = Math.PI;
          const ceoSuitM = new THREE.MeshStandardMaterial({{color:0x172554, roughness:0.55}});
          const ceoPantM = new THREE.MeshStandardMaterial({{color:0x0f172a, roughness:0.7}});
          const ceoSkinM = new THREE.MeshStandardMaterial({{color:0xf6d3b5, roughness:0.68}});
          const ceoHairM = new THREE.MeshStandardMaterial({{color:0x334155, roughness:0.7}});
          const ceoTieM  = new THREE.MeshStandardMaterial({{color:0xd4af37, roughness:0.35, metalness:0.4}});
          [-0.105, 0.105].forEach(lx=>{{
            const thigh = new THREE.Mesh(new THREE.CylinderGeometry(0.074,0.062,0.42,10), ceoPantM);
            thigh.rotation.x = -1.42; thigh.position.set(lx, 0.66, -0.20); ceoG.add(thigh);
            const shin = new THREE.Mesh(new THREE.CylinderGeometry(0.060,0.048,0.40,10), ceoPantM);
            shin.position.set(lx, 0.44, -0.38); ceoG.add(shin);
          }});
          const ceoTorso = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.58, 0.22), ceoSuitM);
          ceoTorso.position.y = 1.13; ceoTorso.castShadow=true; ceoG.add(ceoTorso);
          const ceoShirt = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.34, 0.232), new THREE.MeshStandardMaterial({{color:0xf8fafc}}));
          ceoShirt.position.set(0, 1.21, 0.005); ceoG.add(ceoShirt);
          const ceoTie = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.28, 0.02), ceoTieM);
          ceoTie.position.set(0, 1.15, 0.125); ceoG.add(ceoTie);
          const ceoArmL = new THREE.Group(); ceoArmL.position.set(-0.26, 1.37, 0);
          const ceoSlL = new THREE.Mesh(new THREE.CylinderGeometry(0.06,0.05,0.46,10), ceoSuitM); ceoSlL.position.y=-0.23; ceoArmL.add(ceoSlL);
          const ceoHdL = new THREE.Mesh(new THREE.SphereGeometry(0.045,10,10), ceoSkinM); ceoHdL.position.y=-0.48; ceoArmL.add(ceoHdL);
          ceoG.add(ceoArmL);
          const ceoArmR = new THREE.Group(); ceoArmR.position.set(0.26, 1.37, 0);
          const ceoSlR = new THREE.Mesh(new THREE.CylinderGeometry(0.06,0.05,0.46,10), ceoSuitM); ceoSlR.position.y=-0.23; ceoArmR.add(ceoSlR);
          const ceoHdR = new THREE.Mesh(new THREE.SphereGeometry(0.045,10,10), ceoSkinM); ceoHdR.position.y=-0.48; ceoArmR.add(ceoHdR);
          ceoG.add(ceoArmR);
          const ceoNeck = new THREE.Mesh(new THREE.CylinderGeometry(0.06,0.068,0.11,12), ceoSkinM); ceoNeck.position.y=1.45; ceoG.add(ceoNeck);
          const ceoHead = new THREE.Mesh(new THREE.SphereGeometry(0.175,18,18), ceoSkinM); ceoHead.position.y=1.64; ceoHead.castShadow=true; ceoG.add(ceoHead);
          const ceoHair = new THREE.Mesh(new THREE.SphereGeometry(0.182,16,12,0,Math.PI*2,0,Math.PI*0.54), ceoHairM);
          ceoHair.position.set(0,1.67,-0.015); ceoG.add(ceoHair);
          scene.add(ceoG);

          const ceoTag = document.createElement('div');
          ceoTag.className = 'etag head';
          ceoTag.innerHTML =
            '<span style="width:7px;height:7px;border-radius:50%;background:#fbbf24;box-shadow:0 0 6px #fbbf24;"></span>' +
            '<span>CEO &bull; Prof. Dr. Volkan Baltacı</span>' +
            '<span class="eav" style="background:#172554;">VB</span>';
          lbls.appendChild(ceoTag);

          // Helper: Modern Dual-Monitor Workstation + 3-Drawer Black Pedestal
          function addWorkstation(gx, gz, isHead){{
            const wW = isHead ? 2.8 : 2.35;
            const top = new THREE.Mesh(new THREE.BoxGeometry(wW, 0.08, 1.15), isHead ? new THREE.MeshStandardMaterial({{color:0xd8b48a, roughness:0.38}}) : oakTopM);
            top.position.set(gx, 0.76, gz); top.castShadow=true; top.receiveShadow=true; scene.add(top);
            // Black steel frame legs
            [[-wW/2+0.12,-0.46],[wW/2-0.12,-0.46],[-wW/2+0.12,0.46],[wW/2-0.12,0.46]].forEach(([lx,lz])=>{{
              const leg = new THREE.Mesh(new THREE.BoxGeometry(0.06,0.74,0.06), blackSteelM);
              leg.position.set(gx+lx, 0.37, gz+lz); leg.castShadow=true; scene.add(leg);
            }});
            // 3-drawer black under-desk pedestal cabinet
            const ped = new THREE.Mesh(new THREE.BoxGeometry(0.52, 0.68, 0.72), blackSteelM);
            ped.position.set(gx + wW/2 - 0.36, 0.35, gz + 0.05); ped.castShadow=true; scene.add(ped);
            // Privacy screen divider on back edge
            const div = new THREE.Mesh(new THREE.BoxGeometry(wW-0.06, 0.42, 0.05), dividerM);
            div.position.set(gx, 0.98, gz - 0.54); scene.add(div);
            // Dual glowing widescreen monitors (angled slightly inward like real workstations)
            [[-0.48, 0.10, screenMatA],[0.48, -0.10, screenMatB]].forEach(([mx, rot, sm])=>{{
              const st = new THREE.Mesh(new THREE.BoxGeometry(0.08,0.24,0.08), blackSteelM);
              st.position.set(gx+mx, 0.90, gz-0.30); scene.add(st);
              const bezel = new THREE.Mesh(new THREE.BoxGeometry(0.92,0.52,0.045), blackSteelM);
              bezel.position.set(gx+mx, 1.16, gz-0.27); bezel.rotation.y = rot; bezel.castShadow=true; scene.add(bezel);
              const scr = new THREE.Mesh(new THREE.PlaneGeometry(0.86,0.46), sm);
              scr.position.set(gx+mx + Math.sin(rot)*0.025, 1.16, gz-0.27 + Math.cos(rot)*0.025);
              scr.rotation.y = rot; scene.add(scr);
            }});
            // Slim keyboard & mouse
            const kb = new THREE.Mesh(new THREE.BoxGeometry(0.56,0.025,0.18), blackSteelM);
            kb.position.set(gx-0.08, 0.81, gz+0.14); scene.add(kb);
            const ms = new THREE.Mesh(new THREE.BoxGeometry(0.08,0.025,0.12), blackSteelM);
            ms.position.set(gx+0.34, 0.81, gz+0.15); scene.add(ms);
            // Ergonomic swivel chair facing the monitors
            addOfficeChair(gx, gz+0.74, Math.PI);
          }}

          // Spacious Architectural Workstation Layout (Zero Label Overlap!)
          const posMap = {{
            emp_alex:      [ 0.2, -1.2],   // Sireen — Central Head Manager Focal Desk
            emp_morgan:    [-10.8, -6.4],  // Executive Project Manager
            emp_daniel:    [-10.4, -1.6],  // Intel & Growth Pod (Left)
            emp_victoria:  [ -6.8, -1.6],
            emp_adrian:    [-10.4,  2.4],
            emp_emma:      [ -6.8,  2.4],
            emp_sophia:    [  6.4,  0.2],  // Creative Studio Pod (Right-Mid)
            emp_olivia:    [ 10.2,  0.2],
            emp_james:     [-10.4,  7.2],  // Ops & Compliance Pod (Front-Left)
            emp_charlotte: [ -6.8,  7.2],
            emp_cengizhan: [ -3.2,  7.2],
            emp_isabella:  [  2.4,  5.6],  // Digital Marketing Pod (Front-Right)
            emp_layla:     [  5.8,  5.6],
            emp_noah:      [  9.2,  5.6],
            emp_ethan:     [ 12.6,  5.6]
          }};

          const hairs = [0x1e293b, 0x6b3e1e, 0x9a5b25, 0x3b2314, 0x2c3442, 0x7c4a1d];
          const hairOverride = {{emp_cengizhan:0x0f0f12, emp_olivia:0x3b2314, emp_alex:0x2b1910}};
          const suitPalette = [0x334155, 0x3f4e4f, 0x475569, 0x3b4252, 0x2e3440, 0x4b5563];
          const fem = new Set(['emp_alex','emp_victoria','emp_emma','emp_olivia','emp_isabella','emp_layla','emp_charlotte']);
          const sCols = {{available:'#fbbf24',completed:'#34d399',working:'#f59e0b','awaiting approval':'#fb923c'}};
          const items = [];
          const pantM = new THREE.MeshStandardMaterial({{color:0x1e293b,roughness:0.75}});
          const shoeM = new THREE.MeshStandardMaterial({{color:0x0f172a,roughness:0.45}});
          const shirtM = new THREE.MeshStandardMaterial({{color:0xf8fafc,roughness:0.55}});

          emps.forEach((e,i)=>{{
            const [gx,gz] = posMap[e.id] || [-8+(i%5)*4, 2+Math.floor(i/5)*3];
            const isHead = e.id==='emp_alex';
            addWorkstation(gx, gz, isHead);

            // Subtle Glowing Gold Active Ring under Chair (Signature Look from Images 2 & 3)
            const ringCol = isHead ? 0xfbbf24 : 0xd4af37;
            const halo = new THREE.Mesh(
              new THREE.TorusGeometry(isHead ? 1.15 : 0.72, 0.032, 10, 40),
              new THREE.MeshBasicMaterial({{color:ringCol, transparent:true, opacity:isHead?0.85:0.62}})
            );
            halo.rotation.x = Math.PI/2;
            halo.position.set(gx, 0.035, gz+0.74);
            scene.add(halo);

            // Articulated Corporate Human Figure (supports BOTH Seated Typing & Walking)
            const g = new THREE.Group(); g.position.set(gx, 0, gz+0.74);
            const isFem = fem.has(e.id);
            const blazerCol = isHead ? 0x1e3a8a : suitPalette[i%suitPalette.length];
            const suitM = new THREE.MeshStandardMaterial({{color:blazerCol, roughness:0.62}});
            const skinM = new THREE.MeshStandardMaterial({{color:0xf6d3b5, roughness:0.68}});
            const hairColor = hairOverride[e.id] !== undefined ? hairOverride[e.id] : hairs[i%hairs.length];
            const hairM = new THREE.MeshStandardMaterial({{color:hairColor, roughness:0.78}});

            // Articulated Leg with Hip + Knee Joint (for natural seated bending!)
            const makeLeg = (sx)=>{{
              const hip = new THREE.Group(); hip.position.set(sx, 0.80, 0);
              const thigh = new THREE.Mesh(new THREE.CylinderGeometry(0.075,0.062,0.40,12), pantM);
              thigh.position.y = -0.20; hip.add(thigh);
              const knee = new THREE.Group(); knee.position.set(0, -0.40, 0);
              const shin = new THREE.Mesh(new THREE.CylinderGeometry(0.058,0.046,0.38,12), isFem ? skinM : pantM);
              shin.position.y = -0.19; knee.add(shin);
              const shoe = new THREE.Mesh(new THREE.BoxGeometry(0.095,0.06,0.19), shoeM);
              shoe.position.set(0,-0.38,0.04); knee.add(shoe);
              hip.add(knee);
              return {{hip, knee}};
            }};
            const legL = makeLeg(-0.105); const legR = makeLeg(0.105);
            g.add(legL.hip); g.add(legR.hip);
            if(isFem){{
              const skirt = new THREE.Mesh(new THREE.CylinderGeometry(0.16,0.20,0.34,14), pantM);
              skirt.position.y = 0.74; g.add(skirt);
            }}

            const torso = new THREE.Mesh(new THREE.BoxGeometry(isFem?0.34:0.40, 0.56, 0.21), suitM);
            torso.position.y = 1.12; torso.castShadow=true; g.add(torso);
            const shirt = new THREE.Mesh(new THREE.BoxGeometry(0.13, 0.34, 0.224), shirtM);
            shirt.position.set(0, 1.20, 0.005); g.add(shirt);

            const makeArm = (sx)=>{{
              const sh = new THREE.Group(); sh.position.set(sx, 1.35, 0);
              const sl = new THREE.Mesh(new THREE.CylinderGeometry(0.058,0.048,0.46,10), suitM);
              sl.position.y = -0.23; sh.add(sl);
              const hd = new THREE.Mesh(new THREE.SphereGeometry(0.045,10,10), skinM);
              hd.position.y = -0.48; sh.add(hd);
              return sh;
            }};
            const armL = makeArm(isFem?-0.22:-0.25);
            const armR = makeArm(isFem?0.22:0.25);
            g.add(armL); g.add(armR);

            const neck = new THREE.Mesh(new THREE.CylinderGeometry(0.058,0.066,0.11,12), skinM);
            neck.position.y = 1.44; g.add(neck);
            const head = new THREE.Mesh(new THREE.SphereGeometry(0.17,18,18), skinM);
            head.scale.set(0.95, 1.08, 0.96); head.position.y = 1.63; head.castShadow=true; g.add(head);
            const hcap = new THREE.Mesh(new THREE.SphereGeometry(0.18,16,12,0,Math.PI*2,0,Math.PI*0.56), hairM);
            hcap.scale.set(0.98, 1.06, 1.0); hcap.position.set(0,1.66,-0.015); hcap.rotation.x=-0.20; g.add(hcap);
            if(isFem){{
              const bh = new THREE.Mesh(new THREE.SphereGeometry(0.15,12,12), hairM);
              bh.scale.set(1.12,1.42,0.78); bh.position.set(0,1.53,-0.12); g.add(bh);
            }}
            scene.add(g);

            // Sleek Gold-Rimmed Glassmorphic Pill Nameplate + Circular Avatar Badge
            const tag = document.createElement('div');
            tag.className = isHead ? 'etag head' : 'etag';
            const dc = sCols[(e.status||'available').toLowerCase()] || '#fbbf24';
            const nm = isHead ? e.name + ' (Head Mgr)' : e.name;
            const initials = (e.name||'AI').slice(0,2).toUpperCase();
            tag.innerHTML =
              '<span style="width:7px;height:7px;border-radius:50%;background:'+dc+';box-shadow:0 0 6px '+dc+';"></span>' +
              '<span>'+nm+'</span>' +
              '<span class="eav" style="background:'+(e.color||'#1d4ed8')+';">'+initials+'</span>';
            lbls.appendChild(tag);

            items.push({{
              el:tag, g:g, halo:halo, legL:legL, legR:legR, armL:armL, armR:armR,
              home:new THREE.Vector3(gx,0,gz+0.74), tgt:new THREE.Vector3(gx,0,gz+0.74),
              ph:i*2.3, head:isHead, v:new THREE.Vector3(gx,2.05,gz+0.74)
            }});
          }});

          // Register Chef Mengli, Reception Secretary & CEO Prof. Dr. Volkan Baltacı in floating labels & animation loop
          items.push({{
            el:chefTag, g:chefG, chef:true, armL:cArmL, armR:cArmR,
            v:new THREE.Vector3(cafeX, 2.25, cafeZ - 0.35)
          }});
          items.push({{
            el:secTag, g:secG, secretary:true, armL:secArmL, armR:secArmR, led:recCallLed,
            v:new THREE.Vector3(recX, 2.05, recZ - 0.68)
          }});
          items.push({{
            el:ceoTag, g:ceoG, ceo:true, armL:ceoArmL, armR:ceoArmR, halo:ceoHalo,
            v:new THREE.Vector3(ceoX, 2.05, ceoZ + 0.84)
          }});
          items.push({{
            el:studioTag, g:camG, studio:true, rec:camRec,
            v:new THREE.Vector3(stX - 0.2, 2.35, stZ)
          }});

          // Collaboration spots: Sireen's Central Hub, Heritage Cafe & Glass Conference Room
          const spots = [
            new THREE.Vector3(-1.4,0,0.6), new THREE.Vector3(1.8,0,0.6),
            new THREE.Vector3(1.6,0,-6.2),
            new THREE.Vector3(8.8,0,-6.2), new THREE.Vector3(11.4,0,-6.2),
            new THREE.Vector3(0.2,0,2.2)
          ];
          const t0 = performance.now();
          const presets = {{
            full:     [[-14, 15.5, 21.5], [ 0.5, 0.6,  0.5]],
            exec:     [[ -4,  7.5,  8.0], [ 0.2, 0.9, -1.2]],
            cafe:     [[-1.8, 6.2, -1.4], [ 1.6, 1.2, -8.6]],
            conf:     [[  3,  9.0,  2.5], [10.2, 0.8, -7.8]],
            intel:    [[-16,  9.5,  8.5], [-8.6, 0.8,  0.4]],
            creative: [[ 15,  9.5,  9.0], [ 8.3, 0.8,  0.2]],
            digital:  [[ 14, 10.5, 16.5], [ 7.5, 0.8,  5.6]],
            ops:      [[-14, 10.5, 16.5], [-6.8, 0.8,  7.2]]
          }};
          let flyTo = null;
          window.fly = (k, btn)=>{{
            document.querySelectorAll('.rpill').forEach(b=>b.classList.remove('active'));
            if(btn) btn.classList.add('active');
            const p = presets[k]||presets.full;
            flyTo = {{pos:new THREE.Vector3(...p[0]), tgt:new THREE.Vector3(...p[1])}};
          }};
          window.zoomCam = (factor)=>{{
            const dir = camera.position.clone().sub(controls.target);
            const nd = Math.max(7, Math.min(42, dir.length()*factor));
            dir.setLength(nd);
            camera.position.copy(controls.target).add(dir);
          }};

          function anim(){{
            requestAnimationFrame(anim);
            const ts = (performance.now()-t0)*0.001;
            items.forEach((it, idx)=>{{
              if(!it.g) return;
              if(it.chef){{
                // Chef Mengli brewing & warmly greeting staff at Heritage Cafe
                it.g.rotation.y = Math.sin(ts*0.65)*0.32;
                it.armL.rotation.x = -0.55 + Math.sin(ts*2.2)*0.12;
                it.armR.rotation.x = -0.65 + Math.cos(ts*2.6)*0.18;
                it.v.set(it.g.position.x, 2.25, it.g.position.z);
                return;
              }}
              if(it.secretary){{
                // Secretary seated at Reception Desk answering incoming phone calls
                it.g.rotation.y = Math.sin(ts*0.8)*0.16;
                it.armL.rotation.x = -0.82 + Math.sin(ts*5.0)*0.06;
                it.armR.rotation.x = -2.05 + Math.sin(ts*2.4)*0.05;
                if(it.led) it.led.visible = Math.floor(ts*2.5)%2===0;
                it.v.set(it.g.position.x, 2.05, it.g.position.z);
                return;
              }}
              if(it.studio){{
                // Studio Camera REC tally blink
                if(it.rec) it.rec.visible = Math.floor(ts*2.0)%2===0;
                it.v.set(stX - 0.2, 2.35, stZ);
                return;
              }}
              if(it.ceo){{
                // CEO Prof. Dr. Volkan Baltacı seated at Big Executive Desk overlooking HQ
                it.g.rotation.y = Math.PI + Math.sin(ts*0.4)*0.18;
                it.armL.rotation.x = -0.76;
                it.armR.rotation.x = -0.72 + Math.cos(ts*2.0)*0.08;
                if(it.halo) it.halo.material.opacity = 0.65 + Math.sin(ts*2.5)*0.22;
                it.v.set(it.g.position.x, 2.05, it.g.position.z);
                return;
              }}
              if(!it.head){{
                // Most staff sit and work at dual-monitor desks; 2-3 rotate smoothly into huddles
                const cyc = (ts + it.ph) % 24;
                const inHuddle = (cyc >= 15 && cyc < 20);
                if(inHuddle){{
                  const sp = spots[(idx + Math.floor(ts/24)) % spots.length];
                  it.tgt.set(sp.x + ((idx%3)-1)*0.7, 0, sp.z + ((idx%2)-0.5)*0.55);
                }} else {{
                  it.tgt.copy(it.home);
                }}
                const dx = it.tgt.x - it.g.position.x;
                const dz = it.tgt.z - it.g.position.z;
                const dist = Math.hypot(dx, dz);
                if(dist > 0.08){{
                  // Standing & walking smoothly
                  const step = Math.min(dist, 0.036);
                  it.g.position.x += (dx/dist)*step;
                  it.g.position.z += (dz/dist)*step;
                  it.g.position.y = Math.abs(Math.sin(ts*8.5+idx))*0.04;
                  it.g.rotation.y = Math.atan2(dx, dz);
                  const sw = Math.sin(ts*8.5+idx)*0.45;
                  it.legL.hip.rotation.x = sw; it.legR.hip.rotation.x = -sw;
                  it.legL.knee.rotation.x = 0.08; it.legR.knee.rotation.x = 0.08;
                  it.armL.rotation.x = -sw*0.7; it.armR.rotation.x = sw*0.7;
                }} else if(inHuddle){{
                  // Standing in strategy huddle gesturing toward Sireen / peers
                  it.g.position.y = 0;
                  it.g.lookAt(0.2, 0, -1.2);
                  it.legL.hip.rotation.x *= 0.85; it.legR.hip.rotation.x *= 0.85;
                  it.legL.knee.rotation.x *= 0.85; it.legR.knee.rotation.x *= 0.85;
                  it.armL.rotation.x = -0.22;
                  it.armR.rotation.x = -0.45 + Math.sin(ts*4+idx)*0.22;
                }} else {{
                  // Seated naturally in ergonomic swivel chair typing at dual monitors!
                  it.g.position.y += (-0.30 - it.g.position.y)*0.15;
                  it.g.rotation.y = Math.PI;
                  it.legL.hip.rotation.x = -1.42; it.legR.hip.rotation.x = -1.42;
                  it.legL.knee.rotation.x = 1.42; it.legR.knee.rotation.x = 1.42;
                  it.armL.rotation.x = -0.82 + Math.sin(ts*6+idx)*0.06;
                  it.armR.rotation.x = -0.82 + Math.cos(ts*6+idx)*0.06;
                }}
              }} else {{
                // Sireen seated/commanding at central Head Manager desk
                it.g.position.y = -0.28;
                it.g.rotation.y = Math.PI + Math.sin(ts*0.45)*0.22;
                it.legL.hip.rotation.x = -1.42; it.legR.hip.rotation.x = -1.42;
                it.legL.knee.rotation.x = 1.42; it.legR.knee.rotation.x = 1.42;
                it.armL.rotation.x = -0.78;
                it.armR.rotation.x = -0.72 + Math.sin(ts*2.5)*0.10;
              }}
              if(it.halo){{
                it.halo.material.opacity = (it.head ? 0.65 : 0.42) + Math.sin(ts*2.4+idx)*0.2;
              }}
              it.v.set(it.g.position.x, 1.98 + it.g.position.y, it.g.position.z);
            }});
            if(flyTo){{
              camera.position.lerp(flyTo.pos, 0.08); controls.target.lerp(flyTo.tgt, 0.08);
              if(camera.position.distanceTo(flyTo.pos) < 0.15) flyTo = null;
            }}
            controls.update();
            renderer.render(scene, camera);
            const cw = canvas.clientWidth||960, ch = 600;
            items.forEach(it=>{{
              const p = it.v.clone().project(camera);
              it.el.style.display = (p.z < 1 && p.x > -1.05 && p.x < 1.05 && p.y > -1.05 && p.y < 1.05) ? 'inline-flex' : 'none';
              it.el.style.left = ((p.x*0.5+0.5)*cw)+'px';
              it.el.style.top = ((-p.y*0.5+0.5)*ch)+'px';
            }});
          }}
          anim();
        }})();
        </script>
        """
        components.html(three_html, height=665)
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
    st.caption("Daily Auto-Check Enabled — YouTube @ZeusBioscience | Instagram @zeus.bioscience | Facebook @zeusbioscience")
    if f"daily_social_checked_{h_cid}" not in st.session_state:
        auto_res = run_async(auto_run_daily_social_check_if_due(repo, h_cid))
        st.session_state[f"daily_social_checked_{h_cid}"] = True
        if auto_res:
            st.session_state["last_social_audit"] = auto_res

    sm_focus = st.text_input("Optional Social Focus (e.g., Mismatch Blocker Reels, distributor leads)", "")
    if st.button("Run Daily Social Media Check Now (Layla, Isabella, Sercan, Noah, Zeynep & Charlotte)") and has_perm(role, "missions:create"):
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

    # Interactive AI Chat right below the Social Media recommendations on Virtual Office
    with st.container(border=True):
        st.subheader("💬 Talk to AI — Clarify & Learn How to Implement Any Recommendation")
        st.caption(
            "Ask Layla (Social Media Growth & Video Expert) any question about the YouTube, Instagram, Facebook, "
            "or LinkedIn recommendations above — including exact step-by-step instructions, where to click, and ready-to-paste copy."
        )
        vo_topic_options = ["General / All Social & Marketing Recommendations"] + [
            f"{c['platform']} ({c['handle']}): {c['how_to_improve'][:140]}" for c in ZEUS_SOCIAL_CHANNELS
        ] + [f"Device — {d['device']}" for d in ZEUS_DEVICE_SOCIAL_PLAYBOOK]

        vc_sel, vc_clr = st.columns([4, 1])
        with vc_sel:
            vo_chat_topic = st.selectbox("Which recommendation do you want to discuss?", vo_topic_options, key="vo_ai_topic")
        with vc_clr:
            st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
            if st.button("Clear Chat", key="vo_ai_clear", use_container_width=True):
                st.session_state["vo_ai_chat_history"] = []
                st.rerun()

        if "vo_ai_chat_history" not in st.session_state:
            st.session_state["vo_ai_chat_history"] = []

        vq1, vq2, vq3 = st.columns(3)
        vo_quick: str | None = None
        if vq1.button("🧭 Show me step-by-step how to do this", key="vo_qp_1", use_container_width=True):
            vo_quick = f"Explain step-by-step (with exact clicks and actions) how to implement: {vo_chat_topic}"
        if vq2.button("✍️ Write the exact bio / text to copy-paste", key="vo_qp_2", use_container_width=True):
            vo_quick = f"Write the exact ready-to-copy bio, links, or post text I should paste for: {vo_chat_topic}"
        if vq3.button("❓ Clarify what this means & why it matters", key="vo_qp_3", use_container_width=True):
            vo_quick = f"Clarify in simple terms what this recommendation means, why it matters, and what I should do first: {vo_chat_topic}"

        for msg in st.session_state["vo_ai_chat_history"]:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
                if msg.get("meta"):
                    st.caption(msg["meta"])

        vo_typed = st.chat_input(
            "Ask AI any question (e.g., 'How do I create Story Highlights on Instagram?' or 'How do I add chapters to our YouTube video?')...",
            key="vo_ai_chat_input",
        )
        vo_prompt = vo_quick or vo_typed
        if vo_prompt:
            st.session_state["vo_ai_chat_history"].append({"role": "user", "content": vo_prompt})
            with st.chat_message("user"):
                st.markdown(vo_prompt)
            with st.chat_message("assistant"):
                with st.spinner("Layla (AI Social Media & Implementation Coach) is answering..."):
                    vo_res = ask_implementation_coach(
                        repo=repo,
                        company_id=h_cid,
                        user_question=vo_prompt,
                        history=st.session_state["vo_ai_chat_history"][:-1],
                        social_channels=ZEUS_SOCIAL_CHANNELS,
                        device_playbook=ZEUS_DEVICE_SOCIAL_PLAYBOOK,
                        social_detection=st.session_state.get("last_social_detection"),
                        selected_topic=vo_chat_topic,
                        persona_name="Layla (Social Media Growth & Video Expert) & Implementation Coach",
                    )
                st.markdown(vo_res["answer"])
                vo_meta = f"Provider: {vo_res['provider']} · Model: {vo_res['model']} · Est. Cost: ${vo_res['cost_usd']:.5f}"
                st.caption(vo_meta)
            st.session_state["vo_ai_chat_history"].append(
                {"role": "assistant", "content": vo_res["answer"], "meta": vo_meta}
            )
            if vo_quick:
                st.rerun()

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
                    skills_str = ", ".join(m.get("skills_json", []))
                    st.markdown(f"**{m['name']} — {m['role']}** (`{m['status']}`): {m['system_instructions']}  \n*Linked Skills:* `{skills_str}`")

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
            with st.spinner(f"Emma, Daniel, Adrian, Charlotte & Zeynep are researching {final_target}..."):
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

        st.markdown("**Discovered IVF Clinics, Distributors & Contact Channels**")
        for acc in disc["discovered_accounts"]:
            with st.container(border=True):
                st.markdown(
                    f"**{acc['account_name']}** · `{acc['category']}` · {acc['city_region']} "
                    f"(Fit: `{acc['fit_score']}`, Intent: `{acc['intent_score']}`, {acc.get('saved_to_crm', 'CRM')})"
                )
                st.markdown(
                    f"- **Decision Maker:** {acc.get('decision_maker', 'IVF Lab Director / Procurement')}  \n"
                    f"- **Phone:** {acc.get('phone', 'Verify via search')}  \n"
                    f"- **Email:** {acc.get('email', 'Verify via official website')}  \n"
                    f"- **Direct Links:** [Official Website / Search]({acc.get('website', 'https://zeusbioscience.com')}) · "
                    f"[Find Email & Phone (Google)]({acc.get('google_contact_url', 'https://www.google.com')}) · "
                    f"[Find Decision-Makers (LinkedIn)]({acc.get('linkedin_search_url', 'https://www.linkedin.com')})"
                )
                if acc.get("first_touch_message"):
                    with st.expander("First-Touch B2B Outreach Script (MDR & TİTCK Safe)", expanded=False):
                        st.code(acc["first_touch_message"], language=None)
                st.caption(f"Source: {acc['source']} — {acc['reference']}")

        c_strat = disc.get("country_strategy")
        if c_strat:
            st.markdown(f"**Go-To-Market & Outreach Strategy — {disc['country']}**")
            with st.container(border=True):
                st.markdown(f"- **Positioning Angle:** {c_strat['positioning_angle']}")
                st.markdown(f"- **Market Entry Mode:** {c_strat['entry_mode']}")
                st.markdown("- **Multi-Channel Outreach Cadence:**")
                for step_txt in c_strat.get("outreach_cadence", []):
                    st.markdown(f"  - {step_txt}")
                st.markdown(f"- **Digital & ElevenLabs Localization:** {c_strat['digital_and_localization']}")
                st.markdown(f"- **Compliance Gate (EU MDR & TİTCK):** {c_strat['compliance_gate']}")
                if c_strat.get("applied_skills"):
                    st.caption("Applied Workspace Skills: " + ", ".join(f"`{s}`" for s in c_strat["applied_skills"]))

        st.markdown(f"**💬 Discuss {disc['country']} Strategy & Outreach with AI**")
        c_chat_key = f"country_chat_{disc['country']}"
        if c_chat_key not in st.session_state:
            st.session_state[c_chat_key] = []
        qc1, qc2, qc3 = st.columns(3)
        quick_q = None
        if qc1.button(f"Cold Email ({disc['country']})", key=f"q_ce_{disc['country']}"):
            quick_q = f"Write a localized cold email and LinkedIn message to IVF distributors and clinic directors in {disc['country']} using our cold-email and positioning-angles skills."
        if qc2.button(f"Regulatory Steps ({disc['country']})", key=f"q_reg_{disc['country']}"):
            quick_q = f"Give me a step-by-step checklist to clear the regulatory pathway ({disc['regulatory_pathway']}) in {disc['country']} and qualify a local distributor."
        if qc3.button(f"30-Day Entry Plan ({disc['country']})", key=f"q_30d_{disc['country']}"):
            quick_q = f"Build a 30-day market entry, HCP webinar, and ElevenLabs localized video plan for {disc['country']}."

        for m_item in st.session_state[c_chat_key]:
            with st.chat_message(m_item["role"]):
                st.markdown(m_item["content"])

        user_cq = st.chat_input(
            f"Ask AI anything about {disc['country']} distributors, contacts, pricing, or strategy...",
            key=f"chat_in_{disc['country']}",
        )
        active_q = quick_q or user_cq
        if active_q:
            st.session_state[c_chat_key].append({"role": "user", "content": active_q})
            cid_c = "comp_zeus" if active_cid == "global" else active_cid
            with st.spinner(f"AI Strategy Team is analyzing your question for {disc['country']}..."):
                ans_obj = ask_implementation_coach(
                    repo=repo,
                    company_id=cid_c,
                    user_question=active_q,
                    history=st.session_state[c_chat_key][:-1],
                    country_discovery=disc,
                    selected_topic=f"{disc['country']} Market Entry, Contacts & Outreach Strategy",
                    persona_name=f"ZEUS Global Market Strategist ({disc['country']})",
                )
            st.session_state[c_chat_key].append({"role": "assistant", "content": ans_obj["answer"]})
            st.rerun()

        st.markdown("**AI Employee Team Work Log (Executed by Employees)**")
        for wl in disc["employee_work_log"]:
            with st.container(border=True):
                st.markdown(f"**{wl['name']}** — *{wl['role']}* (`{wl['task']}` · Conf: `{wl['confidence']}`)")
                st.write(wl["output_summary"])

    st.divider()
    st.subheader("Marketing Analysis & Development — Team Report to CEO")
    st.caption("Dispatch Daniel, Victoria, Emma, Adrian, Zeynep & Charlotte to analyze all 20 markets, develop recovery/growth plans, and report to Sireen.")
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

    # --- AI Implementation Chat (Context-Aware Coach for Recommendations) ---
    st.divider()
    st.subheader("💬 AI Implementation Coach — Ask How to Implement Recommendations")
    st.caption(
        "Ask step-by-step questions about how to execute any Weak Market recovery strategy, "
        "Country Discovery lead plan, or Team Marketing Analysis recommendation."
    )

    weak_for_chat = [p for p in (portfolio or []) if "Tier 3" in p["tier"] or "Tier 4" in p["tier"]]
    topic_options = ["General / All Recommendations"]
    for wm in weak_for_chat:
        topic_options.append(f"Weak Market — {wm['country']} ({wm['tier']}): {wm['strategy']}")
    if disc:
        topic_options.append(f"Country Discovery — {disc['country']} ({disc.get('live_hits_count', 0)} hits)")
    if ma_res:
        for act in ma_res.get("market_upgrade_actions") or []:
            topic_options.append(f"Pillar — {act['pillar']}: {act['what_to_do'][:120]}")
        for ai in ma_res.get("action_items") or []:
            topic_options.append(f"Action ({ai['owner']}): {ai['action'][:120]}")

    chat_ctrl_1, chat_ctrl_2 = st.columns([4, 1])
    with chat_ctrl_1:
        selected_rec_topic = st.selectbox(
            "Focus Recommendation (optional)",
            topic_options,
            key="gm_impl_chat_topic",
        )
    with chat_ctrl_2:
        st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
        if st.button("Clear Chat", key="gm_impl_chat_clear", use_container_width=True):
            st.session_state["gm_impl_chat_history"] = []
            st.rerun()

    if "gm_impl_chat_history" not in st.session_state:
        st.session_state["gm_impl_chat_history"] = []

    qp1, qp2, qp3 = st.columns(3)
    quick_prompt: str | None = None
    if qp1.button("📋 Step-by-step execution plan", key="gm_qp_steps", use_container_width=True):
        quick_prompt = f"Give me a concrete step-by-step implementation plan with timeline and owners for: {selected_rec_topic}"
    if qp2.button("✉️ Draft outreach email & checklist", key="gm_qp_email", use_container_width=True):
        quick_prompt = f"Draft a practical B2B outreach email and distributor/clinic qualification checklist to implement: {selected_rec_topic}"
    if qp3.button("🛡️ MDR / regulatory & risk checklist", key="gm_qp_mdr", use_container_width=True):
        quick_prompt = f"What EU MDR/IVDR compliance documents, pricing/freight guardrails, and approval steps are needed before executing: {selected_rec_topic}"

    for msg in st.session_state["gm_impl_chat_history"]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("meta"):
                st.caption(msg["meta"])

    typed_prompt = st.chat_input(
        "Ask AI how to implement a recommendation (e.g., 'How do we execute Slovakia Tier 3 recovery step-by-step?')...",
        key="gm_impl_chat_input",
    )
    active_prompt = quick_prompt or typed_prompt
    if active_prompt:
        cid_chat = "comp_zeus" if active_cid == "global" else active_cid
        st.session_state["gm_impl_chat_history"].append({"role": "user", "content": active_prompt})
        with st.chat_message("user"):
            st.markdown(active_prompt)
        with st.chat_message("assistant"):
            with st.spinner("AI Implementation Coach is preparing your step-by-step guide..."):
                res = ask_implementation_coach(
                    repo=repo,
                    company_id=cid_chat,
                    user_question=active_prompt,
                    history=st.session_state["gm_impl_chat_history"][:-1],
                    weak_markets=weak_for_chat,
                    marketing_analysis=ma_res,
                    country_discovery=disc,
                    selected_topic=selected_rec_topic,
                )
            st.markdown(res["answer"])
            meta_txt = f"Provider: {res['provider']} · Model: {res['model']} · Est. Cost: ${res['cost_usd']:.5f}"
            st.caption(meta_txt)
        st.session_state["gm_impl_chat_history"].append(
            {"role": "assistant", "content": res["answer"], "meta": meta_txt}
        )
        if quick_prompt:
            st.rerun()

elif nav == "Social Media Expert":
    st.header("Social Media Expert — Layla (Account Detection, Growth & Device Content)")
    st.caption(
        "Led by **Layla (Social Media Growth & Video Expert)** with Isabella, Sercan, Noah, Zeynep & Charlotte. "
        "Auto-detects ZEUS social media accounts from your website, diagnoses growth priorities, and builds EU MDR-compliant videos & posts for every ZEUS device."
    )
    sm_cid = "comp_zeus" if active_cid == "global" else active_cid

    # 1. Auto-Detect Social Media Accounts from Website
    st.subheader("1. Auto-Detect Social Media Accounts")
    det_col1, det_col2 = st.columns([3, 1])
    with det_col1:
        site_to_scan = st.text_input("Website URL to Scan for Social Accounts", "https://zeusbioscience.com/", key="sm_scan_url")
    with det_col2:
        st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
        run_detect = st.button("Detect Social Accounts", key="sm_detect_btn", use_container_width=True)

    if run_detect:
        with st.spinner(f"Layla is scanning {site_to_scan} and verifying YouTube, Instagram, Facebook & LinkedIn..."):
            det_res = run_async(detect_social_accounts_from_website(site_to_scan.strip() or "https://zeusbioscience.com/"))
        st.session_state["last_social_detection"] = det_res

    det_res = st.session_state.get("last_social_detection")
    if det_res:
        st.info(f"**Scan Status:** `{det_res['scan_status']}` — {det_res['scan_note']}")
        if det_res.get("missing_from_website"):
            st.warning(
                "Missing social links on website header/footer: "
                + ", ".join(det_res["missing_from_website"])
                + " — Add these links to zeusbioscience.com so visitors & Google/AI crawlers connect all accounts."
            )
        for acc in det_res.get("accounts", []):
            with st.container(border=True):
                st.markdown(
                    f"**{acc['platform']}** (`{acc['handle']}`) · Live: `{acc['live_status']}` · Website Link: `{acc['linked_on_website']}`"
                )
                st.markdown(f"- **URL:** {acc['url']}")
                st.markdown(f"- **Observed Status:** {acc['observed_stats']}")
                st.markdown(f"- **How to Develop This Account:** {acc['priority_fix']}")

    # 2. Account Development Plan & Full Team Audit
    st.divider()
    st.subheader("2. How to Develop Each Account (YouTube, Instagram, Facebook, LinkedIn)")
    sm_expert_focus = st.text_input(
        "Optional Focus for Layla & Social Team",
        "Grow followers, watch-time & B2B IVF distributor inquiries across YouTube, IG, FB & LinkedIn",
        key="sm_expert_focus",
    )
    if st.button("Run Full Social Media Growth Audit (Layla + Team)", key="sm_expert_audit_btn") and has_perm(role, "missions:create"):
        with st.spinner("Layla, Isabella, Sercan, Noah, Zeynep & Charlotte are auditing all channels..."):
            audit_res = run_async(run_social_media_audit(repo, sm_cid, sm_expert_focus))
        st.session_state["last_social_audit"] = audit_res
        st.success(audit_res["executive_summary"])

    for ch in ZEUS_SOCIAL_CHANNELS:
        with st.expander(f"{ch['platform']} ({ch['handle']}) — {ch['observed_stats']}", expanded=False):
            st.markdown(f"**URL:** {ch['url']}")
            st.markdown(f"- **What to Improve:** {ch['what_to_improve']}")
            st.markdown(f"- **How to Develop:** {ch['how_to_improve']}")
            st.markdown(f"- **What to Share:** {ch['what_to_share']}")

    # 3. Video & Post Recommendations for EACH ZEUS Device
    st.divider()
    st.subheader("3. High-Attention Video Scenarios (T.C. Sağlık Bakanlığı / TİTCK & EU MDR Compliant)")
    sc1, sc2, sc3, sc4 = st.columns(4)
    sc1.metric("Overall Public Score", "57 / 100")
    sc2.metric("YouTube (@ZeusBioscience)", "68 / 100")
    sc3.metric("Instagram (@zeus.bioscience)", "56 / 100")
    sc4.metric("Facebook (@zeusbioscience)", "48 / 100")
    for scen in HIGH_ATTENTION_VIDEO_SCENARIOS:
        with st.container(border=True):
            st.markdown(f"**🎬 {scen['title']}** (`{scen['format']}`)")
            st.caption(f"Mandatory Tag: {scen['compliance_tag']}")
            st.markdown(f"- **0–3s Attention Hook:** {scen['hook_0_3s']}")
            st.markdown(f"- **Scene-by-Scene Flow:** {scen['story_flow']}")
            st.markdown(f"- **Voiceover & ElevenLabs Dubbing:** {scen['audio_and_dubbing']}")
            st.caption(f"Compliance: {scen['titck_mdr_compliance']}")

    st.divider()
    st.subheader("3B. Video & Post Recommendations for Each ZEUS Device")
    st.caption("Tailored EU MDR-compliant video scripts & post concepts for all 5 ZEUS Bioscience product lines.")
    for item in ZEUS_DEVICE_SOCIAL_PLAYBOOK:
        with st.expander(f"🔬 {item['device']}", expanded=True):
            st.caption(f"Target Audience: {item['audience']}")
            vc1, vc2 = st.columns(2)
            with vc1:
                v = item["video_recommendation"]
                with st.container(border=True):
                    st.markdown(f"**🎬 Video Recommendation** (`{v['format']}`)")
                    st.markdown(f"**Title:** {v['title']}")
                    st.markdown(f"- **3-Second Hook:** {v['hook']}")
                    st.markdown(f"- **Shot-by-Shot Flow:** {v['shots']}")
                    st.caption(f"EU MDR Compliance: {v['compliance']}")
            with vc2:
                p = item["post_recommendation"]
                with st.container(border=True):
                    st.markdown(f"**📝 Post / Carousel Recommendation** (`{p['format']}`)")
                    st.markdown(f"**Title:** {p['title']}")
                    st.markdown(f"- **Copy / Slides Outline:** {p['copy_outline']}")
                    st.markdown(f"- **CTA & Link Routing:** {p['cta']}")

    # 4. Live AI Video Script & Post Generator (Layla)
    st.divider()
    st.subheader("4. Ask Layla to Generate a Custom Video Script & Post Pack")
    g1, g2, g3 = st.columns(3)
    device_names = [d["device"] for d in ZEUS_DEVICE_SOCIAL_PLAYBOOK]
    sel_device = g1.selectbox("Select ZEUS Device", device_names, key="layla_dev")
    sel_platform = g2.selectbox(
        "Target Platform(s)",
        [
            "Instagram Reels + YouTube Shorts + LinkedIn",
            "LinkedIn PDF Carousel + Executive Post",
            "YouTube 3-Minute Lab Walkthrough",
            "Instagram Carousel (Saves & DM Sends)",
            "Facebook Native Reel + Distributor Post",
        ],
        key="layla_plat",
    )
    sel_lang = g3.selectbox("Language", ["English", "Turkish", "French"], key="layla_lang")
    sel_goal = st.text_input(
        "Campaign Goal / Market Focus",
        "Generate IVF clinic demo bookings & regional distributor inquiries (Algeria / MENA / EU)",
        key="layla_goal",
    )
    if st.button("🎬 Generate Custom Video Script & Post Pack (Layla)", key="layla_gen_btn"):
        with st.spinner(f"Layla is writing a custom {sel_lang} video script & post pack for {sel_device}..."):
            pack = generate_device_social_pack(
                repo=repo,
                company_id=sm_cid,
                device_name=sel_device,
                platform=sel_platform,
                language=sel_lang,
                goal=sel_goal,
            )
        st.session_state["last_layla_pack"] = {"device": sel_device, "platform": sel_platform, "lang": sel_lang, **pack}

    layla_pack = st.session_state.get("last_layla_pack")
    if layla_pack:
        with st.container(border=True):
            st.markdown(f"**Layla's Generated Pack — {layla_pack['device']} ({layla_pack['platform']} · {layla_pack['lang']})**")
            st.markdown(layla_pack["content"])
            st.caption(
                f"Provider: {layla_pack['provider']} · Model: {layla_pack['model']} · Est. Cost: ${layla_pack['cost_usd']:.5f}"
            )

            st.divider()
            st.markdown("#### 🎥 Turn Layla's Script into a Real Downloadable MP4 Video")
            dev_lower = str(layla_pack.get("device", "")).lower()
            if "mismatch" in dev_lower:
                mapped_pid = "zeus_mismatch_blocker"
            elif "biopsafe" in dev_lower or "black-box" in dev_lower:
                mapped_pid = "zeus_biopsafe"
            elif "cryo" in dev_lower:
                mapped_pid = "zeus_smart_cryotools"
            elif "electro-fusion" in dev_lower or "fusion" in dev_lower:
                mapped_pid = "zeus_electro_fusion"
            elif "freez" in dev_lower:
                mapped_pid = "zeus_auto_embryo_freezer"
            else:
                mapped_pid = "zeus_piezo_pulse"

            lang_map = {"English": "EN", "Turkish": "TR", "French": "FR"}
            mapped_lang = lang_map.get(str(layla_pack.get("lang", "English")), "EN")

            lv1, lv2 = st.columns([1, 2])
            lv_ar = lv1.selectbox("Video Aspect Ratio", ["9:16", "16:9", "1:1"], key="layla_vid_ar")
            lv_hook = lv2.text_input(
                "Opening 3-Second Hook Overlay",
                value=f"{layla_pack['device']}: Precision IVF Laboratory Workflow & Traceability.",
                key="layla_vid_hook",
            )
            lv_uploads = st.file_uploader(
                "Upload Product / Lab Photos for This Video (optional — PNG, JPG, WebP)",
                type=["png", "jpg", "jpeg", "webp"],
                accept_multiple_files=True,
                key="layla_vid_uploads",
            )
            if lv_uploads:
                lu_cols = st.columns(min(4, len(lv_uploads)))
                for li, lf in enumerate(lv_uploads[:4]):
                    lu_cols[li].image(lf, caption=f"Scene Photo {li + 1}", use_container_width=True)

            if st.button("🎬 Generate Downloadable MP4 Video from Layla's Script", key="layla_render_mp4_btn") and has_perm(role, "missions:create"):
                l_up_paths: list[str] = []
                if lv_uploads:
                    up_dir = Path("data/studio_exports/_uploads")
                    up_dir.mkdir(parents=True, exist_ok=True)
                    for li, lf in enumerate(lv_uploads):
                        ext = Path(lf.name).suffix.lower() or ".png"
                        tp = up_dir / f"layla_upload_{li + 1}_{mapped_pid}{ext}"
                        tp.write_bytes(lf.getvalue())
                        l_up_paths.append(str(tp))
                with st.spinner(f"Rendering {lv_ar} H.264 MP4 video, SRT subtitles & Remotion template..."):
                    st.session_state["last_layla_video"] = run_async(
                        produce_zeus_video_package(
                            repo=repo,
                            company_id=sm_cid,
                            product_id=mapped_pid,
                            aspect_ratio=lv_ar,
                            objective="Sales Conversion",
                            target_country="Algeria / MENA / EU",
                            language=mapped_lang,
                            custom_hook=lv_hook,
                            render_mp4=True,
                            uploaded_image_paths=l_up_paths or None,
                        )
                    )

            l_vid = st.session_state.get("last_layla_video")
            if l_vid and l_vid.get("mp4_path") and Path(l_vid["mp4_path"]).exists():
                qc_lv = l_vid["qc_report"]
                st.success(
                    f"MP4 Video Ready ({l_vid['brief']['aspect_ratio']}) • "
                    f"9-Point QC: **`{qc_lv['overall_status']}` ({qc_lv['qc_score']}/100)** • "
                    f"CEO Approval ID: `{l_vid['approval_request']['id']}`"
                )
                lvc1, lvc2 = st.columns([1.2, 1.8])
                with lvc1:
                    st.video(l_vid["mp4_path"])
                with lvc2:
                    st.download_button(
                        f"⬇️ Download MP4 Video ({l_vid['brief']['aspect_ratio']})",
                        data=Path(l_vid["mp4_path"]).read_bytes(),
                        file_name=Path(l_vid["mp4_path"]).name,
                        mime="video/mp4",
                        key="dl_layla_mp4",
                    )
                    if Path(l_vid["srt_path"]).exists():
                        st.download_button(
                            "⬇️ Download Subtitles (.srt)",
                            data=Path(l_vid["srt_path"]).read_bytes(),
                            file_name=Path(l_vid["srt_path"]).name,
                            mime="text/plain",
                            key="dl_layla_srt",
                        )
                    if Path(l_vid["remotion_tsx_path"]).exists():
                        st.download_button(
                            "⬇️ Download Editable Remotion (.tsx)",
                            data=Path(l_vid["remotion_tsx_path"]).read_bytes(),
                            file_name="ZeusProductVideo.tsx",
                            mime="text/plain",
                            key="dl_layla_tsx",
                        )

    # 5. Interactive Chat with Layla (Ask Clarifications & Step-by-Step How-To)
    st.divider()
    st.subheader("5. 💬 Talk to Layla — Ask Questions & How to Implement Any Recommendation")
    st.caption(
        "Need clarification on any channel audit bullet, video idea, or post recommendation? "
        "Ask Layla directly for click-by-click instructions, exact copy to paste, or filming tips."
    )
    sm_topic_options = (
        ["General / All Social Media & Device Recommendations"]
        + [f"{c['platform']} ({c['handle']}): {c['how_to_improve'][:140]}" for c in ZEUS_SOCIAL_CHANNELS]
        + [f"Device — {d['device']}" for d in ZEUS_DEVICE_SOCIAL_PLAYBOOK]
    )
    sc1, sc2 = st.columns([4, 1])
    with sc1:
        sm_chat_topic = st.selectbox("Focus Topic (optional)", sm_topic_options, key="sm_ai_topic")
    with sc2:
        st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
        if st.button("Clear Chat", key="sm_ai_clear", use_container_width=True):
            st.session_state["sm_ai_chat_history"] = []
            st.rerun()

    if "sm_ai_chat_history" not in st.session_state:
        st.session_state["sm_ai_chat_history"] = []

    sq1, sq2, sq3 = st.columns(3)
    sm_quick: str | None = None
    if sq1.button("🧭 How do I do this step-by-step?", key="sm_qp_1", use_container_width=True):
        sm_quick = f"Walk me through step-by-step (where to click and what to enter) to implement: {sm_chat_topic}"
    if sq2.button("✍️ Write exact copy / bio / hashtags", key="sm_qp_2", use_container_width=True):
        sm_quick = f"Give me the exact ready-to-paste bio, caption, first-comment link, and hashtags for: {sm_chat_topic}"
    if sq3.button("🎥 How do I film & edit this video?", key="sm_qp_3", use_container_width=True):
        sm_quick = f"Explain simply how my team can film, edit, and post the recommended video for: {sm_chat_topic}"

    for msg in st.session_state["sm_ai_chat_history"]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("meta"):
                st.caption(msg["meta"])

    sm_typed = st.chat_input(
        "Ask Layla anything (e.g., 'What is a Trial Reel on Instagram and how do I post one?' or 'How do I claim facebook.com/ZeusBioscience?')...",
        key="sm_ai_chat_input",
    )
    sm_prompt = sm_quick or sm_typed
    if sm_prompt:
        st.session_state["sm_ai_chat_history"].append({"role": "user", "content": sm_prompt})
        with st.chat_message("user"):
            st.markdown(sm_prompt)
        with st.chat_message("assistant"):
            with st.spinner("Layla is preparing your step-by-step answer..."):
                sm_chat_res = ask_implementation_coach(
                    repo=repo,
                    company_id=sm_cid,
                    user_question=sm_prompt,
                    history=st.session_state["sm_ai_chat_history"][:-1],
                    social_channels=ZEUS_SOCIAL_CHANNELS,
                    device_playbook=ZEUS_DEVICE_SOCIAL_PLAYBOOK,
                    social_detection=st.session_state.get("last_social_detection"),
                    selected_topic=sm_chat_topic,
                    persona_name="Layla (Social Media Growth & Video Expert)",
                )
            st.markdown(sm_chat_res["answer"])
            sm_meta = f"Provider: {sm_chat_res['provider']} · Model: {sm_chat_res['model']} · Est. Cost: ${sm_chat_res['cost_usd']:.5f}"
            st.caption(sm_meta)
        st.session_state["sm_ai_chat_history"].append(
            {"role": "assistant", "content": sm_chat_res["answer"], "meta": sm_meta}
        )
        if sm_quick:
            st.rerun()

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
            if a.get("payload_json"):
                with st.expander("Inspect Asset Payload & Attribution Details"):
                    st.json(a["payload_json"])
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

elif nav == "Social & Creative Studio":
    st.header("ZEUS Bioscience — AI Social Media Intelligence & Creative Studio")
    st.caption(
        "Dual-Objective Enterprise Engine: 1) Qualified Audience Growth (Embryologists, IVF Lab Directors, Clinics, Distributors) "
        "• 2) B2B Sales Conversion (Demo Requests, Brochures, Distributor Inquiries & CRM Pipeline) — Strategy Before Production."
    )
    studio_cid = "comp_zeus" if active_cid == "global" else active_cid
    products_kb = load_six_products_kb()
    prod_label_map = {p["product_id"]: f"{p['name']} ({p['model_code']}) — KB v{p['version']}" for p in products_kb}

    st_tabs = st.tabs(
        [
            "1. Social Intelligence",
            "2. Strategy & Calendar",
            "3. Carousel Studio",
            "4. Brochure Studio",
            "5. 8-Step Video & Remotion",
            "6. 6-Product KB & 9-Point QC",
            "7. Sales Conversion & CRM",
        ]
    )

    # --- TAB 1: Social Media Intelligence ---
    with st_tabs[0]:
        st.subheader("Authorized Social Media Intelligence (Metricool + Verified Public Channels)")
        intel_rep = run_async(fetch_social_intelligence_report())
        mc_info = intel_rep["metricool"]
        if mc_info["connected"]:
            st.success(f"Metricool Live Feed Connected: {mc_info['note']}")
            st.json(mc_info["data"])
        else:
            st.info(f"Metricool Status (`{mc_info['status']}`): {mc_info['note']}")

        st.markdown("#### Verified Public Channel Baselines (Zero Fabricated Metrics)")
        raw_channels = intel_rep.get("verified_public_channels", [])
        if isinstance(raw_channels, dict):
            raw_channels = list(raw_channels.values())
        ch_rows = [
            {
                "Platform": ch.get("platform", ""),
                "Handle": ch.get("handle", ""),
                "URL": ch.get("url", ""),
                "Observed Public Snapshot": ch.get(
                    "observed_stats", ch.get("observed_public_metrics", "Verified public URL")
                ),
            }
            for ch in raw_channels
            if isinstance(ch, dict)
        ]
        st.dataframe(ch_rows, use_container_width=True)

        c_tr, c_lim = st.columns(2)
        with c_tr:
            st.markdown("#### Evidence-Backed IVF & MedTech Benchmarks")
            for tr in intel_rep["industry_trends_and_benchmarks"]:
                with st.container(border=True):
                    st.markdown(f"**{tr['topic']}** (`{tr['relevance']}`)")
                    st.caption(tr["evidence"])
        with c_lim:
            st.markdown("#### Explicit Missing Data & API Limitations")
            for gap in intel_rep["missing_data_and_api_limitations"]:
                st.warning(gap)

    # --- TAB 2: AI Marketing Strategy Engine & Content Calendar ---
    with st_tabs[1]:
        st.subheader("AI Marketing Strategy Engine (Research & Strategy Before Content Production)")
        st.caption("Adjust multi-criteria opportunity scoring weights; Predicted KPIs are strictly separated from Actual historical results.")
        sc_col1, sc_col2 = st.columns([1.2, 2.8])
        with sc_col1:
            strat_country = st.text_input("Target Country / Region", value="Algeria", key="st_country")
            w_aud = st.slider("Audience Fit Weight", 0.0, 1.0, float(DEFAULT_SCORING_WEIGHTS["audience_fit"]), 0.05)
            w_com = st.slider("Commercial Intent Weight", 0.0, 1.0, float(DEFAULT_SCORING_WEIGHTS["commercial_intent"]), 0.05)
            w_sci = st.slider("Scientific Evidence Weight", 0.0, 1.0, float(DEFAULT_SCORING_WEIGHTS["scientific_evidence"]), 0.05)
            w_reg = st.slider("Regulatory Safety Weight", 0.0, 1.0, float(DEFAULT_SCORING_WEIGHTS["regulatory_safety"]), 0.05)
            w_fea = st.slider("Production Feasibility Weight", 0.0, 1.0, float(DEFAULT_SCORING_WEIGHTS["production_feasibility"]), 0.05)

        strat_pack = generate_dual_objective_strategy(
            target_country=strat_country,
            custom_weights={
                "audience_fit": w_aud,
                "commercial_intent": w_com,
                "scientific_evidence": w_sci,
                "regulatory_safety": w_reg,
                "production_feasibility": w_fea,
            },
        )
        with sc_col2:
            st.info(strat_pack["note_predicted_vs_actual"])
            for idx_r, rec in enumerate(strat_pack["recommendations"]):
                with st.container(border=True):
                    st.markdown(
                        f"**[{rec['horizon']} • {rec['campaign_objective']}] {rec['product']}** — "
                        f"Opportunity Score: **`{rec['opportunity_score']}/100`**"
                    )
                    st.markdown(
                        f"- **Target Audience & Country:** {rec['target_audience']} ({rec['target_country']})\n"
                        f"- **Platform & Format:** {rec['recommended_platform']} — `{rec['recommended_format']}`\n"
                        f"- **Scientific / Commercial Rationale:** {rec['rationale']}\n"
                        f"- **3-Second Hook:** *\"{rec['hook']}\"*\n"
                        f"- **Key Message:** {rec['key_message']}\n"
                        f"- **Call to Action:** {rec['call_to_action']}\n"
                        f"- **Expected KPI:** `{rec['expected_kpi_predicted']}`\n"
                        f"- **Evidence & Confidence:** {rec['evidence_and_confidence']}"
                    )
                    if st.button(f"Queue on Content Calendar (Pending Approval)", key=f"cal_q_{idx_r}") and has_perm(role, "missions:create"):
                        repo.create_calendar_item(
                            company_id=studio_cid,
                            platform=rec["recommended_platform"],
                            title=f"[{rec['horizon']}] {rec['product']} ({rec['target_country']})",
                            body=f"Hook: {rec['hook']}\nMessage: {rec['key_message']}\nCTA: {rec['call_to_action']}",
                            scheduled_date="2026-12-15",
                            created_by_agent="emp_isabella",
                            compliance_status="pending_scientific_review",
                        )
                        st.success("Added to Content Calendar with status `pending_approval` (never auto-published).")

        st.markdown("#### Workspace Content Calendar (`pending_approval` Gate Active)")
        cal_items = repo.list_calendar_items(studio_cid)
        if cal_items:
            st.dataframe(cal_items, use_container_width=True)
        else:
            st.caption("No scheduled calendar items yet. Queue any strategy card above to populate the calendar.")

    @st.dialog("Tam Boyut Önizleme / Full-Size Preview", width="large")
    def _open_zoom_dialog(img_path: str, title: str) -> None:
        p = Path(img_path)
        if p.exists():
            st.image(str(p), caption=title, use_container_width=True)
            st.download_button(
                f"Download {p.name}",
                data=p.read_bytes(),
                file_name=p.name,
                mime="image/png",
                key=f"dlg_dl_{p.name}",
            )

    # --- TAB 3: Creative & Carousel Studio ---
    with st_tabs[2]:
        st.subheader("LinkedIn & Instagram Carousel Studio (Multi-Slide PNGs + Print PDF)")
        cc1, cc2, cc3 = st.columns(3)
        c_prod = cc1.selectbox("ZEUS Product", list(prod_label_map.keys()), format_func=lambda k: prod_label_map[k], key="car_prod")
        c_plat = cc2.selectbox("Platform", ["LinkedIn", "Instagram"], key="car_plat")
        c_obj = cc3.selectbox("Primary Objective", ["Audience Growth", "Sales Conversion"], key="car_obj")
        cc4, cc5, cc6 = st.columns(3)
        c_ctry = cc4.text_input("Target Country", "Algeria", key="car_ctry")
        c_lang = cc5.selectbox("Language & Regulatory Disclaimer", ["EN", "TR", "FR", "AR"], key="car_lang")
        c_rev = cc6.text_input("Version / Revision Note", "Initial clinical B2B carousel draft", key="car_rev")

        c_uploads = st.file_uploader(
            "Carousel Slaytları İçin Gerçek Ürün / Laboratuvar Fotoğrafları Yükle (PNG, JPG, WebP — 1–4 görsel)",
            type=["png", "jpg", "jpeg", "webp"],
            accept_multiple_files=True,
            key="car_photo_uploader",
        )
        if c_uploads:
            cu_cols = st.columns(min(4, len(c_uploads)))
            for ci_idx, cf in enumerate(c_uploads[:4]):
                cu_cols[ci_idx].image(cf, caption=f"Carousel Foto {ci_idx + 1}", use_container_width=True)

        if st.button("Generate 4-Slide Brand-Kit Carousel + Run 9-Point QC", key="btn_gen_car") and has_perm(role, "missions:create"):
            car_up_paths: list[str] = []
            if c_uploads:
                up_dir = Path("data/studio_exports/_uploads")
                up_dir.mkdir(parents=True, exist_ok=True)
                for ci_idx, cf in enumerate(c_uploads):
                    ext = Path(cf.name).suffix.lower() or ".png"
                    tp = up_dir / f"car_upload_{ci_idx + 1}_{c_prod}{ext}"
                    tp.write_bytes(cf.getvalue())
                    car_up_paths.append(str(tp))
            st.session_state["last_carousel_pack"] = generate_carousel_pack(
                repo=repo,
                company_id=studio_cid,
                product_id=c_prod,
                platform=c_plat,
                objective=c_obj,
                target_country=c_ctry,
                language=c_lang,
                asset_group_id=st.session_state.get("last_carousel_group_id"),
                revision_note=c_rev,
                uploaded_image_paths=car_up_paths or None,
            )
            st.session_state["last_carousel_group_id"] = st.session_state["last_carousel_pack"]["asset_group_id"]

        car_res = st.session_state.get("last_carousel_pack")
        if car_res:
            qc_c = car_res["qc_report"]
            st.success(
                f"Generated **{car_res['product']}** Carousel (`v{car_res['version']['version_number']}`) • "
                f"QC Status: **`{qc_c['overall_status']}` ({qc_c['qc_score']}/100)** • "
                f"Queued in CEO Approval Center (`{car_res['approval_request']['id']}`)"
            )
            st.caption("Herhangi bir slaytı tam boyutta incelemek için altındaki **🔍 Büyüt** butonuna (veya görselin sağ üstündeki tam ekran ikonuna) tıklayın.")
            slide_cols = st.columns(4)
            for s_idx, p_path in enumerate(car_res["png_paths"]):
                if Path(p_path).exists():
                    with slide_cols[s_idx % 4]:
                        st.image(p_path, caption=f"Slide {s_idx + 1}", use_container_width=True)
                        if st.button(f"🔍 Büyüt — Slide {s_idx + 1}", key=f"zoom_sl_{s_idx}", use_container_width=True):
                            _open_zoom_dialog(p_path, f"Slide {s_idx + 1} — {car_res['product']}")
            dl1, dl2 = st.columns(2)
            if Path(car_res["pdf_path"]).exists():
                dl1.download_button(
                    "Download Multi-Page Carousel PDF",
                    data=Path(car_res["pdf_path"]).read_bytes(),
                    file_name=Path(car_res["pdf_path"]).name,
                    mime="application/pdf",
                    key="dl_car_pdf",
                )
            if car_res["png_paths"] and Path(car_res["png_paths"][0]).exists():
                dl2.download_button(
                    "Download Cover Slide PNG (1080x1080)",
                    data=Path(car_res["png_paths"][0]).read_bytes(),
                    file_name=Path(car_res["png_paths"][0]).name,
                    mime="image/png",
                    key="dl_car_png1",
                )

    # --- TAB 4: Brochure & Exhibition Poster Studio ---
    with st_tabs[3]:
        st.subheader("Print-Ready A4 Product Brochure & Exhibition Poster Studio")
        bc1, bc2, bc3, bc4 = st.columns(4)
        b_prod = bc1.selectbox("ZEUS Product", list(prod_label_map.keys()), format_func=lambda k: prod_label_map[k], key="bro_prod")
        b_fmt = bc2.selectbox("Document Format", ["Product Brochure (A4)", "Exhibition Poster (ESHRE / MEFS)", "Scientific Infographic Sheet"], key="bro_fmt")
        b_ctry = bc3.text_input("Target Market", "Algeria", key="bro_ctry")
        b_lang = bc4.selectbox("Language", ["EN", "TR", "FR", "AR"], key="bro_lang")

        b_tagline = st.text_input(
            "Broşür Alt Başlığı / Hero Sloganı (Opsiyonel)",
            "Science-Driven Assisted Reproductive Technology & Laboratory Precision",
            key="bro_tagline",
        )
        b_uploads = st.file_uploader(
            "Broşür İçin Gerçek ZEUS Cihaz / Laboratuvar Fotoğrafları Yükle (PNG, JPG, WebP — 1–2 fotoğraf önerilir)",
            type=["png", "jpg", "jpeg", "webp"],
            accept_multiple_files=True,
            key="bro_photo_uploader",
        )
        if b_uploads:
            bu_cols = st.columns(min(3, len(b_uploads)))
            for bi_idx, bf in enumerate(b_uploads[:3]):
                bu_cols[bi_idx].image(bf, caption=f"Broşür Görseli {bi_idx + 1}", use_container_width=True)
        else:
            st.info("Profesyonel ürün broşürü oluşturmak için yukarıdan gerçek ZEUS cihaz fotoğrafı yükleyin (1. fotoğraf ana vitrine, 2. fotoğraf sağ teknik sütuna yerleştirilir).")

        if st.button("Render Agency-Grade 300-DPI PDF + PNG + Print HTML Brochure", key="btn_gen_bro") and has_perm(role, "missions:create"):
            bro_up_paths: list[str] = []
            if b_uploads:
                up_dir = Path("data/studio_exports/_uploads")
                up_dir.mkdir(parents=True, exist_ok=True)
                for bi_idx, bf in enumerate(b_uploads):
                    ext = Path(bf.name).suffix.lower() or ".png"
                    tp = up_dir / f"bro_upload_{bi_idx + 1}_{b_prod}{ext}"
                    tp.write_bytes(bf.getvalue())
                    bro_up_paths.append(str(tp))
            st.session_state["last_brochure_pack"] = generate_product_brochure(
                repo=repo,
                company_id=studio_cid,
                product_id=b_prod,
                doc_format=b_fmt,
                target_country=b_ctry,
                language=b_lang,
                uploaded_image_paths=bro_up_paths or None,
                custom_tagline=b_tagline,
            )

        bro_res = st.session_state.get("last_brochure_pack")
        if bro_res:
            qc_b = bro_res["qc_report"]
            st.success(
                f"Brochure Ready • QC: **`{qc_b['overall_status']}` ({qc_b['qc_score']}/100)** • "
                f"Queued in CEO Approval Center (`{bro_res['approval_request']['id']}`)"
            )
            b_prev_col, b_dl_col = st.columns([1.4, 1.6])
            if Path(bro_res["png_path"]).exists():
                with b_prev_col:
                    st.image(bro_res["png_path"], caption=bro_res["product"], use_container_width=True)
                    if st.button("🔍 Broşürü Tam Boyut Büyüt", key="zoom_bro_btn", use_container_width=True):
                        _open_zoom_dialog(bro_res["png_path"], bro_res["product"])
            with b_dl_col:
                st.markdown(f"**Tracked QR/Portal Attribution URL:** `{bro_res['utm_url']}`")
                if Path(bro_res["pdf_path"]).exists():
                    st.download_button(
                        "Download Print-Ready 300-DPI PDF",
                        data=Path(bro_res["pdf_path"]).read_bytes(),
                        file_name=Path(bro_res["pdf_path"]).name,
                        mime="application/pdf",
                        key="dl_bro_pdf",
                    )
                if Path(bro_res["html_path"]).exists():
                    st.download_button(
                        "Download Editable HTML Layout",
                        data=Path(bro_res["html_path"]).read_bytes(),
                        file_name=Path(bro_res["html_path"]).name,
                        mime="text/html",
                        key="dl_bro_html",
                    )

    # --- TAB 5: 8-Step Video & Remotion Studio ---
    with st_tabs[4]:
        st.subheader("8-Step AI Video Production & Editable Remotion Studio (`9:16`, `1:1`, `16:9` MP4)")
        vc1, vc2, vc3, vc4 = st.columns(4)
        v_prod = vc1.selectbox("ZEUS Product", list(prod_label_map.keys()), format_func=lambda k: prod_label_map[k], key="vid_prod")
        v_ar = vc2.selectbox("Aspect Ratio", ["9:16", "16:9", "1:1"], key="vid_ar")
        v_obj = vc3.selectbox("Objective", ["Audience Growth", "Sales Conversion"], key="vid_obj")
        v_lang = vc4.selectbox("Voiceover & Disclaimer Language", ["EN", "TR", "FR", "AR"], key="vid_lang")
        vc5, vc6 = st.columns([1, 2])
        v_ctry = vc5.text_input("Target Country", "Algeria", key="vid_ctry")
        v_hook = vc6.text_input(
            "Custom 3-Second Hook (optional)",
            "8:30 AM. 6 oocyte pickups on the bench. How do you guarantee zero chain-of-custody errors?",
            key="vid_hook",
        )
        v_uploads = st.file_uploader(
            "Video Sahneleri İçin Gerçek Ürün / Laboratuvar Fotoğrafları Yükle (PNG, JPG, WebP — 1 ile 4+ görsel)",
            type=["png", "jpg", "jpeg", "webp"],
            accept_multiple_files=True,
            key="vid_photo_uploader",
        )
        if v_uploads:
            st.caption(f"{len(v_uploads)} görsel yüklendi — her sahneye gerçek cihaz geometrisi korunarak ve yumuşak zoom animasyonuyla yerleştirilecektir.")
            up_cols = st.columns(min(4, len(v_uploads)))
            for ui_idx, uf in enumerate(v_uploads[:4]):
                up_cols[ui_idx].image(uf, caption=f"Sahne Görseli {ui_idx + 1}", use_container_width=True)

        if st.button("Run 8-Step Pipeline & Compose Downloadable H.264 MP4", key="btn_gen_vid") and has_perm(role, "missions:create"):
            saved_upload_paths: list[str] = []
            if v_uploads:
                up_dir = Path("data/studio_exports/_uploads")
                up_dir.mkdir(parents=True, exist_ok=True)
                for ui_idx, uf in enumerate(v_uploads):
                    ext = Path(uf.name).suffix.lower() or ".png"
                    target_p = up_dir / f"vid_upload_{ui_idx + 1}_{v_prod}{ext}"
                    target_p.write_bytes(uf.getvalue())
                    saved_upload_paths.append(str(target_p))
            with st.spinner("Composing screenplay, 4-scene storyboard, SRT subtitles, Remotion TSX, 9-point QC & H.264 MP4..."):
                st.session_state["last_video_pack"] = run_async(
                    produce_zeus_video_package(
                        repo=repo,
                        company_id=studio_cid,
                        product_id=v_prod,
                        aspect_ratio=v_ar,
                        objective=v_obj,
                        target_country=v_ctry,
                        language=v_lang,
                        custom_hook=v_hook,
                        render_mp4=True,
                        uploaded_image_paths=saved_upload_paths or None,
                    )
                )

        vid_res = st.session_state.get("last_video_pack")
        if vid_res:
            qc_v = vid_res["qc_report"]
            st.success(
                f"8-Step Video Package Complete (`{vid_res['brief']['aspect_ratio']}`) • "
                f"QC: **`{qc_v['overall_status']}` ({qc_v['qc_score']}/100)** • "
                f"CEO Approval ID: `{vid_res['approval_request']['id']}`"
            )
            vp_left, vp_right = st.columns([1.2, 1.8])
            with vp_left:
                if vid_res["mp4_path"] and Path(vid_res["mp4_path"]).exists():
                    st.video(vid_res["mp4_path"])
                    st.download_button(
                        f"Download Composed MP4 ({vid_res['brief']['aspect_ratio']})",
                        data=Path(vid_res["mp4_path"]).read_bytes(),
                        file_name=Path(vid_res["mp4_path"]).name,
                        mime="video/mp4",
                        key="dl_vid_mp4",
                    )
                if Path(vid_res["srt_path"]).exists():
                    st.download_button(
                        "Download Subtitles (.srt)",
                        data=Path(vid_res["srt_path"]).read_bytes(),
                        file_name=Path(vid_res["srt_path"]).name,
                        mime="text/plain",
                        key="dl_vid_srt",
                    )
                if Path(vid_res["remotion_tsx_path"]).exists():
                    st.download_button(
                        "Download Editable Remotion (ZeusProductVideo.tsx)",
                        data=Path(vid_res["remotion_tsx_path"]).read_bytes(),
                        file_name="ZeusProductVideo.tsx",
                        mime="text/plain",
                        key="dl_vid_tsx",
                    )
            with vp_right:
                st.markdown("#### Scene-by-Scene Storyboard, Camera Angles & Visual Prompts")
                st.dataframe(vid_res["scenes"], use_container_width=True)
                st.caption(f"Voiceover Engine Status: {vid_res['voiceover']}")

    # --- TAB 6: 6-Product Scientific KB, Brand Kit, 9-Point QC & Versions ---
    with st_tabs[5]:
        st.subheader("Isolated Version-Controlled 6-Product ZEUS Knowledge Base")
        st.caption("Exact real ZEUS device appearance preserved. Products awaiting official datasheets are locked against invented specs.")
        for p_item in products_kb:
            with st.expander(f"{p_item['name']} ({p_item['model_code']}) — v{p_item['version']} [{p_item['verification_status']}]"):
                st.markdown("**Target Users:** " + ", ".join(p_item["target_users"]))
                st.markdown("**Verified Technical Specifications:**")
                for sp in p_item["verified_specifications"]:
                    st.markdown(f"- {sp}")
                st.markdown("**Quality & Regulatory Records:**")
                for rg in p_item["quality_and_regulatory"]:
                    st.markdown(f"- {rg}")
                if p_item.get("missing_or_pending_docs"):
                    st.warning("Pending Official Uploads (Zero Invented Specs): " + ", ".join(p_item["missing_or_pending_docs"]))

        if has_perm(role, "kb:write"):
            with st.form("kb_ver_update_form"):
                st.markdown("#### Append Verified Specification / Regulatory Reference (Auto-Bumps SemVer)")
                u_pid = st.selectbox("Product", list(prod_label_map.keys()), format_func=lambda k: prod_label_map[k])
                u_spec = st.text_input("Verified Specification Line (from official IFU/Datasheet)")
                u_reg = st.text_input("Regulatory / Clinical Study Citation")
                u_photo = st.text_input("Approved Real Device Photograph Path (optional)")
                if st.form_submit_button("Commit Versioned KB Update"):
                    updated = update_product_kb_entry(u_pid, u_spec, u_reg, u_photo, editor=f"Sireen ({role})")
                    st.success(f"Updated {updated['name']} to v{updated['version']}!")
                    st.rerun()

        qc_col, bk_col = st.columns(2)
        with qc_col:
            st.markdown("#### Automated 9-Point Scientific, Brand, EU MDR & TİTCK QC")
            q_pid = st.selectbox("Product Context", list(prod_label_map.keys()), format_func=lambda k: prod_label_map[k], key="qc_pid")
            q_txt = st.text_area(
                "Draft Copy / Script to Inspect",
                "ZEUS Bioscience Piezo Pulse Stimulator (ZPS 26) — ISO 13485:2016 & MEA >= 80% verified laboratory workflow. "
                "For Healthcare Professionals Only / Sadece Sağlık Meslek Mensuplarına Yöneliktir.",
                height=110,
            )
            q_ai = st.checkbox("Contains AI-Generated Conceptual Background Illustration", value=False)
            if st.button("Run 9-Point Quality Control"):
                qc_out = run_scientific_brand_qc(q_txt, product_id=q_pid, has_ai_illustration=q_ai)
                st.markdown(f"**Overall Status:** `{qc_out['overall_status']}` — **Score:** `{qc_out['qc_score']}/100`")
                st.dataframe(qc_out["checks"], use_container_width=True)
        with bk_col:
            st.markdown("#### Centralized ZEUS Brand Kit & Device Identity Rules")
            st.json(ZEUS_BRAND_KIT)

        st.markdown("#### Studio Content Version History & Side-by-Side Audit Trail")
        vers = list_studio_versions()
        if vers:
            st.dataframe(
                [
                    {
                        "Version": f"v{v['version_number']}",
                        "Asset Group": v["asset_group_id"],
                        "Type": v["asset_type"],
                        "Title": v["title"],
                        "QC": f"{v['qc_status']} ({v['qc_score']}/100)",
                        "Approval ID": v["approval_id"],
                        "Revision Note": v["revision_note"],
                        "Created": v["created_at"],
                    }
                    for v in vers
                ],
                use_container_width=True,
            )

    # --- TAB 7: Sales Conversion & CRM Attribution ---
    with st_tabs[6]:
        st.subheader("Sales Conversion Intelligence & CRM Attribution")
        conv_stats = get_conversion_analytics(repo, studio_cid)
        st.caption(conv_stats["data_integrity_label"])
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Total CRM Leads", conv_stats["total_crm_leads"])
        m2.metric("High-Fit / SQL Leads", conv_stats["qualified_sql_or_high_fit_leads"])
        m3.metric("Recorded UTM Conversions", conv_stats["recorded_utm_conversions"])
        m4.metric("Verified Historical ERP Revenue", f"${conv_stats['verified_historical_erp_revenue_usd']:,.0f}")

        utm_c, log_c = st.columns(2)
        with utm_c:
            st.markdown("#### Campaign UTM Attribution Link Builder")
            u_base = st.text_input("Destination HCP Landing Page", "https://zeusbioscience.com/")
            u_src = st.selectbox("utm_source", ["linkedin", "instagram", "youtube", "facebook", "brochure_qr"])
            u_med = st.selectbox("utm_medium", ["carousel", "video_9x16", "video_16x9", "first_comment_hcp", "print_pdf"])
            u_cmp = st.text_input("utm_campaign", "zps26_distributor_q1")
            u_cnt = st.text_input("utm_content", "lyophilized_1yr_hook")
            st.code(build_utm_link(u_base, u_src, u_med, u_cmp, u_cnt))

        with log_c:
            st.markdown("#### Record Inquiry / Demo / Distributor Conversion → Sync to CRM")
            with st.form("conv_log_form"):
                ev_type = st.selectbox(
                    "Conversion Event Type",
                    ["demo_request", "distributor_application", "product_inquiry", "brochure_download", "website_inquiry"],
                )
                ev_acc = st.text_input("Clinic / Distributor Organization Name", "Algiers ART & Fertility Center")
                ev_cnt = st.text_input("Contact Person", "Dr. Karim Benali")
                ev_role = st.text_input("Role", "IVF Laboratory Director")
                ev_ctry = st.text_input("Country", "Algeria")
                ev_prod = st.selectbox("Attributed ZEUS Product", list(prod_label_map.keys()), format_func=lambda k: prod_label_map[k])
                ev_val = st.number_input("Estimated Opportunity Value (USD)", min_value=0.0, value=18500.0, step=500.0)
                if st.form_submit_button("Log Conversion & Create CRM Lead") and has_perm(role, "missions:create"):
                    logged = record_sales_conversion_event(
                        repo=repo,
                        company_id=studio_cid,
                        event_type=ev_type,
                        account_name=ev_acc,
                        contact_name=ev_cnt,
                        contact_role=ev_role,
                        country=ev_ctry,
                        product_id=ev_prod,
                        utm_source=u_src,
                        utm_campaign=u_cmp,
                        estimated_deal_usd=ev_val,
                    )
                    st.success(f"Synced to CRM Lead `{logged['crm_lead']['id']}` (Stage: `{logged['crm_lead']['stage'].upper()}`)!")
                    st.rerun()

        if conv_stats["recent_events"]:
            st.markdown("#### Attributed Social-to-CRM Conversion Ledger")
            st.dataframe(conv_stats["recent_events"], use_container_width=True)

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

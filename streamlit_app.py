"""MARKETING HQ — Streamlit Cloud Entrypoint wrapping the existing multi-agent backend."""

from __future__ import annotations

import asyncio
import streamlit as st
import streamlit.components.v1 as components

from app.agents.employees import (
    chat_with_employee,
    discuss_approval_request,
    execute_employee_assignment,
    run_virtual_meeting,
    seed_permanent_employees,
)
from app.config import RBAC_ROLES, settings
from app.db.database import init_db
from app.db.repository import Repository
from app.db.zeus_loader import ensure_zeus_workspace, get_zeus_market_portfolio, get_zeus_sales_analytics
from app.integrations.adapters import get_all_integration_statuses
from app.orchestrator.engine import OrchestratorEngine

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


# --- Sidebar ---
with st.sidebar:
    st.title("MARKETING HQ")
    st.caption("Virtual AI Marketing Agency")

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
        st.warning("MedTech Governance Active (MDR/IVDR)")

    nav = st.radio(
        "Navigation",
        [
            "Virtual Office",
            "CEO Office",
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


# --- Views ---
if nav == "Virtual Office":
    st.header("Virtual Office — 15 AI Employees")
    employees = repo.list_employees()

    view_mode = st.segmented_control("Office View", ["2.5D Isometric Map", "Department Directory"], default="2.5D Isometric Map")
    if view_mode == "2.5D Isometric Map":
        ox, oy, sx, sy = 560, 110, 24, 12

        def iso(x: float, y: float, z: float = 0.0) -> tuple[int, int]:
            return round(ox + (x - y) * sx), round(oy + (x + y) * sy - z * 20)

        def poly(pts, fill, stroke="#cbd5e1", sw=1, op=1.0) -> str:
            pstr = " ".join(f"{p[0]},{p[1]}" for p in pts)
            return f'<polygon points="{pstr}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" opacity="{op}"/>'

        def wall_box(x1, y1, x2, y2, h=2.6, top="#f1f5f9", left="#e2e8f0", right="#cbd5e1") -> str:
            p2, p3, p4 = iso(x2, y1, 0), iso(x2, y2, 0), iso(x1, y2, 0)
            t1, t2, t3, t4 = iso(x1, y1, h), iso(x2, y1, h), iso(x2, y2, h), iso(x1, y2, h)
            return poly([p4, p3, t3, t4], left, "#94a3b8", 0.8) + poly([p3, p2, t2, t3], right, "#94a3b8", 0.8) + poly([t1, t2, t3, t4], top, "#94a3b8", 0.8)

        def desk_svg(x, y) -> str:
            top = poly([iso(x - 0.7, y - 0.4, 0.7), iso(x + 0.7, y - 0.4, 0.7), iso(x + 0.7, y + 0.4, 0.7), iso(x - 0.7, y + 0.4, 0.7)], "#e2c49f", "#b08968", 0.9)
            front = poly([iso(x - 0.7, y + 0.4, 0), iso(x + 0.7, y + 0.4, 0), iso(x + 0.7, y + 0.4, 0.7), iso(x - 0.7, y + 0.4, 0.7)], "#c8a27a", "#9c744f", 0.8)
            mon = poly([iso(x - 0.3, y - 0.1, 0.75), iso(x + 0.3, y - 0.1, 0.75), iso(x + 0.3, y - 0.1, 1.25), iso(x - 0.3, y - 0.1, 1.25)], "#1e293b", "#0f172a", 0.8)
            return front + top + mon

        rooms = "".join([
            poly([iso(0, 0, -0.2), iso(21, 0, -0.2), iso(21, 19, -0.2), iso(0, 19, -0.2)], "#cbd5e1", "none", 0, 0.5),
            poly([iso(1, 1), iso(8, 1), iso(8, 6.5), iso(1, 6.5)], "#f3ede2", "#94a3b8", 1.2),
            poly([iso(8.2, 1), iso(14.5, 1), iso(14.5, 6.5), iso(8.2, 6.5)], "#f8fafc", "#94a3b8", 1.2),
            poly([iso(14.7, 1), iso(20, 1), iso(20, 7.5), iso(14.7, 7.5)], "#eef2ff", "#94a3b8", 1.2),
            poly([iso(1, 6.7), iso(9.5, 6.7), iso(9.5, 13), iso(1, 13)], "#f1f5f9", "#94a3b8", 1.2),
            poly([iso(9.7, 6.7), iso(20, 6.7), iso(20, 13), iso(9.7, 13)], "#f5f3ff", "#94a3b8", 1.2),
            poly([iso(1, 13.2), iso(10.5, 13.2), iso(10.5, 18.5), iso(1, 18.5)], "#dbeafe", "#94a3b8", 1.2),
            poly([iso(10.7, 13.2), iso(20, 13.2), iso(20, 18.5), iso(10.7, 18.5)], "#fee2e2", "#94a3b8", 1.2),
            wall_box(1, 0.8, 20, 1, 2.7),
            wall_box(0.8, 1, 1, 18.5, 2.7),
            f'<ellipse cx="{iso(11.3, 3.8, 0.65)[0]}" cy="{iso(11.3, 3.8, 0.65)[1]}" rx="54" ry="26" fill="#ffffff" stroke="#64748b" stroke-width="1.5"/>',
        ])

        grid_pos = {
            "emp_alex": (3.2, 3.6), "emp_morgan": (6.0, 4.4), "emp_daniel": (2.8, 8.6),
            "emp_victoria": (5.4, 8.6), "emp_adrian": (3.4, 11.2), "emp_emma": (6.4, 11.2),
            "emp_sophia": (11.5, 8.8), "emp_olivia": (14.6, 8.8), "emp_mia": (12.0, 11.4),
            "emp_lucas": (15.2, 11.4), "emp_james": (3.2, 15.6), "emp_charlotte": (6.8, 15.6),
            "emp_isabella": (12.2, 15.6), "emp_noah": (15.4, 15.6), "emp_ethan": (18.2, 11.4),
        }
        pins_list = []
        for idx, e in enumerate(employees):
            gx, gy = grid_pos.get(e["id"], (10.0, 8.0))
            px, py = iso(gx, gy, 0.7)
            col = e.get("avatar_color", "#1d4ed8")
            pins_list.append(
                desk_svg(gx, gy)
                + f'<g transform="translate({px},{py - 8})">'
                + '<path d="M 0,4 C -14,-8 -18,-20 -18,-28 A 18,18 0 1,1 18,-28 C 18,-20 14,-8 0,4 Z" fill="#ffffff" stroke="#0f172a" stroke-width="1.8"/>'
                + '<circle cx="0" cy="-28" r="14.5" fill="#e2e8f0"/>'
                + f'<path d="M -10,-18 C -10,-24 10,-24 10,-18 Z" fill="{col}"/>'
                + '<circle cx="0" cy="-30" r="6.5" fill="#fde68a"/>'
                + '<circle cx="13" cy="-41" r="5" fill="#16a34a" stroke="#ffffff" stroke-width="1.5"/>'
                + '<rect x="-32" y="8" width="64" height="14" rx="3" fill="#0f172a"/>'
                + f'<text x="0" y="18" text-anchor="middle" fill="#f8fafc" font-size="8.5" font-weight="600" font-family="sans-serif">{e["name"]}</text>'
                + "</g>"
            )
        pins = "".join(pins_list)
        labels = "".join([
            f'<rect x="{iso(4.2,0.7,2.75)[0]-75}" y="{iso(4.2,0.7,2.75)[1]-11}" width="150" height="20" rx="5" fill="#fff" stroke="#94a3b8"/><text x="{iso(4.2,0.7,2.75)[0]}" y="{iso(4.2,0.7,2.75)[1]+3}" text-anchor="middle" fill="#1e293b" font-size="9.5" font-weight="700" font-family="sans-serif">EXECUTIVE MANAGEMENT</text>',
            f'<rect x="{iso(11.3,0.7,2.75)[0]-65}" y="{iso(11.3,0.7,2.75)[1]-11}" width="130" height="20" rx="5" fill="#fff" stroke="#94a3b8"/><text x="{iso(11.3,0.7,2.75)[0]}" y="{iso(11.3,0.7,2.75)[1]+3}" text-anchor="middle" fill="#0f172a" font-size="9.5" font-weight="700" font-family="sans-serif">CONFERENCE ROOM</text>',
            f'<rect x="{iso(1.2,9.8,2.75)[0]-75}" y="{iso(1.2,9.8,2.75)[1]-11}" width="150" height="20" rx="5" fill="#fff" stroke="#94a3b8"/><text x="{iso(1.2,9.8,2.75)[0]}" y="{iso(1.2,9.8,2.75)[1]+3}" text-anchor="middle" fill="#0f766e" font-size="9.5" font-weight="700" font-family="sans-serif">INTELLIGENCE &amp; GROWTH</text>',
            f'<rect x="{iso(19.2,7.2,2.75)[0]-85}" y="{iso(19.2,7.2,2.75)[1]-11}" width="170" height="20" rx="5" fill="#fff" stroke="#94a3b8"/><text x="{iso(19.2,7.2,2.75)[0]}" y="{iso(19.2,7.2,2.75)[1]+3}" text-anchor="middle" fill="#6d28d9" font-size="9.5" font-weight="700" font-family="sans-serif">CREATIVE &amp; COMMUNICATIONS</text>',
        ])
        svg_html = f'<div style="background:#dce8ee;border-radius:10px;border:1px solid #cbd5e1;overflow:hidden;"><svg viewBox="0 20 1120 660" style="width:100%;height:580px;display:block;">{rooms}{pins}{labels}</svg></div>'
        components.html(svg_html, height=600)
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
        fig.update_geos(projection_type="orthographic", projection_rotation=dict(lon=35, lat=28), showcountries=True)
        fig.update_layout(height=460, margin=dict(t=10, b=10, l=10, r=10))
        st.plotly_chart(fig, use_container_width=True)

        weak = [p for p in portfolio if "Tier 3" in p["tier"] or "Tier 4" in p["tier"]]
        st.subheader("Weak & Prospective Markets — Strategies to Implement")
        st.dataframe(weak, use_container_width=True)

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

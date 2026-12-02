import { mount3DOffice } from "/static/js/office3d.js";

const state = {
  companies: [],
  activeCompanyId: null,
  activeView: "virtual-office",
  role: "admin",
  lastMissionId: null,
  officeMode: "isometric", // isometric | list
  zoom: 1.0,
  panX: 0,
  panY: 0,
  drawerEmployeeId: null,
  drawerTab: "chat",
};

const STATUS_DOT_COLOR = {
  available: "#16a34a",
  completed: "#16a34a",
  assigned: "#2563eb",
  researching: "#0284c7",
  working: "#d97706",
  collaborating: "#7c3aed",
  "in meeting": "#9333ea",
  "awaiting approval": "#ea580c",
  blocked: "#dc2626",
  paused: "#64748b",
  offline: "#475569",
};

async function api(path, options = {}) {
  const headers = {
    "Content-Type": "application/json",
    "X-User-Role": state.role,
    "X-User-Id": state.role === "admin" ? "Sireen (CEO)" : `${state.role}@marketinghq.local`,
    ...(options.headers || {}),
  };
  const res = await fetch(path, { ...options, headers });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "Request failed");
  }
  return res.json();
}

function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function statusBadge(status) {
  const s = String(status || "").toLowerCase();
  if (["connected", "completed", "approved", "available"].includes(s))
    return `<span class="badge badge-ok">${escapeHtml(status)}</span>`;
  if (["awaiting_approval", "awaiting approval", "pending", "pending_approval", "running", "working", "researching", "in meeting", "assigned"].includes(s))
    return `<span class="badge badge-warn">${escapeHtml(status)}</span>`;
  if (["disconnected", "unavailable", "rejected", "failed", "blocked", "cancelled"].includes(s))
    return `<span class="badge badge-danger">${escapeHtml(status)}</span>`;
  return `<span class="badge badge-neutral">${escapeHtml(status)}</span>`;
}

async function init() {
  const health = await api("/api/health");
  document.getElementById("execModeBadge").textContent = `Mode: ${health.execution_mode} (${health.llm_provider})`;

  state.companies = await api("/api/companies");
  const select = document.getElementById("companySelect");
  const zeusComp = state.companies.find((c) => c.id === "comp_zeus");
  select.innerHTML =
    `<option value="global">Global Overview (All Workspaces)</option>` +
    state.companies
      .map((c) => `<option value="${c.id}">${escapeHtml(c.name)} (${escapeHtml(c.industry)})</option>`)
      .join("");
  state.activeCompanyId = zeusComp ? "comp_zeus" : (state.companies[0]?.id || "global");
  select.value = state.activeCompanyId;
  updateMedtechBadge();

  select.addEventListener("change", (e) => {
    state.activeCompanyId = e.target.value;
    state.lastMissionId = null;
    updateMedtechBadge();
    renderView();
  });

  document.getElementById("roleSelect").addEventListener("change", (e) => {
    state.role = e.target.value;
    renderView();
  });

  document.querySelectorAll("#navMenu .nav-item").forEach((btn) => {
    btn.addEventListener("click", () => navigateTo(btn.dataset.view));
  });

  document.getElementById("themeToggleBtn").addEventListener("click", () => {
    document.body.classList.toggle("dark-mode");
    renderView();
  });

  document.getElementById("refreshBtn").addEventListener("click", renderView);
  document.getElementById("closeDrawerBtn").addEventListener("click", closeDrawer);
  document.getElementById("drawerBackdrop").addEventListener("click", closeDrawer);
  document.querySelectorAll("#drawerTabs .dtab").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.drawerTab = btn.dataset.dtab;
      document.querySelectorAll("#drawerTabs .dtab").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      renderDrawerBody();
    });
  });

  await renderView();
}

function navigateTo(viewName) {
  state.activeView = viewName;
  document.querySelectorAll("#navMenu .nav-item").forEach((b) => {
    b.classList.toggle("active", b.dataset.view === viewName);
  });
  const activeBtn = document.querySelector(`#navMenu .nav-item[data-view="${viewName}"]`);
  if (activeBtn) {
    document.getElementById("viewTitle").textContent = activeBtn.textContent.replace(/\d+$/, "").trim();
  }
  renderView();
}

function updateMedtechBadge() {
  const comp = state.companies.find((c) => c.id === state.activeCompanyId);
  const badge = document.getElementById("medtechBadge");
  if (comp && comp.is_medtech) badge.classList.remove("hidden");
  else badge.classList.add("hidden");
}

async function renderView() {
  const container = document.getElementById("viewContainer");
  if (!state.activeCompanyId) return;
  try {
    const isGlobal = state.activeCompanyId === "global";
    const approvalUrl = isGlobal ? "/api/approvals?status=pending" : `/api/approvals?company_id=${state.activeCompanyId}&status=pending`;
    const approvals = await api(approvalUrl);
    document.getElementById("approvalCountPill").textContent = approvals.length;

    if (isGlobal && !["dashboard", "global-markets", "virtual-office", "team", "integrations", "approvals", "analytics"].includes(state.activeView)) {
      container.innerHTML = `<div class="card"><span class="badge badge-warn">Workspace Required</span> Select a specific company workspace (e.g., <strong>ZEUS Bioscience</strong>) to manage isolated Knowledge Base, Meetings, Missions, Campaigns, or CRM records.</div>`;
      return;
    }

    switch (state.activeView) {
      case "virtual-office": await renderVirtualOffice(container); break;
      case "dashboard": await renderDashboard(container); break;
      case "global-markets": await renderGlobalMarkets(container); break;
      case "team": await renderTeam(container); break;
      case "meetings": await renderMeetings(container); break;
      case "mission-control": await renderMissionControl(container); break;
      case "approvals": await renderApprovals(container); break;
      case "campaigns": await renderCampaigns(container); break;
      case "crm": await renderCRM(container); break;
      case "knowledge": await renderKnowledge(container); break;
      case "integrations": await renderIntegrations(container); break;
      case "analytics": await renderAnalytics(container); break;
    }
    if (window.lucide) window.lucide.createIcons();
  } catch (err) {
    container.innerHTML = `<div class="card"><span class="badge badge-danger">Error</span> ${escapeHtml(err.message)}</div>`;
  }
}

/* ==================== 2.5D ISOMETRIC VIRTUAL OFFICE ==================== */
async function renderVirtualOffice(el) {
  const cid = state.activeCompanyId === "global" ? (state.companies[0]?.id || "comp_zeus") : state.activeCompanyId;
  const [employees, meetings] = await Promise.all([
    api("/api/employees"),
    api(`/api/meetings?company_id=${cid}`).catch(() => []),
  ]);
  // Put Sireen (Head Manager) at the very top of Executive Management
  employees.sort((a, b) => (a.id === "emp_alex" ? -1 : b.id === "emp_alex" ? 1 : a.name.localeCompare(b.name)));
  const isList = state.officeMode === "list";

  const toolbar = `
    <div class="iso-toolbar">
      <div class="room-pills">
        <button class="room-pill" onclick="window.focus3DRoom ? window.focus3DRoom('full') : window.focusRoom(0,0,1)">Full 3D HQ</button>
        <button class="room-pill" onclick="window.focus3DRoom ? window.focus3DRoom('exec') : window.focusRoom(90,90,1.25)">Executive Suite</button>
        <button class="room-pill" onclick="window.focus3DRoom ? window.focus3DRoom('intel') : window.focusRoom(140,-40,1.25)">Intel &amp; Growth</button>
        <button class="room-pill" onclick="window.focus3DRoom ? window.focus3DRoom('creative') : window.focusRoom(-120,0,1.25)">Creative Studio</button>
        <button class="room-pill" onclick="window.focus3DRoom ? window.focus3DRoom('digital') : window.focusRoom(-100,-120,1.25)">Digital Marketing</button>
        <button class="room-pill" onclick="window.focus3DRoom ? window.focus3DRoom('ops') : window.focusRoom(-100,-120,1.25)">Ops &amp; Compliance</button>
        <button class="room-pill" onclick="window.goView('meetings')">Conference Room</button>
      </div>
      <div class="topbar-actions">
        <button class="btn btn-primary btn-sm" onclick="window.toggleOfficeMode()">
          <i data-lucide="${isList ? "box" : "list"}"></i>${isList ? "3D Office" : "List View"}
        </button>
      </div>
    </div>
  `;

  if (isList) {
    el.innerHTML = toolbar + `
      <div class="card">
        <div class="card-header"><span class="card-title">MARKETING HQ — Accessible Employee Directory (${employees.length} Active)</span></div>
        <table><thead><tr><th>Employee</th><th>Role</th><th>Department</th><th>Status</th><th>Model</th><th>Action</th></tr></thead><tbody>
          ${employees.map((e) => `
            <tr>
              <td><strong>${escapeHtml(e.name)}</strong></td>
              <td>${escapeHtml(e.role)}</td>
              <td>${escapeHtml(e.department)}</td>
              <td>${statusBadge(e.status)}</td>
              <td><code>${escapeHtml(e.model_name)}</code></td>
              <td><button class="btn btn-primary btn-sm" onclick="window.openEmployeeDrawer('${e.id}')">Open Desk</button></td>
            </tr>
          `).join("")}
        </tbody></table>
      </div>
    `;
    return;
  }

  // Build true 2.5D architectural isometric office using exact iso(x,y,z) projection
  const ox = 560, oy = 110, sx = 24, sy = 12;
  const iso = (x, y, z = 0) => [Math.round(ox + (x - y) * sx), Math.round(oy + (x + y) * sy - z * 20)];
  const poly = (pts, fill, stroke = "#cbd5e1", sw = 1, op = 1) =>
    `<polygon points="${pts.map((p) => p.join(",")).join(" ")}" fill="${fill}" stroke="${stroke}" stroke-width="${sw}" opacity="${op}"/>`;

  const wallBox = (x1, y1, x2, y2, h = 2.6, topCol = "#f1f5f9", leftCol = "#e2e8f0", rightCol = "#cbd5e1") => {
    const p1 = iso(x1, y1, 0), p2 = iso(x2, y1, 0), p3 = iso(x2, y2, 0), p4 = iso(x1, y2, 0);
    const t1 = iso(x1, y1, h), t2 = iso(x2, y1, h), t3 = iso(x2, y2, h), t4 = iso(x1, y2, h);
    return (
      poly([p4, p3, t3, t4], leftCol, "#94a3b8", 0.8) +
      poly([p3, p2, t2, t3], rightCol, "#94a3b8", 0.8) +
      poly([t1, t2, t3, t4], topCol, "#94a3b8", 0.8)
    );
  };

  const floorSlab = (x1, y1, x2, y2, col, stroke = "#94a3b8") =>
    poly([iso(x1, y1), iso(x2, y1), iso(x2, y2), iso(x1, y2)], col, stroke, 1.2);

  const desk = (x, y) => {
    const top = poly([iso(x - 0.7, y - 0.4, 0.7), iso(x + 0.7, y - 0.4, 0.7), iso(x + 0.7, y + 0.4, 0.7), iso(x - 0.7, y + 0.4, 0.7)], "#e2c49f", "#b08968", 0.9);
    const front = poly([iso(x - 0.7, y + 0.4, 0), iso(x + 0.7, y + 0.4, 0), iso(x + 0.7, y + 0.4, 0.7), iso(x - 0.7, y + 0.4, 0.7)], "#c8a27a", "#9c744f", 0.8);
    const side = poly([iso(x + 0.7, y - 0.4, 0), iso(x + 0.7, y + 0.4, 0), iso(x + 0.7, y + 0.4, 0.7), iso(x + 0.7, y - 0.4, 0.7)], "#b08968", "#8c6239", 0.8);
    const mon = poly([iso(x - 0.3, y - 0.1, 0.75), iso(x + 0.3, y - 0.1, 0.75), iso(x + 0.3, y - 0.1, 1.25), iso(x - 0.3, y - 0.1, 1.25)], "#1e293b", "#0f172a", 0.8);
    return front + side + top + mon;
  };

  const windowWall = (x1, y1, x2, y2, h = 2.6) => {
    const base = wallBox(x1, y1, x2, y2, h, "#f8fafc", "#e2e8f0", "#cbd5e1");
    const g1 = iso(x1 + 0.4, y1 + 0.1, 0.9), g2 = iso(x2 - 0.4, y2 + 0.1, 0.9), g3 = iso(x2 - 0.4, y2 + 0.1, 2.1), g4 = iso(x1 + 0.4, y1 + 0.1, 2.1);
    return base + poly([g1, g2, g3, g4], "#bae6fd", "#64748b", 0.9, 0.75);
  };

  // Architectural rooms (exact isometric grid)
  const roomsSvg = [
    // Main base shadow
    poly([iso(0, 0, -0.2), iso(21, 0, -0.2), iso(21, 19, -0.2), iso(0, 19, -0.2)], "#cbd5e1", "none", 0, 0.5),
    // 1. CEO & Executive Suite (top-left)
    floorSlab(1, 1, 8, 6.5, "#f3ede2"),
    // 2. Conference Room (top-center)
    floorSlab(8.2, 1, 14.5, 6.5, "#f8fafc"),
    // 3. Presentation & Mission Control (top-right)
    floorSlab(14.7, 1, 20, 7.5, "#eef2ff"),
    // 4. Intelligence & Growth + Biz Dev (middle-left)
    floorSlab(1, 6.7, 9.5, 13, "#f1f5f9"),
    // 5. Creative & Design Studio (middle-right)
    floorSlab(9.7, 6.7, 20, 13, "#f5f3ff"),
    // 6. Operations, Analytics & Compliance (bottom-left)
    floorSlab(1, 13.2, 10.5, 18.5, "#dbeafe"),
    // 7. Digital Marketing & Employee Lounge (bottom-right)
    floorSlab(10.7, 13.2, 20, 18.5, "#fee2e2"),

    // Outer Back Walls with Windows
    windowWall(1, 0.8, 8, 1, 2.7),
    windowWall(8.2, 0.8, 14.5, 1, 2.7),
    wallBox(14.7, 0.8, 20, 1, 2.7),
    windowWall(0.8, 1, 1, 13, 2.7),
    wallBox(0.8, 13.2, 1, 18.5, 2.7),

    // Glass & Interior Partitions
    wallBox(8, 1, 8.2, 6.5, 2.3, "#e2e8f0", "#cbd5e1", "#94a3b8"),
    wallBox(14.5, 1, 14.7, 7.5, 2.3, "#e2e8f0", "#cbd5e1", "#94a3b8"),
    wallBox(1, 6.5, 9.5, 6.7, 2.1, "#e2e8f0", "#bae6fd", "#93c5fd"),
    wallBox(9.7, 6.5, 20, 6.7, 2.1, "#e2e8f0", "#cbd5e1", "#94a3b8"),
    wallBox(1, 13, 10.5, 13.2, 2.1, "#e2e8f0", "#cbd5e1", "#94a3b8"),
    wallBox(10.7, 13, 20, 13.2, 2.1, "#fca5a5", "#f87171", "#ef4444"),

    // Conference Table & Screen
    (() => {
      const [cx, cy] = iso(11.3, 3.8, 0.65);
      const scr = poly([iso(10, 1.1, 1.0), iso(12.8, 1.1, 1.0), iso(12.8, 1.1, 2.2), iso(10, 1.1, 2.2)], "#ffffff", "#334155", 1.5);
      return scr + `<ellipse cx="${cx}" cy="${cy}" rx="54" ry="26" fill="#ffffff" stroke="#64748b" stroke-width="1.5"/>`;
    })(),

    // Presentation Screen & Podium
    poly([iso(16.2, 1.1, 1.0), iso(18.8, 1.1, 1.0), iso(18.8, 1.1, 2.3), iso(16.2, 1.1, 2.3)], "#ffffff", "#1d4ed8", 1.5),
    desk(17.5, 3.2),

    // Lounge Sofas (bottom-right)
    wallBox(14.5, 15.2, 16.5, 16.2, 0.8, "#fca5a5", "#f87171", "#ef4444"),
    wallBox(17.2, 14.5, 18.2, 16.5, 0.8, "#fca5a5", "#f87171", "#ef4444"),

  ].join("");

  // Room Labels rendered AFTER pins so they are never obstructed
  const roomLabelsSvg = (() => {
    const lbl = (gx, gy, text, bg, fg, clickView = null) => {
      const [lx, ly] = iso(gx, gy, 2.75);
      const w = text.length * 6.8 + 16;
      const inner = `
        <rect x="${lx - w / 2}" y="${ly - 11}" width="${w}" height="20" rx="5" fill="${bg}" opacity="0.96" stroke="#94a3b8" stroke-width="1"/>
        <text x="${lx}" y="${ly + 3}" text-anchor="middle" fill="${fg}" font-size="10" font-weight="700" font-family="sans-serif">${text}</text>
      `;
      return clickView ? `<g class="room-click" onclick="window.goView('${clickView}')">${inner}</g>` : inner;
    };
    return (
      lbl(4.2, 0.7, "EXECUTIVE MANAGEMENT", "#ffffff", "#1e293b") +
      lbl(11.3, 0.7, "CONFERENCE ROOM", "#ffffff", "#0f172a", "meetings") +
      lbl(17.5, 0.7, "MISSION CONTROL", "#1d4ed8", "#ffffff", "mission-control") +
      lbl(1.2, 9.8, "INTELLIGENCE & GROWTH", "#ffffff", "#0f766e") +
      lbl(19.2, 7.2, "CREATIVE & COMMUNICATIONS", "#ffffff", "#6d28d9") +
      lbl(1.5, 17.8, "OPERATIONS & QUALITY (KB)", "#ffffff", "#1e40af", "knowledge") +
      lbl(18.5, 17.8, "DIGITAL MARKETING & LOUNGE", "#ffffff", "#991b1b")
    );
  })();

  // Exact isometric grid coordinates for all 15 AI employees
  const gridPos = {
    emp_alex: [3.2, 3.6],
    emp_morgan: [6.0, 4.4],
    emp_daniel: [2.8, 8.6],
    emp_victoria: [5.4, 8.6],
    emp_adrian: [3.4, 11.2],
    emp_emma: [6.4, 11.2],
    emp_sophia: [11.5, 8.8],
    emp_olivia: [14.6, 8.8],
    emp_mia: [12.0, 11.4],
    emp_lucas: [15.2, 11.4],
    emp_james: [3.2, 15.6],
    emp_charlotte: [6.8, 15.6],
    emp_isabella: [12.2, 15.6],
    emp_noah: [15.4, 15.6],
    emp_ethan: [18.2, 11.4],
  };

  const pinsSvg = employees.map((e, idx) => {
    const [gx, gy] = gridPos[e.id] || [10 + (idx % 4) * 2, 8 + Math.floor(idx / 4) * 2];
    const [px, py] = iso(gx, gy, 0.7);
    const dotColor = STATUS_DOT_COLOR[String(e.status || "available").toLowerCase()] || "#16a34a";
    const hairCols = ["#1e293b", "#78350f", "#451a03", "#334155", "#92400e"];
    const hair = hairCols[idx % hairCols.length];
    return `
      ${desk(gx, gy)}
      <g class="emp-pin" transform="translate(${px}, ${py - 8})" onclick="window.openEmployeeCard('${e.id}', ${px}, ${py})">
        <!-- Teardrop Pin -->
        <path class="pin-ring" d="M 0,4 C -14,-8 -18,-20 -18,-28 A 18,18 0 1,1 18,-28 C 18,-20 14,-8 0,4 Z" fill="#ffffff" stroke="#0f172a" stroke-width="1.8"/>
        <circle cx="0" cy="-28" r="14.5" fill="#e2e8f0"/>
        <!-- Human-style SVG Avatar -->
        <path d="M -10,-18 C -10,-24 10,-24 10,-18 Z" fill="${escapeHtml(e.avatar_color || "#1d4ed8")}"/>
        <circle cx="0" cy="-30" r="6.5" fill="#fde68a"/>
        <path d="M -7,-31 C -7,-38 7,-38 7,-31 C 5,-34 -5,-34 -7,-31 Z" fill="${hair}"/>
        <circle cx="-2.2" cy="-30" r="0.9" fill="#0f172a"/>
        <circle cx="2.2" cy="-30" r="0.9" fill="#0f172a"/>
        <!-- Status Dot -->
        <circle cx="13" cy="-41" r="5" fill="${dotColor}" stroke="#ffffff" stroke-width="1.5"/>
        <!-- Nameplate -->
        <rect x="-32" y="8" width="64" height="14" rx="3" fill="#0f172a" opacity="0.92"/>
        <text x="0" y="18" text-anchor="middle" fill="#f8fafc" font-size="8.5" font-weight="600" font-family="sans-serif">${escapeHtml(e.name)}</text>
      </g>
    `;
  }).join("");

  const deptOrder = [
    "Executive Management",
    "Intelligence & Growth",
    "Creative & Communications",
    "Digital Marketing",
    "Operations & Quality",
  ];
  const byDept = {};
  for (const e of employees) {
    (byDept[e.department] = byDept[e.department] || []).push(e);
  }
  const deptDirectoryHtml = deptOrder
    .filter((d) => byDept[d]?.length)
    .map((d) => `
      <div class="card">
        <div class="card-header">
          <span class="card-title">${escapeHtml(d)}</span>
          <span class="badge badge-neutral">${byDept[d].length} AI Employee(s)</span>
        </div>
        <div class="grid-2">
          ${byDept[d].map((e) => `
            <div class="desk-item">
              <div class="desk-header">
                <div>
                  <span class="desk-name">${escapeHtml(e.name)}</span>
                  <div class="kpi-sub"><strong>${escapeHtml(e.role)}</strong></div>
                </div>
                ${statusBadge(e.status)}
              </div>
              <p style="font-size:12.5px; color:var(--navy-800); margin-top:4px;">${escapeHtml(e.system_instructions)}</p>
              <div style="display:flex; gap:6px; margin-top:8px;">
                <button class="btn btn-primary btn-sm" onclick="window.openEmployeeDrawer('${e.id}', 'chat')">Chat</button>
                <button class="btn btn-secondary btn-sm" onclick="window.openEmployeeDrawer('${e.id}', 'assign')">Assign Task</button>
                <button class="btn btn-secondary btn-sm" onclick="window.openEmployeeDrawer('${e.id}', 'work')">Deliverables</button>
              </div>
            </div>
          `).join("")}
        </div>
      </div>
    `).join("");

  const latestHuddle = meetings[0];
  const huddleHtml = `
    <div class="card">
      <div class="card-header">
        <div>
          <span class="card-title">Live Office Collaboration &amp; Strategy Huddle</span>
          <div class="kpi-sub">Employees meet, challenge assumptions, and co-develop strategies under Head Manager <strong>Sireen</strong>.</div>
        </div>
        <div style="display:flex; gap:8px; align-items:center;">
          <input id="huddleTopic" value="20-Market Growth, Weak-Market Recovery &amp; Social Strategy" style="padding:6px 10px; border:1px solid var(--slate-300); border-radius:6px; width:280px;" />
          <button class="btn btn-primary btn-sm" id="runHuddleBtn">Hold Office Huddle</button>
        </div>
      </div>
      ${latestHuddle ? `
        <div class="kpi-sub" style="margin-bottom:8px;"><strong>${escapeHtml(latestHuddle.title)}</strong> &mdash; ${escapeHtml(latestHuddle.executive_summary)}</div>
        <div class="msg-feed">
          ${(latestHuddle.transcript_json || []).map((t) => `
            <div class="msg-row"><strong>${escapeHtml(t.name)} (${escapeHtml(t.role)}):</strong> ${escapeHtml(t.statement)}</div>
          `).join("")}
        </div>
      ` : `<p class="kpi-sub">Click "Hold Office Huddle" to have your AI team meet and discuss strategy together.</p>`}
    </div>
  `;

  el.innerHTML = toolbar + `
    <div class="office-3d-wrap" id="office3dWrap">
      <canvas id="office3dCanvas"></canvas>
      <div class="labels-3d-layer" id="labels3dLayer"></div>
      <div class="hud-3d-hint">Head Manager: Sireen &bull; Drag to rotate 360° &bull; Scroll to zoom &bull; Click any AI employee</div>
      <div id="empPopover" class="hidden" style="position:absolute; top:16px; right:16px; width:265px; background:var(--white); border:1px solid var(--slate-200); border-radius:10px; padding:14px; box-shadow:0 12px 28px rgba(15,23,42,0.22); z-index:20;"></div>
    </div>
    ${huddleHtml}
    ${deptDirectoryHtml}
  `;

  document.getElementById("runHuddleBtn")?.addEventListener("click", async () => {
    const btn = document.getElementById("runHuddleBtn");
    btn.disabled = true; btn.textContent = "Team Discussing...";
    await api("/api/office/collaborate", {
      method: "POST",
      body: JSON.stringify({ company_id: cid, topic: document.getElementById("huddleTopic").value }),
    });
    await renderView();
  });

  const canvas3d = document.getElementById("office3dCanvas");
  const labels3d = document.getElementById("labels3dLayer");
  const ok3d = mount3DOffice(canvas3d, labels3d, employees, STATUS_DOT_COLOR, (empId) => window.openEmployeeCard(empId), latestHuddle?.transcript_json || []);
  if (!ok3d) {
    // Graceful 2.5D SVG fallback if WebGL is unavailable
    document.getElementById("office3dWrap").outerHTML = `
      <div class="iso-viewport" id="isoViewport">
        <div class="iso-stage" id="isoStage" style="transform: translate(${state.panX}px, ${state.panY}px) scale(${state.zoom});">
          <svg class="iso-svg" viewBox="0 20 1120 660" preserveAspectRatio="xMidYMid meet" xmlns="http://www.w3.org/2000/svg">
            ${roomsSvg}
            ${pinsSvg}
            ${roomLabelsSvg}
          </svg>
        </div>
        <div id="empPopover" class="hidden" style="position:absolute; top:16px; right:16px; width:260px; background:var(--white); border:1px solid var(--slate-200); border-radius:10px; padding:14px; box-shadow:0 10px 25px rgba(15,23,42,0.15); z-index:20;"></div>
      </div>
    `;
  }
}

window.toggleOfficeMode = () => { state.officeMode = state.officeMode === "isometric" ? "list" : "isometric"; renderView(); };
window.zoomOffice = (delta) => { state.zoom = Math.max(0.7, Math.min(2.0, state.zoom + delta)); renderView(); };
window.focusRoom = (x, y, z) => { state.panX = x; state.panY = y; state.zoom = z; renderView(); };
window.goView = (v) => navigateTo(v);

window.openEmployeeCard = async (employeeId) => {
  const pop = document.getElementById("empPopover");
  if (!pop) return window.openEmployeeDrawer(employeeId);
  const cid = state.activeCompanyId === "global" ? (state.companies[0]?.id || "comp_zeus") : state.activeCompanyId;
  const detail = await api(`/api/employees/${employeeId}/detail?company_id=${cid}`);
  const e = detail.employee;
  pop.classList.remove("hidden");
  pop.innerHTML = `
    <div style="display:flex; justify-content:space-between; align-items:start;">
      <div>
        <div style="font-weight:700; font-size:15px;">${escapeHtml(e.name)}</div>
        <div class="kpi-sub">${escapeHtml(e.role)}</div>
      </div>
      <button class="btn btn-secondary btn-sm" onclick="document.getElementById('empPopover').classList.add('hidden')">X</button>
    </div>
    <div style="margin:8px 0;">${statusBadge(e.status)} <span class="kpi-sub">${escapeHtml(e.department)}</span></div>
    <p class="kpi-sub">${escapeHtml(e.personality)}</p>
    <div style="display:flex; gap:6px; margin-top:12px;">
      <button class="btn btn-primary btn-sm" onclick="window.openEmployeeDrawer('${e.id}', 'chat')">Chat</button>
      <button class="btn btn-secondary btn-sm" onclick="window.openEmployeeDrawer('${e.id}', 'assign')">Assign</button>
      <button class="btn btn-secondary btn-sm" onclick="window.openEmployeeDrawer('${e.id}', 'work')">Work</button>
    </div>
  `;
};

/* ==================== EMPLOYEE INTERACTION DRAWER ==================== */
window.openEmployeeDrawer = async (employeeId, tab = "chat") => {
  state.drawerEmployeeId = employeeId;
  state.drawerTab = tab;
  document.querySelectorAll("#drawerTabs .dtab").forEach((b) => b.classList.toggle("active", b.dataset.dtab === tab));
  document.getElementById("employeeDrawer").classList.remove("hidden");
  await renderDrawerBody();
  if (window.lucide) window.lucide.createIcons();
};

function closeDrawer() {
  document.getElementById("employeeDrawer").classList.add("hidden");
  state.drawerEmployeeId = null;
}

async function renderDrawerBody() {
  if (!state.drawerEmployeeId) return;
  const cid = state.activeCompanyId === "global" ? (state.companies[0]?.id || "comp_zeus") : state.activeCompanyId;
  const detail = await api(`/api/employees/${state.drawerEmployeeId}/detail?company_id=${cid}`);
  const emp = detail.employee;

  document.getElementById("drawerEmpName").textContent = `${emp.name} — ${emp.role}`;
  document.getElementById("drawerEmpMeta").innerHTML = `${escapeHtml(emp.department)} | ${statusBadge(emp.status)} | Model: <code>${escapeHtml(emp.model_name)}</code>`;

  const body = document.getElementById("drawerBody");
  if (state.drawerTab === "chat") {
    const msgs = detail.chats.map((m) => `
      <div class="chat-bubble ${m.sender === "ceo" ? "chat-ceo" : "chat-emp"}">${escapeHtml(m.message)}</div>
    `).join("") || `<div class="kpi-sub">Start a direct conversation with ${escapeHtml(emp.name)} grounded in the active company workspace.</div>`;

    body.innerHTML = `
      <div class="chat-box" id="empChatBox">${msgs}</div>
      <form id="empChatForm" class="form-grid">
        <div class="form-row"><textarea id="empChatInput" required placeholder="Message ${escapeHtml(emp.name)} directly..."></textarea></div>
        <div><button type="submit" class="btn btn-primary">Send to ${escapeHtml(emp.name)}</button></div>
      </form>
    `;
    document.getElementById("empChatForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      const msg = document.getElementById("empChatInput").value;
      e.target.querySelector("button").disabled = true;
      await api(`/api/employees/${emp.id}/chat`, { method: "POST", body: JSON.stringify({ company_id: cid, message: msg }) });
      await renderDrawerBody();
    });
  } else if (state.drawerTab === "assign") {
    body.innerHTML = `
      <form id="empAssignForm" class="form-grid">
        <div class="form-row"><label>Assignment Title</label><input id="asgTitle" required placeholder="e.g., Saudi Arabia MedTech Market Report" /></div>
        <div class="form-row"><label>Natural Language Instruction</label><textarea id="asgInstr" required placeholder="${escapeHtml(emp.name)}, analyze..."></textarea></div>
        <div><button type="submit" class="btn btn-primary">Assign &amp; Execute Task</button></div>
      </form>
    `;
    document.getElementById("empAssignForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      const btn = e.target.querySelector("button");
      btn.disabled = true; btn.textContent = "Executing...";
      await api(`/api/employees/${emp.id}/assign`, {
        method: "POST",
        body: JSON.stringify({ company_id: cid, title: document.getElementById("asgTitle").value, instruction: document.getElementById("asgInstr").value }),
      });
      state.drawerTab = "work";
      document.querySelectorAll("#drawerTabs .dtab").forEach((b) => b.classList.toggle("active", b.dataset.dtab === "work"));
      await renderDrawerBody();
      await renderView();
    });
  } else if (state.drawerTab === "work") {
    body.innerHTML = detail.assignments.length ? detail.assignments.map((a) => `
      <div class="card">
        <div class="card-header"><span class="card-title">${escapeHtml(a.title)}</span>${statusBadge(a.status)}</div>
        <div class="kpi-sub">Stage: ${escapeHtml(a.progress_stage)} | Confidence: ${a.confidence ?? "-"}</div>
        <p style="margin-top:8px;">${escapeHtml(a.deliverable_json?.summary || a.instruction)}</p>
        <div style="margin-top:10px; display:flex; gap:6px;">
          <button class="btn btn-secondary btn-sm" onclick="window.asgAction('${a.id}','revise')">Request Revision</button>
          <button class="btn btn-secondary btn-sm" onclick="window.asgAction('${a.id}','pause')">Pause</button>
          <button class="btn btn-danger btn-sm" onclick="window.asgAction('${a.id}','cancel')">Cancel</button>
        </div>
      </div>
    `).join("") : `<div class="kpi-sub">No assignments yet for ${escapeHtml(emp.name)} in this workspace.</div>`;
  } else if (state.drawerTab === "profile") {
    body.innerHTML = `
      <div class="card">
        <p><strong>Personality:</strong> ${escapeHtml(emp.personality)}</p>
        <p style="margin-top:6px;"><strong>Instructions:</strong> ${escapeHtml(emp.system_instructions)}</p>
        <p style="margin-top:6px;"><strong>Skills:</strong> ${(emp.skills_json || []).map((s) => `<code>${escapeHtml(s)}</code>`).join(", ")}</p>
        <p style="margin-top:6px;"><strong>Tools:</strong> ${(emp.tools_json || []).map((t) => `<code>${escapeHtml(t)}</code>`).join(", ")}</p>
      </div>
      <form id="empSettingsForm" class="form-grid">
        <div class="form-row"><label>Display Name</label><input id="setEmpName" value="${escapeHtml(emp.name)}" /></div>
        <div class="form-row"><label>AI Model</label>
          <select id="setEmpModel">
            <option value="gemini-2.5-flash" ${emp.model_name === "gemini-2.5-flash" ? "selected" : ""}>gemini-2.5-flash</option>
            <option value="gemini-2.5-pro" ${emp.model_name === "gemini-2.5-pro" ? "selected" : ""}>gemini-2.5-pro</option>
            <option value="gpt-4o-mini" ${emp.model_name === "gpt-4o-mini" ? "selected" : ""}>gpt-4o-mini</option>
            <option value="gpt-4o" ${emp.model_name === "gpt-4o" ? "selected" : ""}>gpt-4o</option>
          </select>
        </div>
        <div style="display:flex; gap:8px;">
          <button type="submit" class="btn btn-primary">Save Settings</button>
          <button type="button" class="btn btn-danger" onclick="window.deactivateEmp('${emp.id}')">Deactivate</button>
        </div>
      </form>
    `;
    document.getElementById("empSettingsForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      await api(`/api/employees/${emp.id}`, {
        method: "PATCH",
        body: JSON.stringify({ name: document.getElementById("setEmpName").value, model_name: document.getElementById("setEmpModel").value }),
      });
      await renderDrawerBody();
      await renderView();
    });
  }
}

window.asgAction = async (id, action) => {
  const notes = action === "revise" ? (prompt("Revision instructions for employee:") || "Refine with stronger citations.") : "";
  await api(`/api/assignments/${id}/action`, { method: "POST", body: JSON.stringify({ action, revision_notes: notes }) });
  await renderDrawerBody();
  await renderView();
};

window.deactivateEmp = async (id) => {
  await api(`/api/employees/${id}`, { method: "PATCH", body: JSON.stringify({ is_active: false }) });
  closeDrawer();
  await renderView();
};

/* ==================== VIRTUAL MEETING ROOM ==================== */
async function renderMeetings(el) {
  const [employees, meetings] = await Promise.all([
    api("/api/employees"),
    api(`/api/meetings?company_id=${state.activeCompanyId}`),
  ]);

  el.innerHTML = `
    <div class="card">
      <div class="card-header"><span class="card-title">Virtual Conference Room — Convene AI Employees</span></div>
      <form id="meetingForm" class="form-grid">
        <div class="form-row"><label>Meeting Title</label><input id="mtgTitle" value="ZEUS 20-Market &amp; Weak-Market Recovery Sync" placeholder="e.g., Q1 Algeria &amp; Weak-Market Expansion Review" /></div>
        <div class="form-row"><label>Meeting Type</label>
          <select id="mtgType">
            <option value="Strategic Planning">Strategic Planning</option>
            <option value="Weekly Marketing Meeting">Weekly Marketing Meeting</option>
            <option value="Campaign Brainstorming">Campaign Brainstorming</option>
            <option value="Market Entry Discussion">Market Entry Discussion</option>
            <option value="Competitor Review">Competitor Review</option>
            <option value="Executive Decision Review">Executive Decision Review</option>
          </select>
        </div>
        <div class="form-row"><label>Agenda</label><textarea id="mtgAgenda" placeholder="Topics, constraints, and decisions required...">Review 20-market ERP baseline ($936,545.60), weak-market recovery (UAE, UK, Azerbaijan, Kazakhstan), social media audit fixes, and EU MDR Class IIa gates.</textarea></div>
        <div class="form-row"><label>Select Participants</label>
          <div style="display:flex; flex-wrap:wrap; gap:8px;">
            ${employees.map((e, i) => `
              <label style="font-weight:400; display:flex; align-items:center; gap:4px;">
                <input type="checkbox" name="mtgPart" value="${e.id}" ${i < 4 || e.id === "emp_charlotte" ? "checked" : ""}/> ${escapeHtml(e.name)} (${escapeHtml(e.role)})
              </label>
            `).join("")}
          </div>
        </div>
        <div><button type="submit" class="btn btn-primary"><i data-lucide="video"></i>Start AI Conference Session</button></div>
      </form>
    </div>

    ${meetings.map((m) => `
      <div class="card">
        <div class="card-header"><span class="card-title">${escapeHtml(m.title)} (${escapeHtml(m.meeting_type)})</span><span class="kpi-sub">${escapeHtml(m.created_at)}</span></div>
        <p>${escapeHtml(m.executive_summary)}</p>
        <div style="margin-top:10px;"><strong>Transcript:</strong>
          ${(m.transcript_json || []).map((t) => `<div class="msg-row" style="margin-top:6px;"><strong>${escapeHtml(t.name)} (${escapeHtml(t.role)}):</strong> ${escapeHtml(t.statement)}</div>`).join("")}
        </div>
      </div>
    `).join("")}
  `;

  document.getElementById("meetingForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const parts = Array.from(document.querySelectorAll('input[name="mtgPart"]:checked')).map((c) => c.value);
    if (!parts.length) {
      alert("Please select at least one AI employee participant.");
      return;
    }
    const titleVal = document.getElementById("mtgTitle").value.trim() || "Executive Marketing Sync";
    const agendaVal = document.getElementById("mtgAgenda").value.trim() || "Review active campaigns, weak markets, and compliance gates.";
    const btn = e.target.querySelector("button");
    btn.disabled = true; btn.textContent = "Meeting in Progress...";
    try {
      await api("/api/meetings", {
        method: "POST",
        body: JSON.stringify({
          company_id: state.activeCompanyId,
          title: titleVal,
          meeting_type: document.getElementById("mtgType").value,
          agenda: agendaVal,
          participant_ids: parts,
        }),
      });
      await renderView();
    } catch (err) {
      alert("Meeting error: " + err.message);
      btn.disabled = false; btn.textContent = "Start AI Conference Session";
    }
  });
}

/* ==================== OTHER VIEWS ==================== */
function renderMarketGlobeHtml(portfolio) {
  if (!portfolio || !portfolio.length) return "";
  const weak = portfolio.filter((p) => p.tier.includes("Tier 3") || p.tier.includes("Tier 4"));
  return `
    <div class="card">
      <div class="card-header">
        <span class="card-title">Global Market Intelligence — 3D Interactive Globe (20 Markets)</span>
        <span class="badge badge-danger">${weak.length} Weak / Prospective Markets Highlighted</span>
      </div>
      <div id="zeusGlobe" style="width:100%; height:500px;"></div>
    </div>
    <div class="card">
      <div class="card-header"><span class="card-title">Weak &amp; Prospective Markets — Recovery &amp; Growth Strategies</span></div>
      <table>
        <thead><tr><th>Country</th><th>Tier</th><th>ERP Revenue (USD)</th><th>Invoices</th><th>Strategy to Implement</th><th>AI Owner(s)</th></tr></thead>
        <tbody>
          ${weak.map((w) => `
            <tr>
              <td><strong>${escapeHtml(w.country)}</strong></td>
              <td>${w.tier.includes("Tier 3") ? '<span class="badge badge-danger">Weak Market</span>' : '<span class="badge badge-warn">Prospective</span>'}</td>
              <td>$${Number(w.revenue_usd).toLocaleString()}</td>
              <td>${w.invoices}</td>
              <td>${escapeHtml(w.strategy)}</td>
              <td><code>${escapeHtml(w.owner)}</code></td>
            </tr>
          `).join("")}
        </tbody>
      </table>
    </div>
  `;
}

function mountMarketGlobe(portfolio) {
  const el = document.getElementById("zeusGlobe");
  if (!el || !window.Plotly || !portfolio || !portfolio.length) return;
  const isDark = document.body.classList.contains("dark-mode");
  const tierColors = {
    "Tier 1 (Stronghold)": "#3b82f6",
    "Tier 2 (Mid-Market)": "#14b8a6",
    "Tier 2 (Remediation)": "#f59e0b",
    "Tier 3 (Weak Market)": "#ef4444",
    "Tier 4 (Prospective)": "#a855f7",
  };
  const traces = Object.keys(tierColors).map((tier) => {
    const pts = portfolio.filter((p) => p.tier === tier);
    return {
      type: "scattergeo",
      mode: "markers+text",
      name: tier,
      lat: pts.map((p) => p.lat),
      lon: pts.map((p) => p.lon),
      text: pts.map((p) => p.country),
      textposition: "top center",
      textfont: { size: 10, color: isDark ? "#e2e8f0" : "#0f172a" },
      hovertext: pts.map(
        (p) => `<b>${p.country}</b> (${p.tier})<br>Revenue: $${Number(p.revenue_usd).toLocaleString()} (${p.invoices} inv)<br>Strategy: ${p.strategy}<br>Owner: ${p.owner}`
      ),
      hoverinfo: "text",
      marker: {
        size: pts.map((p) => (p.tier.includes("Tier 3") ? 13 : p.tier.includes("Tier 1") ? 16 : 11)),
        color: tierColors[tier],
        line: { width: 1.5, color: "#ffffff" },
      },
    };
  }).filter((t) => t.lat.length > 0);

  window.Plotly.newPlot(
    el,
    traces,
    {
      margin: { t: 10, b: 10, l: 10, r: 10 },
      paper_bgcolor: "rgba(0,0,0,0)",
      font: { color: isDark ? "#f1f5f9" : "#0f172a" },
      geo: {
        projection: { type: "orthographic", rotation: { lon: 35, lat: 28 }, scale: 0.9 },
        showland: true,
        landcolor: isDark ? "#1e293b" : "#e2e8f0",
        showocean: true,
        oceancolor: isDark ? "#0b1220" : "#dbeafe",
        showcountries: true,
        countrycolor: isDark ? "#475569" : "#94a3b8",
        bgcolor: "rgba(0,0,0,0)",
      },
      legend: { orientation: "h", y: -0.02, font: { color: isDark ? "#f1f5f9" : "#0f172a" } },
    },
    { responsive: true, displayModeBar: true }
  );
}

async function renderGlobalMarkets(el) {
  const data = await api("/api/dashboard/global");
  const portfolio = data.market_portfolio || [];
  const weak = portfolio.filter((p) => p.tier.includes("Tier 3") || p.tier.includes("Tier 4"));
  const cid = state.activeCompanyId === "global" ? (state.companies[0]?.id || "comp_zeus") : state.activeCompanyId;

  const ownerToId = (ownerStr) => {
    const s = ownerStr.toLowerCase();
    if (s.includes("charlotte")) return "emp_charlotte";
    if (s.includes("adrian")) return "emp_adrian";
    if (s.includes("daniel")) return "emp_daniel";
    if (s.includes("emma")) return "emp_emma";
    if (s.includes("isabella")) return "emp_isabella";
    if (s.includes("noah")) return "emp_noah";
    return "emp_ethan";
  };

  const extraGlobal = [
    "Germany", "France", "Italy", "Spain", "Poland", "Netherlands", "Switzerland", "Austria",
    "Egypt", "Morocco", "Tunisia", "Lebanon", "Bahrain", "Kenya", "South Africa",
    "India", "Malaysia", "Indonesia", "Thailand", "Vietnam", "Japan", "Australia",
    "Brazil", "Mexico", "Colombia", "Argentina", "United States", "Canada"
  ];
  const allCountries = Array.from(new Set([...portfolio.map((p) => p.country), ...extraGlobal])).sort();

  el.innerHTML = `
    <div class="card">
      <div class="card-header">
        <span class="card-title">Global Marketing — 3D Market Intelligence Globe (21 Countries / Regions)</span>
        <span class="badge badge-danger">${weak.length} Weak / Prospective Markets</span>
      </div>
      <div id="zeusGlobe" style="width:100%; height:480px;"></div>
    </div>

    <div class="grid-2">
      <div class="card">
        <div class="card-header"><span class="card-title">Finding New Customers (AI Lead Gen &amp; Expansion)</span></div>
        <form id="findCustForm" class="form-grid">
          <div class="form-row"><label>Target Country / Market (All Countries)</label>
            <select id="custRegion">
              ${allCountries.map((c) => `<option value="${escapeHtml(c)}" ${c === "Algeria" ? "selected" : ""}>${escapeHtml(c)}</option>`).join("")}
            </select>
          </div>
          <div class="form-row"><label>Or Enter Any Custom Country / City</label>
            <input id="custCustom" placeholder="Optional: type any other country or region..." />
          </div>
          <div class="form-row"><label>Discovery Focus</label>
            <input id="custFocus" value="Identify qualified IVF clinics &amp; distributors, score Fit + Intent, and stage outreach (Approval-Gated)." />
          </div>
          <div><button type="submit" class="btn btn-primary">Run AI Customer Discovery (Emma)</button></div>
        </form>
        <div id="custResult" style="margin-top:12px;"></div>
      </div>

      <div class="card">
        <div class="card-header"><span class="card-title">Weak-Market Recovery Summary</span></div>
        <p class="kpi-sub" style="margin-bottom:10px;">Deploy AI specialists directly to stalled or low-penetration regions. External actions are gated in Approval Center.</p>
        <ul style="padding-left:18px; font-size:13px; display:flex; flex-direction:column; gap:6px;">
          <li><strong>Consumable-to-Hardware Upsell:</strong> Azerbaijan ($1,769, 20 consumable invoices) &rarr; ZPS 26 bundle.</li>
          <li><strong>Regulatory Unlock First:</strong> UK ($1,440) &rarr; UKCA/MHRA check before KOL outreach.</li>
          <li><strong>Prepayment &amp; Freight Break-Even (<code>BE_qty</code>):</strong> Syria, Nigeria, Philippines &rarr; &gt;8% logistics cap.</li>
          <li><strong>Prospective Tender Entry:</strong> Algeria ($0 ERP, 32 clinics) &rarr; French/English tender dossier.</li>
        </ul>
      </div>
    </div>

    <div class="card">
      <div class="card-header"><span class="card-title">Solving Weak Markets — Actionable Recovery Playbook</span></div>
      <table>
        <thead><tr><th>Country</th><th>Tier</th><th>ERP Revenue</th><th>Invoices</th><th>Recovery Strategy</th><th>AI Owner(s)</th><th>Action</th></tr></thead>
        <tbody>
          ${weak.map((w) => `
            <tr>
              <td><strong>${escapeHtml(w.country)}</strong></td>
              <td>${w.tier.includes("Tier 3") ? '<span class="badge badge-danger">Weak Market</span>' : '<span class="badge badge-warn">Prospective</span>'}</td>
              <td>$${Number(w.revenue_usd).toLocaleString()}</td>
              <td>${w.invoices}</td>
              <td>${escapeHtml(w.strategy)}</td>
              <td><code>${escapeHtml(w.owner)}</code></td>
              <td><button class="btn btn-primary btn-sm" onclick="window.deployRecovery('${ownerToId(w.owner)}','${escapeHtml(w.country)}','${escapeHtml(w.strategy)}')">Deploy AI Task</button></td>
            </tr>
          `).join("")}
        </tbody>
      </table>
    </div>
  `;
  mountMarketGlobe(portfolio);

  document.getElementById("findCustForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const btn = e.target.querySelector("button");
    btn.disabled = true; btn.textContent = "Running Discovery...";
    try {
      const region = document.getElementById("custCustom").value.trim() || document.getElementById("custRegion").value;
      const focus = document.getElementById("custFocus").value;
      const res = await api("/api/employees/emp_emma/assign", {
        method: "POST",
        body: JSON.stringify({
          company_id: cid,
          title: `Customer Discovery: ${region.split("—")[0].trim()}`,
          instruction: `Find new customers and distributors in ${region}. ${focus}`,
        }),
      });
      document.getElementById("custResult").innerHTML = `<div class="chat-bubble chat-emp"><strong>Emma (${escapeHtml(res.status)}):</strong> ${escapeHtml(res.deliverable_json?.summary || "")}</div>`;
    } finally {
      btn.disabled = false; btn.textContent = "Run AI Customer Discovery (Emma)";
    }
  });
}

window.deployRecovery = async (empId, country, strategy) => {
  const cid = state.activeCompanyId === "global" ? (state.companies[0]?.id || "comp_zeus") : state.activeCompanyId;
  const res = await api(`/api/employees/${empId}/assign`, {
    method: "POST",
    body: JSON.stringify({
      company_id: cid,
      title: `Weak-Market Recovery: ${country}`,
      instruction: `Execute weak-market recovery strategy for ${country}: ${strategy}`,
    }),
  });
  alert(`Recovery task assigned (${res.status}): ${res.deliverable_json?.summary || res.title}`);
};

async function renderDashboard(el) {
  const isGlobal = state.activeCompanyId === "global";
  if (isGlobal) {
    const data = await api("/api/dashboard/global");
    const m = data.metrics;
    const zs = data.zeus_sales || {};
    const countryRows = zs.available
      ? Object.entries(zs.by_country_usd || {}).map(([k, v]) => `<tr><td>${escapeHtml(k)}</td><td>$${Number(v).toLocaleString()}</td></tr>`).join("")
      : "";
    const productRows = zs.available
      ? Object.entries(zs.by_product_usd || {}).map(([k, v]) => `<tr><td>${escapeHtml(k)}</td><td>$${Number(v).toLocaleString()}</td></tr>`).join("")
      : "";

    el.innerHTML = `
      <div class="kpi-grid">
        <div class="card"><div class="kpi-label">Active Workspaces</div><div class="kpi-value">${m.total_workspaces}</div><div class="kpi-sub">Strict KB isolation</div></div>
        <div class="card"><div class="kpi-label">Missions Executed</div><div class="kpi-value">${m.total_missions}</div><div class="kpi-sub">Across all brands</div></div>
        <div class="card"><div class="kpi-label">Pending Approvals</div><div class="kpi-value">${m.pending_approvals}</div><div class="kpi-sub">Human-in-the-loop gate</div></div>
        <div class="card"><div class="kpi-label">Pipeline Leads</div><div class="kpi-value">${m.pipeline_leads}</div><div class="kpi-sub">All workspaces</div></div>
        <div class="card"><div class="kpi-label">ZEUS Audited Revenue</div><div class="kpi-value">${zs.available ? "$" + Number(zs.total_revenue_usd).toLocaleString() : "N/A"}</div><div class="kpi-sub">${zs.available ? `${zs.unique_invoices} invoices (${zs.unique_accounts} accounts)` : ""}</div></div>
      </div>

      <div class="card">
        <div class="card-header"><span class="card-title">Workspace Comparison</span></div>
        <table><thead><tr><th>Company</th><th>Industry</th><th>MedTech</th><th>Missions</th><th>Pending Approvals</th><th>Leads</th></tr></thead><tbody>
          ${data.companies.map((c) => `<tr><td><strong>${escapeHtml(c.name)}</strong></td><td>${escapeHtml(c.industry)}</td><td>${c.is_medtech ? '<span class="badge badge-warn">MDR/IVDR</span>' : "Standard"}</td><td>${c.missions}</td><td>${c.pending_approvals}</td><td>${c.leads}</td></tr>`).join("")}
        </tbody></table>
      </div>

      ${zs.available ? `
      <div class="grid-2">
        <div class="card">
          <div class="card-header"><span class="card-title">ZEUS Bioscience — Revenue by Country (USD)</span><span class="badge badge-ok">ERP Audited</span></div>
          <table><thead><tr><th>Country / Region</th><th>Revenue (USD)</th></tr></thead><tbody>${countryRows}</tbody></table>
        </div>
        <div class="card">
          <div class="card-header"><span class="card-title">ZEUS Bioscience — Revenue by Product (USD)</span><span class="badge badge-ok">ERP Audited</span></div>
          <table><thead><tr><th>Product</th><th>Revenue (USD)</th></tr></thead><tbody>${productRows}</tbody></table>
        </div>
      </div>` : ""}
      ${renderMarketGlobeHtml(data.market_portfolio)}
    `;
    mountMarketGlobe(data.market_portfolio);
    return;
  }

  const data = await api(`/api/dashboard/${state.activeCompanyId}`);
  const m = data.metrics;
  el.innerHTML = `
    <div class="kpi-grid">
      <div class="card"><div class="kpi-label">Missions Executed</div><div class="kpi-value">${m.total_missions}</div><div class="kpi-sub">Workspace: ${escapeHtml(data.company.name)}</div></div>
      <div class="card"><div class="kpi-label">Pending Approvals</div><div class="kpi-value">${m.pending_approvals}</div><div class="kpi-sub">Human-in-the-loop gate</div></div>
      <div class="card"><div class="kpi-label">Pipeline Leads</div><div class="kpi-value">${m.pipeline_leads}</div><div class="kpi-sub">Staged &amp; qualified</div></div>
      <div class="card"><div class="kpi-label">Connected Integrations</div><div class="kpi-value">${m.connected_integrations} / ${m.total_integrations}</div><div class="kpi-sub">Zero fabricated telemetry</div></div>
      <div class="card"><div class="kpi-label">API Usage Cost</div><div class="kpi-value">$${Number(m.total_api_cost_usd).toFixed(4)}</div><div class="kpi-sub">${m.total_tokens} tokens tracked</div></div>
    </div>

    <div class="grid-2">
      <div class="card">
        <div class="card-header"><span class="card-title">Recent Missions</span></div>
        ${data.recent_missions.length ? `<table><thead><tr><th>Title</th><th>Mode</th><th>Status</th></tr></thead><tbody>
          ${data.recent_missions.map((ms) => `<tr><td>${escapeHtml(ms.title)}</td><td><code>${escapeHtml(ms.execution_mode)}</code></td><td>${statusBadge(ms.status)}</td></tr>`).join("")}
        </tbody></table>` : `<p class="kpi-sub">No missions run yet. Launch one in Mission Control.</p>`}
      </div>

      <div class="card">
        <div class="card-header"><span class="card-title">Detected Inter-Agent Conflicts</span></div>
        ${data.recent_conflicts.length ? `<table><thead><tr><th>Topic</th><th>Severity</th><th>Resolution</th></tr></thead><tbody>
          ${data.recent_conflicts.map((c) => `<tr><td>${escapeHtml(c.topic)}</td><td>${statusBadge(c.severity)}</td><td>${escapeHtml(c.resolution)}</td></tr>`).join("")}
        </tbody></table>` : `<p class="kpi-sub">No active conflicts recorded.</p>`}
      </div>
    </div>
    ${renderMarketGlobeHtml(data.market_portfolio)}
  `;
  mountMarketGlobe(data.market_portfolio);
}

async function renderMissionControl(el) {
  const missions = await api(`/api/missions?company_id=${state.activeCompanyId}`);
  const activeId = state.lastMissionId || missions[0]?.id;
  let detailHtml = "";
  if (activeId) {
    const detail = await api(`/api/missions/${activeId}`);
    const rpt = detail.mission.executive_report_json || {};
    detailHtml = `
      <div class="card">
        <div class="card-header">
          <span class="card-title">Executive Report: ${escapeHtml(detail.mission.title)}</span>
          ${statusBadge(detail.mission.status)}
        </div>
        <p>${escapeHtml(rpt.cmo_summary || "")}</p>
        <p class="kpi-sub" style="margin-top:8px;"><strong>Avg Confidence:</strong> ${rpt.average_confidence ?? "N/A"} | <strong>Tokens:</strong> ${rpt.token_usage ?? 0} | <strong>Cost:</strong> $${rpt.estimated_cost_usd ?? 0}</p>
        <p class="kpi-sub"><strong>Limitations:</strong> ${escapeHtml(rpt.limitations || "")}</p>
      </div>
      <div class="card">
        <div class="card-header"><span class="card-title">Agent Execution Waves (${detail.tasks.length} Tasks)</span></div>
        <table><thead><tr><th>Wave</th><th>Agent</th><th>Status</th><th>Confidence</th><th>Summary</th></tr></thead><tbody>
          ${detail.tasks.map((t) => `<tr><td>W${t.wave}</td><td><code>${escapeHtml(t.agent_id)}</code></td><td>${statusBadge(t.status)}</td><td>${t.confidence ?? "-"}</td><td>${escapeHtml(t.output_json?.summary || "")}</td></tr>`).join("")}
        </tbody></table>
      </div>
    `;
  }

  el.innerHTML = `
    <div class="card">
      <div class="card-header"><span class="card-title">Launch Multi-Agent Marketing Mission</span></div>
      <form id="missionForm" class="form-grid">
        <div class="form-row"><label>Mission Title</label><input id="msnTitle" required placeholder="e.g., Q1 DACH Distributor & Lead Expansion" /></div>
        <div class="form-row"><label>Business Objective</label><textarea id="msnObjective" required placeholder="Describe target markets, segments, compliance constraints, and KPIs..."></textarea></div>
        <div><button type="submit" class="btn btn-primary"><i data-lucide="play"></i>Execute Coordinated Mission</button></div>
      </form>
    </div>
    ${detailHtml}
  `;

  document.getElementById("missionForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const btn = e.target.querySelector("button");
    btn.disabled = true; btn.textContent = "Orchestrating Waves...";
    const m = await api("/api/missions", {
      method: "POST",
      body: JSON.stringify({
        company_id: state.activeCompanyId,
        title: document.getElementById("msnTitle").value,
        objective: document.getElementById("msnObjective").value,
      }),
    });
    state.lastMissionId = m.id;
    await renderView();
  });
}

async function renderTeam(el) {
  const employees = await api("/api/employees");
  el.innerHTML = `
    <div class="card">
      <div class="card-header"><span class="card-title">Hire / Create New AI Employee</span></div>
      <form id="hireForm" class="form-grid">
        <div class="grid-2">
          <div class="form-row"><label>Name</label><input id="hireName" required placeholder="e.g., Elena" /></div>
          <div class="form-row"><label>Job Title</label><input id="hireRole" required placeholder="e.g., Lifecycle Email Specialist" /></div>
          <div class="form-row"><label>Department</label>
            <select id="hireDept">
              <option>Executive Management</option><option>Intelligence &amp; Growth</option>
              <option>Creative &amp; Communications</option><option>Digital Marketing</option><option>Operations &amp; Quality</option>
            </select>
          </div>
          <div class="form-row"><label>Model</label><select id="hireModel"><option>gemini-2.5-flash</option><option>gemini-2.5-pro</option><option>gpt-4o-mini</option></select></div>
        </div>
        <div><button type="submit" class="btn btn-primary">Hire AI Employee</button></div>
      </form>
    </div>
    <div class="grid-2">
      ${employees.map((e) => `
        <div class="card">
          <div class="card-header">
            <div><div class="card-title">${escapeHtml(e.name)} — ${escapeHtml(e.role)}</div><div class="kpi-sub">${escapeHtml(e.department)}</div></div>
            ${statusBadge(e.status)}
          </div>
          <p>${escapeHtml(e.personality)}</p>
          <p class="kpi-sub" style="margin-top:8px;"><strong>Skills:</strong> ${(e.skills_json || []).map((s) => `<code>${escapeHtml(s)}</code>`).join(", ")}</p>
          <div style="margin-top:10px;"><button class="btn btn-secondary btn-sm" onclick="window.openEmployeeDrawer('${e.id}')">Open Desk &amp; Chat</button></div>
        </div>
      `).join("")}
    </div>
  `;
  document.getElementById("hireForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    await api("/api/employees", {
      method: "POST",
      body: JSON.stringify({
        name: document.getElementById("hireName").value,
        role: document.getElementById("hireRole").value,
        department: document.getElementById("hireDept").value,
        model_name: document.getElementById("hireModel").value,
      }),
    });
    await renderView();
  });
}

async function renderApprovals(el) {
  const url = state.activeCompanyId === "global" ? "/api/approvals" : `/api/approvals?company_id=${state.activeCompanyId}`;
  const approvals = await api(url);
  const commentsById = {};
  await Promise.all(
    approvals.map(async (a) => {
      commentsById[a.id] = await api(`/api/approvals/${a.id}/comments`).catch(() => []);
    })
  );

  el.innerHTML = `
    <div class="card">
      <div class="card-header"><span class="card-title">CEO Approval Center (All Corrections &amp; External Actions Gated)</span></div>
      ${approvals.length ? approvals.map((a) => {
        const cmts = commentsById[a.id] || [];
        return `
          <div class="card" style="margin-bottom:14px;">
            <div class="card-header">
              <div>
                <strong>${escapeHtml(a.title)}</strong>
                <span class="badge badge-neutral" style="margin-left:6px;">${escapeHtml(a.action_type)}</span>
                ${a.requires_scientific_review ? '<span class="badge badge-warn" style="margin-left:6px;">MedTech Review Required</span>' : ""}
              </div>
              ${statusBadge(a.status)}
            </div>
            <p>${escapeHtml(a.summary)}</p>
            <div class="kpi-sub" style="margin-top:4px;">Proposed by: <code>${escapeHtml(a.agent_id)}</code></div>

            <div style="margin-top:10px; padding:10px; background:var(--bg-page); border-radius:6px; border:1px solid var(--slate-200);">
              <div class="kpi-sub" style="margin-bottom:6px;"><strong>CEO &amp; AI Discussion (${cmts.length})</strong></div>
              ${cmts.map((c) => `
                <div class="chat-bubble ${c.sender === "ceo" ? "chat-ceo" : "chat-emp"}" style="margin-bottom:6px;">
                  <strong>${escapeHtml(c.sender_name)}:</strong> ${escapeHtml(c.message)}
                </div>
              `).join("")}
              <div style="display:flex; gap:8px; margin-top:8px;">
                <input id="cmtInput_${a.id}" style="flex:1; padding:7px 10px; border:1px solid var(--slate-300); border-radius:6px;" placeholder="Ask AI employee or leave review comment before deciding..." />
                <button class="btn btn-secondary btn-sm" onclick="window.discussApproval('${a.id}')">Ask AI / Comment</button>
              </div>
            </div>

            <div style="margin-top:10px; display:flex; gap:8px; align-items:center;">
              ${a.status === "pending" ? `
                <button class="btn btn-success btn-sm" onclick="window.decideApproval('${a.id}','approved')">Approve &amp; Apply</button>
                <button class="btn btn-danger btn-sm" onclick="window.decideApproval('${a.id}','rejected')">Reject</button>
              ` : `<span class="kpi-sub">Reviewed by ${escapeHtml(a.reviewed_by || "-")} (${escapeHtml(a.review_notes || "")})</span>`}
            </div>
          </div>
        `;
      }).join("") : `<p class="kpi-sub">No approval requests in this workspace yet.</p>`}
    </div>
  `;
}

window.discussApproval = async (id) => {
  const input = document.getElementById(`cmtInput_${id}`);
  const msg = input?.value?.trim();
  if (!msg) return;
  input.disabled = true;
  await api(`/api/approvals/${id}/discuss`, { method: "POST", body: JSON.stringify({ message: msg }) });
  await renderView();
};

window.decideApproval = async (id, decision) => {
  const notes = document.getElementById(`cmtInput_${id}`)?.value?.trim() || `Reviewed by ${state.role}`;
  await api(`/api/approvals/${id}/decide`, {
    method: "POST",
    body: JSON.stringify({ decision, review_notes: notes }),
  });
  await renderView();
};

async function renderCampaigns(el) {
  const [campaigns, calendar] = await Promise.all([
    api(`/api/companies/${state.activeCompanyId}/campaigns`),
    api(`/api/companies/${state.activeCompanyId}/calendar`),
  ]);
  el.innerHTML = `
    <div class="card">
      <div class="card-header"><span class="card-title">Campaigns</span></div>
      ${campaigns.length ? `<table><thead><tr><th>Name</th><th>Channel</th><th>Budget</th><th>Status</th></tr></thead><tbody>
        ${campaigns.map((c) => `<tr><td>${escapeHtml(c.name)}</td><td>${escapeHtml(c.channel)}</td><td>$${c.budget_usd}</td><td>${statusBadge(c.status)}</td></tr>`).join("")}
      </tbody></table>` : `<p class="kpi-sub">No campaigns staged yet.</p>`}
    </div>
    <div class="card">
      <div class="card-header"><span class="card-title">Content Studio &amp; Calendar</span></div>
      ${calendar.length ? `<table><thead><tr><th>Date</th><th>Platform</th><th>Title</th><th>Compliance</th><th>Status</th></tr></thead><tbody>
        ${calendar.map((i) => `<tr><td>${escapeHtml(i.scheduled_date)}</td><td>${escapeHtml(i.platform)}</td><td>${escapeHtml(i.title)}</td><td>${statusBadge(i.compliance_status)}</td><td>${statusBadge(i.status)}</td></tr>`).join("")}
      </tbody></table>` : `<p class="kpi-sub">No calendar items scheduled yet.</p>`}
    </div>
  `;
}

async function renderCRM(el) {
  const leads = await api(`/api/companies/${state.activeCompanyId}/leads`);
  el.innerHTML = `
    <div class="card">
      <div class="card-header"><span class="card-title">CRM &amp; Lead Pipeline</span></div>
      ${leads.length ? `<table><thead><tr><th>Account</th><th>Role</th><th>Region</th><th>Stage</th><th>Fit</th><th>Intent</th><th>Source</th></tr></thead><tbody>
        ${leads.map((l) => `<tr><td>${escapeHtml(l.account_name)}</td><td>${escapeHtml(l.contact_role)}</td><td>${escapeHtml(l.region)}</td><td>${statusBadge(l.stage)}</td><td>${l.fit_score}</td><td>${l.intent_score}</td><td><code>${escapeHtml(l.source)}</code></td></tr>`).join("")}
      </tbody></table>` : `<p class="kpi-sub">No leads in this workspace pipeline yet.</p>`}
    </div>
  `;
}

async function renderKnowledge(el) {
  const docs = await api(`/api/companies/${state.activeCompanyId}/kb`);
  el.innerHTML = `
    <div class="card">
      <div class="card-header"><span class="card-title">Add Knowledge Document (Isolated Workspace)</span></div>
      <form id="kbForm" class="form-grid">
        <div class="form-row"><label>Category</label>
          <select id="kbCat">
            <option value="overview">overview</option><option value="product">product</option>
            <option value="pricing">pricing</option><option value="competitor">competitor</option>
            <option value="distributor">distributor</option><option value="compliance">compliance</option>
          </select>
        </div>
        <div class="form-row"><label>Title</label><input id="kbTitle" required /></div>
        <div class="form-row"><label>Content</label><textarea id="kbContent" required></textarea></div>
        <div><button type="submit" class="btn btn-primary">Save to Knowledge Base</button></div>
      </form>
    </div>
    <div class="card">
      <div class="card-header"><span class="card-title">Stored Knowledge Documents (${docs.length})</span></div>
      <table><thead><tr><th>Category</th><th>Title</th><th>Content</th></tr></thead><tbody>
        ${docs.map((d) => `<tr><td><span class="badge badge-neutral">${escapeHtml(d.category)}</span></td><td><strong>${escapeHtml(d.title)}</strong></td><td>${escapeHtml(d.content)}</td></tr>`).join("")}
      </tbody></table>
    </div>
  `;
  document.getElementById("kbForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    await api(`/api/companies/${state.activeCompanyId}/kb`, {
      method: "POST",
      body: JSON.stringify({
        category: document.getElementById("kbCat").value,
        title: document.getElementById("kbTitle").value,
        content: document.getElementById("kbContent").value,
      }),
    });
    await renderView();
  });
}

async function renderIntegrations(el) {
  const list = await api("/api/integrations");
  el.innerHTML = `
    <div class="card">
      <div class="card-header"><span class="card-title">External Integrations (Server-Side Auth Only)</span></div>
      <table><thead><tr><th>Integration</th><th>Category</th><th>Auth Type</th><th>Status</th><th>Details</th></tr></thead><tbody>
        ${list.map((i) => `<tr><td><strong>${escapeHtml(i.name)}</strong></td><td>${escapeHtml(i.category)}</td><td>${escapeHtml(i.auth_type)}</td><td>${statusBadge(i.status)}</td><td class="kpi-sub">${escapeHtml(i.details)}</td></tr>`).join("")}
      </tbody></table>
    </div>
  `;
}

async function renderAnalytics(el) {
  const auditUrl = state.activeCompanyId === "global" ? "/api/audit-logs" : `/api/audit-logs?company_id=${state.activeCompanyId}`;
  const [usage, logs] = await Promise.all([api("/api/usage"), api(auditUrl)]);
  el.innerHTML = `
    <div class="kpi-grid">
      <div class="card"><div class="kpi-label">Total Agent Calls</div><div class="kpi-value">${usage.calls}</div></div>
      <div class="card"><div class="kpi-label">Prompt Tokens</div><div class="kpi-value">${usage.prompt_tokens}</div></div>
      <div class="card"><div class="kpi-label">Completion Tokens</div><div class="kpi-value">${usage.completion_tokens}</div></div>
      <div class="card"><div class="kpi-label">Estimated Cost</div><div class="kpi-value">$${Number(usage.total_cost_usd).toFixed(4)}</div></div>
    </div>
    <div class="card">
      <div class="card-header"><span class="card-title">Immutable Governance &amp; Audit Log</span></div>
      <table><thead><tr><th>Timestamp</th><th>Actor</th><th>Role</th><th>Action</th><th>Resource</th></tr></thead><tbody>
        ${logs.map((l) => `<tr><td class="kpi-sub">${escapeHtml(l.created_at)}</td><td>${escapeHtml(l.actor)}</td><td><code>${escapeHtml(l.actor_role)}</code></td><td>${escapeHtml(l.action)}</td><td><code>${escapeHtml(l.resource_type)}:${escapeHtml(l.resource_id)}</code></td></tr>`).join("")}
      </tbody></table>
    </div>
  `;
}

init();

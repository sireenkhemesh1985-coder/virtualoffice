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

    if (isGlobal && !["dashboard", "virtual-office", "team", "integrations", "approvals", "analytics"].includes(state.activeView)) {
      container.innerHTML = `<div class="card"><span class="badge badge-warn">Workspace Required</span> Select a specific company workspace (e.g., <strong>ZEUS Bioscience</strong>) to manage isolated Knowledge Base, Meetings, Missions, Campaigns, or CRM records.</div>`;
      return;
    }

    switch (state.activeView) {
      case "virtual-office": await renderVirtualOffice(container); break;
      case "dashboard": await renderDashboard(container); break;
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
  const employees = await api("/api/employees");
  const isList = state.officeMode === "list";

  const toolbar = `
    <div class="iso-toolbar">
      <div class="room-pills">
        <button class="room-pill" onclick="window.focusRoom(0,0,1)">Full HQ</button>
        <button class="room-pill" onclick="window.focusRoom(90,90,1.25)">CEO &amp; Exec</button>
        <button class="room-pill" onclick="window.focusRoom(140,-40,1.25)">Intel &amp; Growth</button>
        <button class="room-pill" onclick="window.focusRoom(-120,0,1.25)">Creative Studio</button>
        <button class="room-pill" onclick="window.focusRoom(-100,-120,1.25)">Digital &amp; Ops</button>
        <button class="room-pill" onclick="window.goView('meetings')">Conference Room</button>
      </div>
      <div class="topbar-actions">
        ${!isList ? `
          <button class="btn btn-secondary btn-sm" onclick="window.zoomOffice(0.15)"><i data-lucide="zoom-in"></i></button>
          <button class="btn btn-secondary btn-sm" onclick="window.zoomOffice(-0.15)"><i data-lucide="zoom-out"></i></button>
          <button class="btn btn-secondary btn-sm" onclick="window.focusRoom(0,0,1)">Reset</button>
        ` : ""}
        <button class="btn btn-primary btn-sm" onclick="window.toggleOfficeMode()">
          <i data-lucide="${isList ? "box" : "list"}"></i>${isList ? "2.5D Office" : "List View"}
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

  // Build SVG pins for all active employees
  const pinsSvg = employees.map((e) => {
    const dotColor = STATUS_DOT_COLOR[String(e.status || "available").toLowerCase()] || "#16a34a";
    const initials = escapeHtml(e.name.slice(0, 2).toUpperCase());
    return `
      <g class="emp-pin" transform="translate(${e.desk_x}, ${e.desk_y})" onclick="window.openEmployeeDrawer('${e.id}')">
        <!-- Desk footprint -->
        <polygon points="-24,8 0,-4 24,8 0,20" fill="#cbd5e1" stroke="#64748b" stroke-width="1"/>
        <rect x="-8" y="-2" width="16" height="9" rx="1.5" fill="#1e293b"/>
        <!-- Pin Drop -->
        <circle class="pin-ring" cx="0" cy="-22" r="17" fill="#ffffff" stroke="#0f172a" stroke-width="2"/>
        <circle cx="0" cy="-22" r="13.5" fill="${escapeHtml(e.avatar_color || "#1d4ed8")}"/>
        <text x="0" y="-18" text-anchor="middle" fill="#ffffff" font-size="10" font-weight="700" font-family="sans-serif">${initials}</text>
        <!-- Status Dot -->
        <circle cx="12" cy="-34" r="5" fill="${dotColor}" stroke="#ffffff" stroke-width="1.5"/>
        <!-- Nameplate -->
        <rect x="-34" y="16" width="68" height="15" rx="3" fill="#0f172a" opacity="0.9"/>
        <text x="0" y="26.5" text-anchor="middle" fill="#f8fafc" font-size="9" font-weight="600" font-family="sans-serif">${escapeHtml(e.name)}</text>
      </g>
    `;
  }).join("");

  el.innerHTML = toolbar + `
    <div class="iso-viewport" id="isoViewport">
      <div class="iso-stage" id="isoStage" style="transform: translate(${state.panX}px, ${state.panY}px) scale(${state.zoom});">
        <svg class="iso-svg" viewBox="0 0 920 650" xmlns="http://www.w3.org/2000/svg">
          <!-- Floor Base -->
          <polygon points="460,40 870,245 460,610 50,245" fill="#f8fafc" stroke="#94a3b8" stroke-width="2"/>

          <!-- CEO Private Office & Executive Suite (Top Center) -->
          <g class="room-click" onclick="window.goView('dashboard')">
            <polygon points="460,60 600,130 460,245 310,170" fill="#e0e7ff" stroke="#475569" stroke-width="1.5"/>
            <text x="455" y="112" text-anchor="middle" fill="#1e293b" font-size="11" font-weight="700">CEO OFFICE (SIREEN) &amp; EXEC</text>
          </g>

          <!-- Conference & Presentation Room (Top Right) -->
          <g class="room-click" onclick="window.goView('meetings')">
            <polygon points="605,135 805,235 670,305 470,205" fill="#e2e8f0" stroke="#475569" stroke-width="1.5"/>
            <ellipse cx="640" cy="220" rx="45" ry="22" fill="#f8fafc" stroke="#64748b" stroke-width="1.5"/>
            <text x="645" y="185" text-anchor="middle" fill="#0f172a" font-size="11" font-weight="700">CONFERENCE ROOM</text>
          </g>

          <!-- Intelligence & Growth Dept (Left Wing) -->
          <polygon points="145,250 325,180 515,275 340,365" fill="#f1f5f9" stroke="#64748b" stroke-width="1.5"/>
          <text x="275" y="255" text-anchor="middle" fill="#0f766e" font-size="11" font-weight="700">INTELLIGENCE &amp; GROWTH</text>

          <!-- Business Dev & Lead Gen Pod (Center-Left) -->
          <polygon points="340,365 515,275 560,435 395,480" fill="#eff6ff" stroke="#64748b" stroke-width="1.5"/>
          <text x="435" y="345" text-anchor="middle" fill="#1d4ed8" font-size="11" font-weight="700">BIZ DEV &amp; LEAD GEN</text>

          <!-- Creative & Design Studio (Right Wing) -->
          <polygon points="545,260 765,265 760,465 555,445" fill="#f5f3ff" stroke="#64748b" stroke-width="1.5"/>
          <text x="650" y="275" text-anchor="middle" fill="#6d28d9" font-size="11" font-weight="700">CREATIVE STUDIO</text>

          <!-- Digital Marketing Dept (Bottom Right) -->
          <polygon points="480,455 755,470 725,600 475,570" fill="#fdf2f8" stroke="#64748b" stroke-width="1.5"/>
          <text x="615" y="478" text-anchor="middle" fill="#be185d" font-size="11" font-weight="700">DIGITAL MARKETING</text>

          <!-- Operations, Analytics & Compliance + Knowledge Library (Bottom Left) -->
          <polygon points="185,435 450,465 440,595 210,550" fill="#fef2f2" stroke="#64748b" stroke-width="1.5"/>
          <text x="315" y="458" text-anchor="middle" fill="#991b1b" font-size="11" font-weight="700">ANALYTICS &amp; COMPLIANCE</text>

          <!-- Knowledge Library & Mission Control Badges -->
          <g class="room-click" onclick="window.goView('knowledge')">
            <rect x="85" y="340" width="120" height="32" rx="6" fill="#0f172a"/>
            <text x="145" y="360" text-anchor="middle" fill="#f8fafc" font-size="10" font-weight="600">KNOWLEDGE LIBRARY</text>
          </g>
          <g class="room-click" onclick="window.goView('mission-control')">
            <rect x="735" y="130" width="125" height="32" rx="6" fill="#1d4ed8"/>
            <text x="797" y="150" text-anchor="middle" fill="#ffffff" font-size="10" font-weight="600">MISSION CONTROL</text>
          </g>

          <!-- 15 AI Employee Workstations -->
          ${pinsSvg}
        </svg>
      </div>
    </div>
  `;

  // Enable drag-to-pan on viewport
  const vp = document.getElementById("isoViewport");
  let dragging = false, startX = 0, startY = 0;
  vp.addEventListener("mousedown", (e) => {
    if (e.target.closest(".emp-pin") || e.target.closest(".room-click")) return;
    dragging = true; startX = e.clientX - state.panX; startY = e.clientY - state.panY;
  });
  window.addEventListener("mousemove", (e) => {
    if (!dragging) return;
    state.panX = e.clientX - startX; state.panY = e.clientY - startY;
    const st = document.getElementById("isoStage");
    if (st) st.style.transform = `translate(${state.panX}px, ${state.panY}px) scale(${state.zoom})`;
  });
  window.addEventListener("mouseup", () => { dragging = false; });
}

window.toggleOfficeMode = () => { state.officeMode = state.officeMode === "isometric" ? "list" : "isometric"; renderView(); };
window.zoomOffice = (delta) => { state.zoom = Math.max(0.7, Math.min(2.0, state.zoom + delta)); renderView(); };
window.focusRoom = (x, y, z) => { state.panX = x; state.panY = y; state.zoom = z; renderView(); };
window.goView = (v) => navigateTo(v);

/* ==================== EMPLOYEE INTERACTION DRAWER ==================== */
window.openEmployeeDrawer = async (employeeId) => {
  state.drawerEmployeeId = employeeId;
  state.drawerTab = "chat";
  document.querySelectorAll("#drawerTabs .dtab").forEach((b) => b.classList.toggle("active", b.dataset.dtab === "chat"));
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
        <div class="form-row"><label>Meeting Title</label><input id="mtgTitle" required placeholder="e.g., Q1 Algeria & DACH Expansion Review" /></div>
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
        <div class="form-row"><label>Agenda</label><textarea id="mtgAgenda" required placeholder="Topics, constraints, and decisions required..."></textarea></div>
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
    const btn = e.target.querySelector("button");
    btn.disabled = true; btn.textContent = "Meeting in Progress...";
    await api("/api/meetings", {
      method: "POST",
      body: JSON.stringify({
        company_id: state.activeCompanyId,
        title: document.getElementById("mtgTitle").value,
        meeting_type: document.getElementById("mtgType").value,
        agenda: document.getElementById("mtgAgenda").value,
        participant_ids: parts,
      }),
    });
    await renderView();
  });
}

/* ==================== OTHER VIEWS ==================== */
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
    `;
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
  `;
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

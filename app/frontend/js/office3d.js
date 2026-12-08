/* Interactive 3D WebGL Architectural Virtual Office using Three.js */

let activeAnimFrame = null;
let activeCameraPreset = null;

const ROOM_PRESETS = {
  full: { pos: [0, 22, 26], target: [0, 0, 0] },
  exec: { pos: [-9, 10, 4], target: [-8, 1, -6] },
  conference: { pos: [0, 10, 4], target: [0, 1, -7] },
  intel: { pos: [-12, 11, 10], target: [-8, 1, 1] },
  creative: { pos: [12, 11, 10], target: [8, 1, 1] },
  digital: { pos: [11, 11, 16], target: [6, 1, 7] },
  ops: { pos: [-11, 11, 16], target: [-6, 1, 7] },
};

const EMPLOYEE_3D_POS = {
  emp_alex: [0.0, 0.2],     // Sireen (Head Manager) alone in central command pod
  emp_morgan: [-6.5, -6.5], // Project Manager in Executive Suite
  emp_daniel: [-10.5, 0.2],
  emp_victoria: [-6.0, 0.2],
  emp_adrian: [-10.5, 3.6],
  emp_emma: [-6.0, 3.6],
  emp_sophia: [5.8, 0.2],
  emp_olivia: [10.3, 0.2],
  emp_mia: [5.8, 3.6],
  emp_lucas: [10.3, 3.6],
  emp_james: [-9.5, 7.6],
  emp_charlotte: [-5.2, 7.6],
  emp_isabella: [4.2, 7.6],
  emp_noah: [8.0, 7.6],
  emp_ethan: [11.6, 7.6],
};

export function mount3DOffice(canvas, labelLayer, employees, statusColors, onSelectEmployee, huddleTranscript = []) {
  if (activeAnimFrame) cancelAnimationFrame(activeAnimFrame);
  if (!window.THREE || !canvas) return false;

  const THREE = window.THREE;
  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
  } catch {
    return false;
  }

  const width = canvas.clientWidth || 960;
  const height = canvas.clientHeight || 600;
  renderer.setSize(width, height, false);
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x0f172a);
  scene.fog = new THREE.FogExp2(0x0f172a, 0.012);

  const camera = new THREE.PerspectiveCamera(44, width / height, 0.1, 150);
  camera.position.set(...ROOM_PRESETS.full.pos);

  const controls = new THREE.OrbitControls(camera, canvas);
  controls.enableDamping = true;
  controls.dampingFactor = 0.07;
  controls.maxPolarAngle = Math.PI / 2.15;
  controls.minDistance = 8;
  controls.maxDistance = 42;

  // Studio Lighting
  scene.add(new THREE.HemisphereLight(0xe0f2fe, 0x1e293b, 0.85));
  const dirLight = new THREE.DirectionalLight(0xffffff, 1.05);
  dirLight.position.set(16, 26, 18);
  dirLight.castShadow = true;
  dirLight.shadow.mapSize.width = 2048;
  dirLight.shadow.mapSize.height = 2048;
  dirLight.shadow.camera.near = 2;
  dirLight.shadow.camera.far = 70;
  dirLight.shadow.camera.left = -20;
  dirLight.shadow.camera.right = 20;
  dirLight.shadow.camera.top = 20;
  dirLight.shadow.camera.bottom = -20;
  scene.add(dirLight);

  // Main Office Floor
  const floorGeo = new THREE.BoxGeometry(28, 0.4, 22);
  const floorMat = new THREE.MeshStandardMaterial({ color: 0xe2e8f0, roughness: 0.75 });
  const floor = new THREE.Mesh(floorGeo, floorMat);
  floor.position.y = -0.2;
  floor.receiveShadow = true;
  scene.add(floor);

  const gridHelper = new THREE.GridHelper(28, 28, 0xcbd5e1, 0xcbd5e1);
  gridHelper.position.y = 0.01;
  scene.add(gridHelper);

  // Helper builders
  const addZoneFloor = (x, z, w, d, color) => {
    const m = new THREE.Mesh(
      new THREE.BoxGeometry(w, 0.05, d),
      new THREE.MeshStandardMaterial({ color, roughness: 0.85 })
    );
    m.position.set(x, 0.02, z);
    m.receiveShadow = true;
    scene.add(m);
  };

  const addWall = (x, z, w, d, h = 2.6, isGlass = false) => {
    const mat = isGlass
      ? new THREE.MeshStandardMaterial({ color: 0x93c5fd, transparent: true, opacity: 0.28, roughness: 0.1 })
      : new THREE.MeshStandardMaterial({ color: 0xf8fafc, roughness: 0.7 });
    const mesh = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
    mesh.position.set(x, h / 2, z);
    mesh.castShadow = !isGlass;
    mesh.receiveShadow = true;
    scene.add(mesh);
  };

  const addDesk = (x, z) => {
    const top = new THREE.Mesh(
      new THREE.BoxGeometry(2.1, 0.1, 1.05),
      new THREE.MeshStandardMaterial({ color: 0xd6b088, roughness: 0.6 })
    );
    top.position.set(x, 0.75, z);
    top.castShadow = true;
    top.receiveShadow = true;
    scene.add(top);

    const legGeo = new THREE.BoxGeometry(0.08, 0.72, 0.85);
    const legMat = new THREE.MeshStandardMaterial({ color: 0x334155 });
    [-0.9, 0.9].forEach((dx) => {
      const leg = new THREE.Mesh(legGeo, legMat);
      leg.position.set(x + dx, 0.36, z);
      leg.castShadow = true;
      scene.add(leg);
    });

    // Dual Monitor
    const mon = new THREE.Mesh(
      new THREE.BoxGeometry(1.15, 0.58, 0.06),
      new THREE.MeshStandardMaterial({ color: 0x0f172a, emissive: 0x1e3a8a, emissiveIntensity: 0.45 })
    );
    mon.position.set(x, 1.12, z - 0.22);
    mon.castShadow = true;
    scene.add(mon);
  };

  // Department Floor Zones
  addZoneFloor(-7.5, -6.5, 11.5, 6.2, 0xe0e7ff); // Executive Management
  addZoneFloor(0.5, -6.5, 4.2, 6.2, 0xf1f5f9);  // Conference Room
  addZoneFloor(7.5, -6.5, 9.2, 6.2, 0xdbeafe);  // Mission Control
  addZoneFloor(-7.5, 1.8, 12.2, 7.6, 0xecfdf5); // Intelligence & Growth
  addZoneFloor(7.5, 1.8, 12.2, 7.6, 0xf5f3ff);  // Creative & Comms
  addZoneFloor(-7.5, 8.0, 11.5, 4.6, 0xeff6ff); // Operations & Quality
  addZoneFloor(7.5, 8.0, 12.2, 4.6, 0xfdf2f8);  // Digital Marketing & Lounge

  // Central Elevated Head Manager Pod for Sireen (alone in center)
  const podPlatform = new THREE.Mesh(
    new THREE.CylinderGeometry(2.3, 2.5, 0.16, 32),
    new THREE.MeshStandardMaterial({ color: 0x1e293b, roughness: 0.4 })
  );
  podPlatform.position.set(0.0, 0.08, 0.2);
  podPlatform.receiveShadow = true;
  scene.add(podPlatform);

  const podRing = new THREE.Mesh(
    new THREE.TorusGeometry(2.35, 0.05, 12, 48),
    new THREE.MeshStandardMaterial({ color: 0x38bdf8, emissive: 0x0284c7, emissiveIntensity: 0.6 })
  );
  podRing.rotation.x = Math.PI / 2;
  podRing.position.set(0.0, 0.17, 0.2);
  scene.add(podRing);

  // Outer Perimeter & Glass Partitions (open around central Head Manager pod)
  addWall(0, -10.8, 28, 0.25, 2.8, false);
  addWall(-13.8, 0, 0.25, 21.6, 2.8, false);
  addWall(13.8, 0, 0.25, 21.6, 2.8, false);
  addWall(-1.8, -6.5, 0.14, 6.2, 2.4, true);
  addWall(2.8, -6.5, 0.14, 6.2, 2.4, true);
  addWall(0, -3.2, 27.4, 0.14, 2.2, true);
  addWall(0, 5.7, 27.4, 0.14, 2.0, true);

  // Conference Table & Screen
  const confTable = new THREE.Mesh(
    new THREE.CylinderGeometry(1.6, 1.6, 0.1, 24),
    new THREE.MeshStandardMaterial({ color: 0xf8fafc, roughness: 0.25 })
  );
  confTable.scale.set(1.0, 1, 1.5);
  confTable.position.set(0.5, 0.78, -6.6);
  confTable.castShadow = true;
  scene.add(confTable);

  const wallScreen = new THREE.Mesh(
    new THREE.BoxGeometry(2.8, 1.4, 0.08),
    new THREE.MeshStandardMaterial({ color: 0x0f172a, emissive: 0x1d4ed8, emissiveIntensity: 0.35 })
  );
  wallScreen.position.set(0.5, 1.7, -10.55);
  scene.add(wallScreen);

  // 15 Sculpted Corporate 3D Employee Avatars (suit, collar, tie, hair, eyes, ears) + Clickable Raycast Targets
  const clickableMeshes = [];
  const labelEntries = [];
  const FEMALE_IDS = new Set(["emp_alex", "emp_victoria", "emp_emma", "emp_sophia", "emp_olivia", "emp_mia", "emp_isabella", "emp_charlotte"]);
  const HAIR_COLORS = [0x1e293b, 0x92400e, 0xd97706, 0x451a03, 0x334155, 0xb45309, 0x7c2d12];
  const TIE_COLORS = [0xfca5a5, 0x93c5fd, 0x86efac, 0xfde047, 0xc4b5fd, 0x67e8f9];

  const tagClickable = (mesh, empId) => {
    mesh.castShadow = true;
    mesh.userData = { employeeId: empId };
    clickableMeshes.push(mesh);
    return mesh;
  };

  employees.forEach((emp, idx) => {
    const [gx, gz] = EMPLOYEE_3D_POS[emp.id] || [-8 + (idx % 5) * 4, 2 + Math.floor(idx / 5) * 3];
    addDesk(gx, gz);

    const group = new THREE.Group();
    group.position.set(gx, 0, gz + 0.68);

    const isFem = FEMALE_IDS.has(emp.id);
    const colHex = emp.id === "emp_alex" ? 0x1e3a8a : parseInt((emp.avatar_color || "#1d4ed8").replace("#", ""), 16);
    const suitMat = new THREE.MeshStandardMaterial({ color: colHex, roughness: 0.55, metalness: 0.05 });
    const pantMat = new THREE.MeshStandardMaterial({ color: 0x1e293b, roughness: 0.7 });
    const shoeMat = new THREE.MeshStandardMaterial({ color: 0x0f172a, roughness: 0.4 });
    const skinMat = new THREE.MeshStandardMaterial({ color: 0xfde0c6, roughness: 0.65 });
    const hairMat = new THREE.MeshStandardMaterial({ color: HAIR_COLORS[idx % HAIR_COLORS.length], roughness: 0.75 });
    const shirtMat = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.55 });
    const tieMat = new THREE.MeshStandardMaterial({ color: TIE_COLORS[idx % TIE_COLORS.length], roughness: 0.45 });
    const caseMat = new THREE.MeshStandardMaterial({ color: 0x1e293b, roughness: 0.5, metalness: 0.2 });
    const tabMat = new THREE.MeshStandardMaterial({ color: 0x38bdf8, emissive: 0x0284c7, emissiveIntensity: 0.55 });

    // Articulated Legs & Shoes (pivoted at hip y = 0.80)
    const makeLeg = (sx) => {
      const lp = new THREE.Group();
      lp.position.set(sx, 0.8, 0);
      const upper = tagClickable(new THREE.Mesh(new THREE.CylinderGeometry(0.078, 0.062, 0.4, 12), pantMat), emp.id);
      upper.position.y = -0.2;
      lp.add(upper);
      const lower = tagClickable(
        new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.048, 0.38, 12), isFem ? skinMat : pantMat),
        emp.id,
      );
      lower.position.y = -0.57;
      lp.add(lower);
      const shoe = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.06, 0.2), shoeMat);
      shoe.position.set(0, -0.77, 0.04);
      lp.add(shoe);
      return lp;
    };
    const legL = makeLeg(-0.105);
    const legR = makeLeg(0.105);
    group.add(legL, legR);
    group.userData.legL = legL;
    group.userData.legR = legR;

    if (isFem) {
      const skirt = tagClickable(new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.21, 0.38, 16), pantMat), emp.id);
      skirt.position.y = 0.72;
      group.add(skirt);
    }

    // Tailored Blazer Torso + Crisp White Shirt Front + Tie
    const torso = tagClickable(
      new THREE.Mesh(new THREE.BoxGeometry(isFem ? 0.34 : 0.4, 0.56, 0.21), suitMat),
      emp.id,
    );
    torso.position.y = 1.12;
    torso.castShadow = true;
    group.add(torso);

    const shirt = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.36, 0.225), shirtMat);
    shirt.position.set(0, 1.2, 0.005);
    group.add(shirt);

    if (!isFem) {
      const tie = new THREE.Mesh(new THREE.ConeGeometry(0.036, 0.3, 8), tieMat);
      tie.rotation.x = Math.PI;
      tie.position.set(0, 1.18, 0.125);
      group.add(tie);
    }

    // Articulated Arms + Hands + Briefcase / Tablet Props
    const makeArm = (sx, prop) => {
      const ap = new THREE.Group();
      ap.position.set(sx, 1.36, 0);
      const sleeve = tagClickable(new THREE.Mesh(new THREE.CylinderGeometry(0.062, 0.05, 0.48, 10), suitMat), emp.id);
      sleeve.position.y = -0.24;
      ap.add(sleeve);
      const hand = new THREE.Mesh(new THREE.SphereGeometry(0.048, 10, 10), skinMat);
      hand.position.y = -0.5;
      ap.add(hand);
      if (prop === "case") {
        const bc = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.24, 0.34), caseMat);
        bc.position.set(sx > 0 ? 0.05 : -0.05, -0.6, 0.02);
        ap.add(bc);
      } else if (prop === "tablet") {
        const tb = new THREE.Mesh(new THREE.BoxGeometry(0.24, 0.18, 0.025), tabMat);
        tb.position.set(0, -0.44, 0.16);
        tb.rotation.x = -0.5;
        ap.add(tb);
      }
      return ap;
    };
    const armL = makeArm(isFem ? -0.23 : -0.26, idx % 3 === 0 ? "tablet" : null);
    const armR = makeArm(isFem ? 0.23 : 0.26, idx % 3 === 1 ? "case" : null);
    group.add(armL, armR);
    group.userData.armL = armL;
    group.userData.armR = armR;

    // Proportional Neck, Oval Head, Eyes & Sculpted Corporate Hair
    const neck = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.07, 0.12, 12), skinMat);
    neck.position.y = 1.44;
    group.add(neck);

    const head = tagClickable(new THREE.Mesh(new THREE.SphereGeometry(0.175, 20, 20), skinMat), emp.id);
    head.scale.set(0.95, 1.08, 0.96);
    head.position.y = 1.64;
    group.add(head);

    [-0.06, 0.06].forEach((ex) => {
      const eye = new THREE.Mesh(new THREE.SphereGeometry(0.02, 8, 8), shoeMat);
      eye.position.set(ex, 1.65, 0.155);
      group.add(eye);
    });

    const hairTop = tagClickable(
      new THREE.Mesh(new THREE.SphereGeometry(0.185, 18, 14, 0, Math.PI * 2, 0, Math.PI * 0.56), hairMat),
      emp.id,
    );
    hairTop.scale.set(0.98, 1.06, 1.0);
    hairTop.position.set(0, 1.67, -0.015);
    hairTop.rotation.x = -0.2;
    group.add(hairTop);

    if (isFem) {
      const backHair = tagClickable(new THREE.Mesh(new THREE.SphereGeometry(0.155, 14, 14), hairMat), emp.id);
      backHair.scale.set(1.12, 1.45, 0.78);
      backHair.position.set(0, 1.54, -0.12);
      group.add(backHair);
    }

    scene.add(group);

    // Floating HTML Nameplate Pill
    const pin = document.createElement("div");
    pin.className = "label-3d-pin";
    if (emp.id === "emp_alex") {
      pin.style.borderColor = "#f59e0b";
      pin.style.boxShadow = "0 0 12px rgba(245, 158, 11, 0.55)";
    }
    const dotColor = statusColors[String(emp.status || "available").toLowerCase()] || "#16a34a";
    const badgeTxt = emp.id === "emp_alex" ? `${emp.name} (Head Mgr)` : emp.name;
    pin.innerHTML = `<span class="label-3d-dot" style="background:${dotColor}"></span><span>${badgeTxt}</span>`;
    pin.addEventListener("click", (ev) => {
      ev.stopPropagation();
      onSelectEmployee(emp.id);
    });
    labelLayer.appendChild(pin);

    // Real speech bubble (from latest huddle/meeting or role collaboration)
    const huddleItem = (huddleTranscript || []).find((h) => h.employee_id === emp.id);
    const bubbleText = huddleItem
      ? huddleItem.statement.slice(0, 58) + "..."
      : `Syncing: ${emp.role.split(" ")[0]} strategy`;
    const bubble = document.createElement("div");
    bubble.style.cssText =
      "position:absolute;transform:translate(-50%,-100%);pointer-events:none;background:rgba(255,255,255,0.95);color:#0f172a;border:1px solid #38bdf8;border-radius:8px;padding:3px 8px;font-size:10px;font-weight:500;max-width:170px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;box-shadow:0 3px 10px rgba(15,23,42,0.2);display:none;";
    bubble.textContent = bubbleText;
    labelLayer.appendChild(bubble);

    labelEntries.push({
      id: emp.id,
      group,
      home: new THREE.Vector3(gx, 0, gz + 0.65),
      target: new THREE.Vector3(gx, 0, gz + 0.65),
      phase: idx * 1.7,
      isHead: emp.id === "emp_alex",
      el: pin,
      bubble,
      worldPos: new THREE.Vector3(gx, 1.95, gz + 0.65),
    });
  });

  // Department 3D Floating Tags
  const deptTags = [
    { text: "SIREEN — HEAD MANAGER", pos: [0.0, 3.25, 0.2] },
    { text: "EXECUTIVE SUITE", pos: [-7.5, 2.9, -9.2] },
    { text: "CONFERENCE ROOM", pos: [0.5, 2.9, -9.2] },
    { text: "MISSION CONTROL", pos: [7.8, 2.9, -9.2] },
    { text: "INTELLIGENCE & GROWTH", pos: [-8.5, 2.6, -1.6] },
    { text: "CREATIVE STUDIO", pos: [8.5, 2.6, -1.6] },
    { text: "OPS & COMPLIANCE", pos: [-7.5, 2.4, 6.2] },
    { text: "DIGITAL MARKETING", pos: [7.5, 2.4, 6.2] },
  ];
  const deptTagEls = deptTags.map((d) => {
    const tag = document.createElement("div");
    tag.className = "dept-3d-tag";
    tag.textContent = d.text;
    labelLayer.appendChild(tag);
    return { el: tag, worldPos: new THREE.Vector3(...d.pos) };
  });

  // Raycaster for 3D Mesh Click
  const raycaster = new THREE.Raycaster();
  const mouse = new THREE.Vector2();
  canvas.addEventListener("click", (e) => {
    const rect = canvas.getBoundingClientRect();
    mouse.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
    mouse.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
    raycaster.setFromCamera(mouse, camera);
    const hits = raycaster.intersectObjects(clickableMeshes);
    if (hits.length > 0 && hits[0].object.userData.employeeId) {
      onSelectEmployee(hits[0].object.userData.employeeId);
    }
  });

  window.focus3DRoom = (name) => {
    const p = ROOM_PRESETS[name] || ROOM_PRESETS.full;
    activeCameraPreset = {
      pos: new THREE.Vector3(...p.pos),
      target: new THREE.Vector3(...p.target),
    };
  };

  const projectTo2D = (vec3, w, h) => {
    const v = vec3.clone().project(camera);
    return { x: (v.x * 0.5 + 0.5) * w, y: (-v.y * 0.5 + 0.5) * h, visible: v.z < 1 };
  };

  const meetingSpots = [
    new THREE.Vector3(-1.4, 0, -5.6),
    new THREE.Vector3(2.2, 0, -5.6),
    new THREE.Vector3(-2.6, 0, 0.2),
    new THREE.Vector3(2.6, 0, 0.2),
    new THREE.Vector3(0.0, 0, 3.2),
  ];
  const clockStart = performance.now();

  const animate = () => {
    activeAnimFrame = requestAnimationFrame(animate);
    const tSec = (performance.now() - clockStart) * 0.001;

    if (activeCameraPreset) {
      camera.position.lerp(activeCameraPreset.pos, 0.08);
      controls.target.lerp(activeCameraPreset.target, 0.08);
      if (camera.position.distanceTo(activeCameraPreset.pos) < 0.15) activeCameraPreset = null;
    }
    controls.update();
    const cw = canvas.clientWidth, ch = canvas.clientHeight;
    if (cw && ch && (canvas.width !== cw || canvas.height !== ch)) {
      renderer.setSize(cw, ch, false);
      camera.aspect = cw / ch;
      camera.updateProjectionMatrix();
    }

    // Natural office walking & collaboration cycle
    for (let i = 0; i < labelEntries.length; i++) {
      const item = labelEntries[i];
      if (!item.isHead) {
        const cycle = (tSec + item.phase) % 24;
        if (cycle < 4) {
          item.target.copy(item.home);
        } else if (cycle < 16) {
          const spot = meetingSpots[(i + Math.floor(tSec / 24)) % meetingSpots.length];
          item.target.set(spot.x + ((i % 3) - 1) * 0.8, 0, spot.z + ((i % 2) - 0.5) * 0.6);
        } else {
          item.target.copy(item.home);
        }
        const dist = item.group.position.distanceTo(item.target);
        if (dist > 0.08) {
          const dir = item.target.clone().sub(item.group.position).normalize();
          item.group.position.addScaledVector(dir, Math.min(dist, 0.085));
          item.group.position.y = Math.abs(Math.sin(tSec * 8 + i)) * 0.06;
          item.group.rotation.y = Math.atan2(dir.x, dir.z);
          item.bubble.style.display = "none";
        } else {
          item.group.position.y = 0;
          const isCollaborating = cycle >= 4 && cycle < 16;
          item.bubble.style.display = isCollaborating ? "block" : "none";
          if (isCollaborating) {
            item.group.lookAt(0, 0, 0.2);
          } else {
            item.group.rotation.y = Math.PI;
          }
        }
      } else {
        // Head Manager Sireen gently surveys the central floor
        item.group.rotation.y = Math.sin(tSec * 0.5) * 0.6;
      }
      item.worldPos.set(item.group.position.x, 1.95 + item.group.position.y, item.group.position.z);
    }

    renderer.render(scene, camera);

    for (const item of labelEntries) {
      const p = projectTo2D(item.worldPos, cw, ch);
      item.el.style.display = p.visible ? "inline-flex" : "none";
      item.el.style.left = `${p.x}px`;
      item.el.style.top = `${p.y}px`;
      if (item.bubble && item.bubble.style.display !== "none") {
        item.bubble.style.left = `${p.x}px`;
        item.bubble.style.top = `${p.y - 26}px`;
      }
    }
    for (const d of deptTagEls) {
      const p = projectTo2D(d.worldPos, cw, ch);
      d.el.style.display = p.visible ? "block" : "none";
      d.el.style.left = `${p.x}px`;
      d.el.style.top = `${p.y}px`;
    }
  };
  animate();
  return true;
}

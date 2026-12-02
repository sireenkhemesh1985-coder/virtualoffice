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
  emp_alex: [-9.5, -6.5],
  emp_morgan: [-5.5, -6.5],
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

export function mount3DOffice(canvas, labelLayer, employees, statusColors, onSelectEmployee) {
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

  // Outer Perimeter & Glass Partitions
  addWall(0, -10.8, 28, 0.25, 2.8, false);
  addWall(-13.8, 0, 0.25, 21.6, 2.8, false);
  addWall(13.8, 0, 0.25, 21.6, 2.8, false);
  addWall(-1.8, -6.5, 0.14, 6.2, 2.4, true);
  addWall(2.8, -6.5, 0.14, 6.2, 2.4, true);
  addWall(0, -3.2, 27.4, 0.14, 2.2, true);
  addWall(0, 1.8, 0.14, 7.6, 2.0, true);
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
    group.position.set(gx, 0, gz + 0.65);

    const colHex = parseInt((emp.avatar_color || "#1d4ed8").replace("#", ""), 16);
    const suitMat = new THREE.MeshStandardMaterial({ color: colHex, roughness: 0.65, metalness: 0.05 });
    const skinMat = new THREE.MeshStandardMaterial({ color: 0xfde0c6, roughness: 0.7 });
    const hairMat = new THREE.MeshStandardMaterial({ color: HAIR_COLORS[idx % HAIR_COLORS.length], roughness: 0.75 });
    const shirtMat = new THREE.MeshStandardMaterial({ color: 0xf8fafc, roughness: 0.6 });
    const tieMat = new THREE.MeshStandardMaterial({ color: TIE_COLORS[idx % TIE_COLORS.length], roughness: 0.5 });
    const eyeMat = new THREE.MeshStandardMaterial({ color: 0x0f172a, roughness: 0.2 });

    // Suit Jacket Torso & Rounded Shoulders/Arms
    const torso = tagClickable(new THREE.Mesh(new THREE.CylinderGeometry(0.27, 0.34, 0.78, 20), suitMat), emp.id);
    torso.position.y = 0.66;
    group.add(torso);

    [-0.29, 0.29].forEach((ax) => {
      const arm = tagClickable(new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.09, 0.56, 12), suitMat), emp.id);
      arm.position.set(ax, 0.64, 0.02);
      group.add(arm);
    });

    // White Shirt V-Collar & Tie (facing -Z toward desk / rotated to face camera cleanly)
    const collar = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.19, 0.14, 16), shirtMat);
    collar.position.set(0, 1.03, 0.03);
    group.add(collar);

    const tie = new THREE.Mesh(new THREE.ConeGeometry(0.065, 0.34, 12), tieMat);
    tie.rotation.x = Math.PI;
    tie.position.set(0, 0.84, 0.26);
    group.add(tie);

    // Head, Ears & Eyes
    const head = tagClickable(new THREE.Mesh(new THREE.SphereGeometry(0.26, 24, 24), skinMat), emp.id);
    head.position.y = 1.34;
    group.add(head);

    [-0.25, 0.25].forEach((ex) => {
      const ear = new THREE.Mesh(new THREE.SphereGeometry(0.065, 12, 12), skinMat);
      ear.position.set(ex, 1.33, 0);
      group.add(ear);
    });

    [-0.085, 0.085].forEach((ex) => {
      const eye = new THREE.Mesh(new THREE.SphereGeometry(0.028, 10, 10), eyeMat);
      eye.position.set(ex, 1.36, 0.235);
      group.add(eye);
    });

    // Sculpted Hair Cap + Female Back Hair
    const hairTop = tagClickable(new THREE.Mesh(new THREE.SphereGeometry(0.275, 20, 16, 0, Math.PI * 2, 0, Math.PI * 0.55), hairMat), emp.id);
    hairTop.position.set(0, 1.37, -0.02);
    hairTop.rotation.x = -0.22;
    group.add(hairTop);

    const bangs = new THREE.Mesh(new THREE.SphereGeometry(0.16, 16, 12), hairMat);
    bangs.scale.set(1.35, 0.55, 0.9);
    bangs.position.set(0.05, 1.54, 0.12);
    group.add(bangs);

    if (FEMALE_IDS.has(emp.id)) {
      const backHair = tagClickable(new THREE.Mesh(new THREE.SphereGeometry(0.22, 16, 16), hairMat), emp.id);
      backHair.scale.set(1.1, 1.35, 0.8);
      backHair.position.set(0, 1.24, -0.15);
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
    labelEntries.push({ el: pin, worldPos: new THREE.Vector3(gx, 1.95, gz + 0.65) });
  });

  // Department 3D Floating Tags
  const deptTags = [
    { text: "EXECUTIVE SUITE", pos: [-7.5, 2.9, -9.2] },
    { text: "CONFERENCE ROOM", pos: [0.5, 2.9, -9.2] },
    { text: "MISSION CONTROL", pos: [7.8, 2.9, -9.2] },
    { text: "INTELLIGENCE & GROWTH", pos: [-7.5, 2.6, -1.6] },
    { text: "CREATIVE STUDIO", pos: [7.5, 2.6, -1.6] },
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

  const animate = () => {
    activeAnimFrame = requestAnimationFrame(animate);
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
    renderer.render(scene, camera);

    for (const item of labelEntries) {
      const p = projectTo2D(item.worldPos, cw, ch);
      item.el.style.display = p.visible ? "inline-flex" : "none";
      item.el.style.left = `${p.x}px`;
      item.el.style.top = `${p.y}px`;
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

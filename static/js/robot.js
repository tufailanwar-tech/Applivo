/* ============================================================
   APPLIVO 3D AI COMPANION — Three.js
   Anime-inspired futuristic female AI companion
   Features: Layered hair, cybernetic headphones, glowing eyes,
             futuristic outfit, natural breathing & mouse tracking.
   ============================================================ */

const COMPANION_THEME = {
  skin: 0xFDE2D0,
  skinShadow: 0xF4CBB5,
  blush: 0xF59E0B,
  hairBase: 0x462816,
  hairMid: 0x784422,
  hairHighlight: 0xD87430,
  darkMetal: 0x1E1E22,
  lightArmor: 0xFFFAF2,
  orangeGlow: 0xE85D24,
  goldGlow: 0xF59E0B,
  eyeAmber: 0xE85D24,
  eyePupil: 0x1A0D06,
  white: 0xFFFFFF,
};

class AplivoRobot {
  constructor(canvasId, opts = {}) {
    this.canvas = document.getElementById(canvasId);
    if (!this.canvas) return;
    this.mouse = { x: 0, y: 0 };
    this.targetMouse = { x: 0, y: 0 };
    this.time = 0;
    this.isFooter = opts.isFooter || false;
    this.hoveredElement = null;
    this.hairStrands = [];
    this.disposed = false;
    this._init();
  }

  _init() {
    const w = this.canvas.clientWidth || 420;
    const h = this.canvas.clientHeight || 420;

    this.scene = new THREE.Scene();

    this.camera = new THREE.PerspectiveCamera(38, w / h, 0.1, 100);
    this.camera.position.set(0, 1.35, 4.8);
    this.camera.lookAt(0, 1.05, 0);

    this.renderer = new THREE.WebGLRenderer({
      canvas: this.canvas,
      alpha: true,
      antialias: true,
      powerPreference: 'high-performance',
    });
    this.renderer.setSize(w, h);
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.15;

    this._buildLights();
    this._buildCharacter();
    this._buildAmbientDust();
    this._bindEvents();
    this._animate();
  }

  _buildLights() {
    // Warm key ambient
    const ambient = new THREE.AmbientLight(0xFFF2E6, 0.75);
    this.scene.add(ambient);

    // Warm main directional key
    const mainLight = new THREE.DirectionalLight(0xFFE5CC, 1.2);
    mainLight.position.set(2.5, 4, 3.5);
    this.scene.add(mainLight);

    // Orange/Gold soft fill light from left
    const fillLight = new THREE.DirectionalLight(0xF59E0B, 0.45);
    fillLight.position.set(-3, 2, 2);
    this.scene.add(fillLight);

    // Signature orange rim light from back-right
    const rimLight = new THREE.PointLight(0xE85D24, 1.2, 8);
    rimLight.position.set(1.5, 2.5, -2);
    this.scene.add(rimLight);

    // Under-chin soft glow
    const chinLight = new THREE.PointLight(0xF59E0B, 0.3, 4);
    chinLight.position.set(0, 0.5, 1.5);
    this.scene.add(chinLight);
  }

  _mat(color, opts = {}) {
    return new THREE.MeshStandardMaterial({
      color,
      roughness: opts.roughness ?? 0.5,
      metalness: opts.metalness ?? 0.05,
      ...opts,
    });
  }

  _glow(color, intensity = 0.8) {
    return new THREE.MeshStandardMaterial({
      color,
      emissive: color,
      emissiveIntensity: intensity,
      roughness: 0.2,
      metalness: 0.1,
    });
  }

  _buildCharacter() {
    this.character = new THREE.Group();
    const T = COMPANION_THEME;

    // Root offset
    this.character.position.y = this.isFooter ? -0.2 : 0;
    this.scene.add(this.character);

    // ==========================================
    // 1. TORSO & SLIM FUTURISTIC OUTFIT
    // ==========================================
    this.torso = new THREE.Group();
    this.torso.position.y = 0.85;

    // Inner tech suit (dark)
    const suitGeo = new THREE.CylinderGeometry(0.24, 0.2, 0.65, 20);
    const suitMesh = new THREE.Mesh(suitGeo, this._mat(T.darkMetal, { roughness: 0.6, metalness: 0.3 }));
    this.torso.add(suitMesh);

    // Outer jacket / corset vest (white/cream)
    const vestGeo = new THREE.CylinderGeometry(0.27, 0.22, 0.45, 20);
    vestGeo.scale(1.05, 1, 0.9);
    const vestMesh = new THREE.Mesh(vestGeo, this._mat(T.lightArmor, { roughness: 0.35, metalness: 0.1 }));
    vestMesh.position.set(0, 0.02, 0.02);
    this.torso.add(vestMesh);

    // Orange collar / chest piping lines
    const stripeGeo = new THREE.BoxGeometry(0.025, 0.38, 0.26);
    const stripeLeft = new THREE.Mesh(stripeGeo, this._glow(T.orangeGlow, 0.9));
    stripeLeft.position.set(-0.14, 0.05, 0.08);
    stripeLeft.rotation.z = -0.15;
    this.torso.add(stripeLeft);

    const stripeRight = new THREE.Mesh(stripeGeo, this._glow(T.orangeGlow, 0.9));
    stripeRight.position.set(0.14, 0.05, 0.08);
    stripeRight.rotation.z = 0.15;
    this.torso.add(stripeRight);

    // Core emblem / AI badge
    const coreGeo = new THREE.CylinderGeometry(0.045, 0.045, 0.02, 16);
    coreGeo.rotateX(Math.PI / 2);
    this.core = new THREE.Mesh(coreGeo, this._glow(T.goldGlow, 1.2));
    this.core.position.set(0, 0.1, 0.15);
    this.torso.add(this.core);

    // Cybernetic belt / waist detail
    const beltGeo = new THREE.CylinderGeometry(0.22, 0.22, 0.05, 20);
    const belt = new THREE.Mesh(beltGeo, this._mat(T.darkMetal, { metalness: 0.7 }));
    belt.position.y = -0.22;
    this.torso.add(belt);

    this.character.add(this.torso);

    // ==========================================
    // 2. SLENDER NECK & CHOKER
    // ==========================================
    const neckGeo = new THREE.CylinderGeometry(0.09, 0.11, 0.22, 16);
    const neck = new THREE.Mesh(neckGeo, this._mat(T.skin));
    neck.position.set(0, 1.18, -0.01);
    this.character.add(neck);

    // Tech choker
    const chokerGeo = new THREE.CylinderGeometry(0.096, 0.096, 0.045, 16);
    const choker = new THREE.Mesh(chokerGeo, this._mat(T.darkMetal, { metalness: 0.8 }));
    choker.position.set(0, 1.16, -0.01);
    this.character.add(choker);

    const chokerNode = new THREE.Mesh(
      new THREE.SphereGeometry(0.018, 12, 12),
      this._glow(T.orangeGlow, 1.0)
    );
    chokerNode.position.set(0, 1.16, 0.09);
    this.character.add(chokerNode);

    // ==========================================
    // 3. HEAD & ANIME FACE
    // ==========================================
    this.head = new THREE.Group();
    this.head.position.set(0, 1.38, 0);

    // Anime Head Sphere (subtly shaped)
    const headGeo = new THREE.SphereGeometry(0.32, 32, 32);
    headGeo.scale(0.92, 1.06, 0.96);
    const headMesh = new THREE.Mesh(headGeo, this._mat(T.skin, { roughness: 0.6 }));
    this.head.add(headMesh);

    // Anime Jaw / Chin contour
    const chinGeo = new THREE.ConeGeometry(0.18, 0.22, 16);
    chinGeo.rotateX(Math.PI);
    chinGeo.scale(0.9, 0.7, 0.8);
    const chin = new THREE.Mesh(chinGeo, this._mat(T.skin, { roughness: 0.6 }));
    chin.position.set(0, -0.16, 0.08);
    this.head.add(chin);

    // Soft Cheek Blush
    const blushMat = new THREE.MeshBasicMaterial({
      color: 0xF78A62,
      transparent: true,
      opacity: 0.35,
    });
    const blushGeo = new THREE.CircleGeometry(0.05, 16);
    const blushL = new THREE.Mesh(blushGeo, blushMat);
    blushL.position.set(-0.16, -0.06, 0.28);
    blushL.rotation.y = -0.3;
    this.head.add(blushL);

    const blushR = new THREE.Mesh(blushGeo, blushMat);
    blushR.position.set(0.16, -0.06, 0.28);
    blushR.rotation.y = 0.3;
    this.head.add(blushR);

    // --- ANIME EYES ---
    this._buildAnimeEyes();

    // Delicate nose and mouth
    const nose = new THREE.Mesh(
      new THREE.ConeGeometry(0.012, 0.03, 8),
      this._mat(T.skinShadow)
    );
    nose.position.set(0, -0.02, 0.32);
    nose.rotation.x = 0.4;
    this.head.add(nose);

    const mouth = new THREE.Mesh(
      new THREE.BoxGeometry(0.04, 0.008, 0.01),
      this._mat(0xC8624E)
    );
    mouth.position.set(0, -0.1, 0.29);
    this.head.add(mouth);

    // ==========================================
    // 4. LAYERED ANIME HAIR (Short Brown/Orange)
    // ==========================================
    this._buildAnimeHair();

    // ==========================================
    // 5. FUTURISTIC HEADPHONES / TECH EARWEAR
    // ==========================================
    this._buildHeadphones();

    this.character.add(this.head);

    // ==========================================
    // 6. DELICATE CYBERNETIC ARMS & SHOULDERS
    // ==========================================
    this._buildArms();
  }

  _buildAnimeEyes() {
    const T = COMPANION_THEME;

    // Eye sockets container
    this.eyeL = new THREE.Group();
    this.eyeR = new THREE.Group();

    // White Sclera
    const scleraGeo = new THREE.SphereGeometry(0.07, 16, 16);
    scleraGeo.scale(0.85, 1.2, 0.3);
    const scleraMat = this._mat(T.white, { roughness: 0.2 });

    const scleraL = new THREE.Mesh(scleraGeo, scleraMat);
    scleraL.position.set(-0.11, 0.04, 0.27);
    scleraL.rotation.y = -0.2;
    this.eyeL.add(scleraL);

    const scleraR = new THREE.Mesh(scleraGeo, scleraMat);
    scleraR.position.set(0.11, 0.04, 0.27);
    scleraR.rotation.y = 0.2;
    this.eyeR.add(scleraR);

    // Amber / Glowing Orange Iris
    const irisGeo = new THREE.CircleGeometry(0.048, 20);
    irisGeo.scale(0.85, 1.15, 1);
    const irisMat = this._glow(T.eyeAmber, 1.1);

    this.irisL = new THREE.Mesh(irisGeo, irisMat);
    this.irisL.position.set(-0.11, 0.04, 0.295);
    this.irisL.rotation.y = -0.2;
    this.eyeL.add(this.irisL);

    this.irisR = new THREE.Mesh(irisGeo, irisMat);
    this.irisR.position.set(0.11, 0.04, 0.295);
    this.irisR.rotation.y = 0.2;
    this.eyeR.add(this.irisR);

    // Dark Pupil
    const pupilGeo = new THREE.CircleGeometry(0.024, 16);
    const pupilMat = new THREE.MeshBasicMaterial({ color: T.eyePupil });

    const pupilL = new THREE.Mesh(pupilGeo, pupilMat);
    pupilL.position.set(-0.11, 0.04, 0.298);
    pupilL.rotation.y = -0.2;
    this.eyeL.add(pupilL);

    const pupilR = new THREE.Mesh(pupilGeo, pupilMat);
    pupilR.position.set(0.11, 0.04, 0.298);
    pupilR.rotation.y = 0.2;
    this.eyeR.add(pupilR);

    // Anime Eye Specular Highlights (Double shine dots)
    const shineMat = new THREE.MeshBasicMaterial({ color: 0xFFFFFF });
    const shineBigGeo = new THREE.CircleGeometry(0.012, 12);
    const shineSmallGeo = new THREE.CircleGeometry(0.007, 12);

    const shineL1 = new THREE.Mesh(shineBigGeo, shineMat);
    shineL1.position.set(-0.12, 0.06, 0.301);
    this.eyeL.add(shineL1);

    const shineL2 = new THREE.Mesh(shineSmallGeo, shineMat);
    shineL2.position.set(-0.098, 0.02, 0.301);
    this.eyeL.add(shineL2);

    const shineR1 = new THREE.Mesh(shineBigGeo, shineMat);
    shineR1.position.set(0.098, 0.06, 0.301);
    this.eyeR.add(shineR1);

    const shineR2 = new THREE.Mesh(shineSmallGeo, shineMat);
    shineR2.position.set(0.12, 0.02, 0.301);
    this.eyeR.add(shineR2);

    // Eyelash line (Dark curved arc)
    const lashGeo = new THREE.BoxGeometry(0.09, 0.012, 0.02);
    const lashMat = new THREE.MeshBasicMaterial({ color: 0x2A150A });

    const lashL = new THREE.Mesh(lashGeo, lashMat);
    lashL.position.set(-0.11, 0.095, 0.29);
    lashL.rotation.z = -0.08;
    this.head.add(lashL);

    const lashR = new THREE.Mesh(lashGeo, lashMat);
    lashR.position.set(0.11, 0.095, 0.29);
    lashR.rotation.z = 0.08;
    this.head.add(lashR);

    this.head.add(this.eyeL);
    this.head.add(this.eyeR);
  }

  _buildAnimeHair() {
    const T = COMPANION_THEME;
    const hairGroup = new THREE.Group();

    // Main Hair Base Shell (Volume)
    const hairBackGeo = new THREE.SphereGeometry(0.35, 24, 24);
    hairBackGeo.scale(1.02, 1.08, 1.06);
    const hairMat = this._mat(T.hairBase, { roughness: 0.45 });
    const hairBack = new THREE.Mesh(hairBackGeo, hairMat);
    hairBack.position.set(0, 0.03, -0.05);
    hairGroup.add(hairBack);

    // Layered Anime Bangs / Fringe Locks
    const createStrand = (w, h, d, x, y, z, rx, ry, rz, color = T.hairMid) => {
      const geo = new THREE.ConeGeometry(w, h, 6);
      geo.scale(1, 1, d);
      const mat = this._mat(color, { roughness: 0.4 });
      const mesh = new THREE.Mesh(geo, mat);
      mesh.position.set(x, y, z);
      mesh.rotation.set(rx, ry, rz);
      hairGroup.add(mesh);
      this.hairStrands.push({ mesh, baseRotZ: rz, phase: Math.random() * Math.PI });
      return mesh;
    };

    // Center Bangs
    createStrand(0.06, 0.24, 0.4, -0.02, 0.2, 0.28, Math.PI - 0.2, 0, 0.05, T.hairHighlight);
    createStrand(0.055, 0.22, 0.4, 0.04, 0.21, 0.28, Math.PI - 0.2, 0, -0.08, T.hairMid);
    createStrand(0.05, 0.20, 0.4, -0.08, 0.22, 0.27, Math.PI - 0.25, -0.1, 0.15, T.hairMid);
    createStrand(0.05, 0.20, 0.4, 0.1, 0.22, 0.27, Math.PI - 0.25, 0.1, -0.15, T.hairHighlight);

    // Side Framing Hair Locks (Cheeks)
    createStrand(0.065, 0.38, 0.5, -0.26, 0.04, 0.18, Math.PI - 0.1, 0.3, 0.2, T.hairMid);
    createStrand(0.065, 0.38, 0.5, 0.26, 0.04, 0.18, Math.PI - 0.1, -0.3, -0.2, T.hairHighlight);

    // Top Crown Volume & Tufts
    createStrand(0.07, 0.26, 0.4, -0.14, 0.32, 0.1, 0.3, 0.2, -0.4, T.hairHighlight);
    createStrand(0.07, 0.26, 0.4, 0.14, 0.32, 0.1, 0.3, -0.2, 0.4, T.hairMid);

    // Cute Anime Cowlick / Ahoge on top
    const ahogeGeo = new THREE.TorusGeometry(0.08, 0.014, 8, 16, Math.PI * 0.75);
    const ahoge = new THREE.Mesh(ahogeGeo, this._mat(T.hairHighlight));
    ahoge.position.set(0.02, 0.38, 0.04);
    ahoge.rotation.set(0.2, 0.3, 0.5);
    hairGroup.add(ahoge);

    this.head.add(hairGroup);
  }

  _buildHeadphones() {
    const T = COMPANION_THEME;
    const phoneGroup = new THREE.Group();

    // Headband Arc
    const bandGeo = new THREE.TorusGeometry(0.35, 0.02, 12, 24, Math.PI);
    const bandMat = this._mat(T.darkMetal, { metalness: 0.8, roughness: 0.2 });
    const band = new THREE.Mesh(bandGeo, bandMat);
    band.position.set(0, 0.08, 0.02);
    band.rotation.x = Math.PI / 2 + 0.15;
    phoneGroup.add(band);

    // Ear Cups (Left & Right)
    const createEarUnit = (isRight) => {
      const earUnit = new THREE.Group();
      const side = isRight ? 1 : -1;

      // Outer metallic cup
      const cupGeo = new THREE.CylinderGeometry(0.09, 0.09, 0.05, 24);
      cupGeo.rotateZ(Math.PI / 2);
      const cup = new THREE.Mesh(cupGeo, this._mat(T.darkMetal, { metalness: 0.8 }));
      earUnit.add(cup);

      // Glowing Orange LED Ring
      const ringGeo = new THREE.TorusGeometry(0.07, 0.01, 16, 24);
      ringGeo.rotateY(Math.PI / 2);
      const ring = new THREE.Mesh(ringGeo, this._glow(T.orangeGlow, 1.4));
      ring.position.x = side * 0.025;
      earUnit.add(ring);

      // Glowing Gold Center Node
      const nodeGeo = new THREE.SphereGeometry(0.025, 16, 16);
      const node = new THREE.Mesh(nodeGeo, this._glow(T.goldGlow, 1.6));
      node.position.x = side * 0.03;
      earUnit.add(node);

      // Cybernetic Antenna / Fin
      const finGeo = new THREE.ConeGeometry(0.02, 0.16, 8);
      finGeo.rotateZ(side * -0.6);
      finGeo.rotateX(-0.4);
      const fin = new THREE.Mesh(finGeo, this._mat(T.darkMetal, { metalness: 0.9 }));
      fin.position.set(side * 0.04, 0.06, -0.05);
      earUnit.add(fin);

      earUnit.position.set(side * 0.32, 0.04, 0.04);
      return earUnit;
    };

    phoneGroup.add(createEarUnit(false));
    phoneGroup.add(createEarUnit(true));

    this.head.add(phoneGroup);
  }

  _buildArms() {
    const T = COMPANION_THEME;

    // Shoulders
    const createArm = (isRight) => {
      const armGroup = new THREE.Group();
      const side = isRight ? 1 : -1;

      // Shoulder pad
      const shoulderGeo = new THREE.SphereGeometry(0.09, 16, 16);
      shoulderGeo.scale(1, 1.2, 1);
      const shoulder = new THREE.Mesh(shoulderGeo, this._mat(T.lightArmor));
      armGroup.add(shoulder);

      // Upper arm
      const upperArmGeo = new THREE.CylinderGeometry(0.05, 0.045, 0.28, 16);
      const upperArm = new THREE.Mesh(upperArmGeo, this._mat(T.darkMetal));
      upperArm.position.set(0, -0.16, 0);
      armGroup.add(upperArm);

      // Forearm & Cybernetic Plate
      const foreGeo = new THREE.CylinderGeometry(0.045, 0.035, 0.26, 16);
      const foreArm = new THREE.Mesh(foreGeo, this._mat(T.lightArmor));
      foreArm.position.set(0, -0.38, 0.08);
      foreArm.rotation.x = -0.6;
      armGroup.add(foreArm);

      // Delicate Hand
      const handGeo = new THREE.SphereGeometry(0.035, 12, 12);
      handGeo.scale(0.8, 1.4, 0.7);
      const hand = new THREE.Mesh(handGeo, this._mat(T.skin));
      hand.position.set(0, -0.52, 0.2);
      armGroup.add(hand);

      armGroup.position.set(side * 0.34, 0.98, 0);
      armGroup.rotation.z = side * -0.12;
      return armGroup;
    };

    this.armL = createArm(false);
    this.armR = createArm(true);
    this.character.add(this.armL);
    this.character.add(this.armR);
  }

  _buildAmbientDust() {
    const count = 35;
    const geo = new THREE.BufferGeometry();
    const positions = new Float32Array(count * 3);

    for (let i = 0; i < count; i++) {
      positions[i * 3] = (Math.random() - 0.5) * 4;
      positions[i * 3 + 1] = Math.random() * 3;
      positions[i * 3 + 2] = (Math.random() - 0.5) * 3;
    }
    geo.setAttribute('position', new THREE.BufferAttribute(positions, 3));

    const mat = new THREE.PointsMaterial({
      color: COMPANION_THEME.goldGlow,
      size: 0.035,
      transparent: true,
      opacity: 0.5,
      sizeAttenuation: true,
    });

    this.dustSystem = new THREE.Points(geo, mat);
    this.scene.add(this.dustSystem);
  }

  _bindEvents() {
    const onMove = (e) => {
      const rect = this.canvas.getBoundingClientRect();
      this.targetMouse.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
      this.targetMouse.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
    };
    window.addEventListener('mousemove', onMove, { passive: true });
    this._cleanup = [() => window.removeEventListener('mousemove', onMove)];

    const onResize = () => {
      if (this.disposed) return;
      const w = this.canvas.clientWidth;
      const h = this.canvas.clientHeight;
      this.camera.aspect = w / h;
      this.camera.updateProjectionMatrix();
      this.renderer.setSize(w, h);
    };
    window.addEventListener('resize', onResize, { passive: true });
    this._cleanup.push(() => window.removeEventListener('resize', onResize));
  }

  setHover(type) {
    this.hoveredElement = type;
  }

  _animate() {
    if (this.disposed) return;
    requestAnimationFrame(() => this._animate());
    this.time += 0.016;

    // Smooth cursor interpolation
    this.mouse.x += (this.targetMouse.x - this.mouse.x) * 0.05;
    this.mouse.y += (this.targetMouse.y - this.mouse.y) * 0.05;

    const t = this.time;
    const mx = this.mouse.x;
    const my = this.mouse.y;

    // --- Natural Breathing Cycle ---
    const breath = Math.sin(t * 1.6) * 0.012;
    this.torso.scale.set(1 + breath * 0.5, 1 + breath, 1 + breath * 0.5);
    this.character.position.y = (this.isFooter ? -0.2 : 0) + Math.sin(t * 1.1) * 0.025;

    // --- Head Motion Tracking ---
    this.head.rotation.y = mx * 0.32;
    this.head.rotation.x = -my * 0.15;
    this.head.rotation.z = -mx * 0.05;

    // --- Eye Tracking ---
    if (this.irisL && this.irisR) {
      const eyeDx = mx * 0.012;
      const eyeDy = my * 0.01;
      this.irisL.position.x = -0.11 + eyeDx;
      this.irisL.position.y = 0.04 + eyeDy;
      this.irisR.position.x = 0.11 + eyeDx;
      this.irisR.position.y = 0.04 + eyeDy;
    }

    // --- Hair Strand Subtle Sway ---
    this.hairStrands.forEach(s => {
      s.mesh.rotation.z = s.baseRotZ + Math.sin(t * 2 + s.phase) * 0.035;
    });

    // --- Core & LED Energy Pulse ---
    if (this.core) {
      this.core.material.emissiveIntensity = 1.0 + Math.sin(t * 3) * 0.35;
    }

    // --- Arm Interactions & Gesture Responses ---
    if (this.hoveredElement === 'launch') {
      this.head.rotation.y = -0.25;
      this.armR.rotation.x = -0.4 + Math.sin(t * 3) * 0.04;
      this.armR.rotation.z = -0.3;
    } else if (this.hoveredElement === 'job-card') {
      this.head.rotation.y = mx * 0.45;
      this.armL.rotation.x = -0.25;
      this.armR.rotation.x = -0.25;
    } else {
      this.armL.rotation.x = Math.sin(t * 1.1) * 0.03;
      this.armR.rotation.x = Math.sin(t * 1.1 + 0.5) * 0.03;
      this.armL.rotation.z = 0.12 + Math.sin(t * 0.8) * 0.02;
      this.armR.rotation.z = -0.12 - Math.sin(t * 0.8) * 0.02;
    }

    // --- Ambient Particle Float ---
    if (this.dustSystem) {
      const pos = this.dustSystem.geometry.attributes.position.array;
      for (let i = 0; i < pos.length; i += 3) {
        pos[i + 1] += 0.0018;
        if (pos[i + 1] > 3) pos[i + 1] = 0;
      }
      this.dustSystem.geometry.attributes.position.needsUpdate = true;
      this.dustSystem.rotation.y = t * 0.02;
    }

    this.renderer.render(this.scene, this.camera);
  }

  dispose() {
    this.disposed = true;
    if (this._cleanup) this._cleanup.forEach(fn => fn());
    this.renderer.dispose();
    this.scene.traverse(obj => {
      if (obj.geometry) obj.geometry.dispose();
      if (obj.material) {
        if (Array.isArray(obj.material)) obj.material.forEach(m => m.dispose());
        else obj.material.dispose();
      }
    });
  }
}

window.AplivoRobot = AplivoRobot;

import * as THREE from 'three';
    import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
    import { MeshSurfaceSampler } from 'three/addons/math/MeshSurfaceSampler.js';

    // Application state constants
    const MODEL_URL = 'https://d8j0ntlcm91z4.cloudfront.net/user_38xzZboKViGWJOttwIXH07lWA1P/hf_20261115_071021_742152ba-5554-4270-9dc5-286bcff36a1a.glb';
    const EXPECTED_BYTES = 1.48 * 1024 * 1024;
    const NUM_DOTS = 66000;

    const pageRoot = document.getElementById('page-root');
    const loaderPanel = document.getElementById('loader-panel');
    const loaderCounter = document.getElementById('loader-counter');
    const loaderLabel = document.getElementById('loader-label');
    const loaderSvg = document.getElementById('loader-svg');

    // Build the 96 SVG Ring circles exactly per specification
    const ringRadius = 92;
    const ringCircles = [];
    for (let i = 0; i < 96; i++) {
      const angle = (i / 96) * (Math.PI * 2) - Math.PI / 2;
      const cx = (ringRadius * Math.cos(angle)).toFixed(2);
      const cy = (ringRadius * Math.sin(angle)).toFixed(2);
      const circle = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
      circle.setAttribute('cx', cx);
      circle.setAttribute('cy', cy);
      circle.setAttribute('r', '1.6');
      circle.setAttribute('data-index', i);
      loaderSvg.appendChild(circle);
      ringCircles.push(circle);
    }

    function updateLoaderProgress(pct) {
      const clamped = Math.max(0, Math.min(1, pct));
      const activeCount = Math.floor(clamped * 96);
      for (let i = 0; i < ringCircles.length; i++) {
        if (i < activeCount) {
          ringCircles[i].setAttribute('data-on', 'true');
          ringCircles[i].setAttribute('r', '2.2');
        } else {
          ringCircles[i].removeAttribute('data-on');
          ringCircles[i].setAttribute('r', '1.6');
        }
      }
      const dispNum = Math.floor(clamped * 100).toString().padStart(3, '0');
      if (loaderCounter) loaderCounter.textContent = dispNum;
    }

    // Modal dialog events
    const infoModal = document.getElementById('info-modal');
    const modalCloseBtn = document.getElementById('modal-close-btn');
    const openSpecBtn = document.getElementById('open-spec-modal');

    function showModal() {
      infoModal.classList.add('open');
      infoModal.setAttribute('aria-hidden', 'false');
    }
    function hideModal() {
      infoModal.classList.remove('open');
      infoModal.setAttribute('aria-hidden', 'true');
    }

    if (openSpecBtn) openSpecBtn.addEventListener('click', showModal);
    if (modalCloseBtn) modalCloseBtn.addEventListener('click', hideModal);
    if (infoModal) {
      infoModal.addEventListener('click', (e) => {
        if (e.target === infoModal) hideModal();
      });
    }

    // Waveform strip canvas simulation
    const waveCanvas = document.getElementById('mini-waveform');
    if (waveCanvas) {
      const ctx = waveCanvas.getContext('2d');
      let waveT = 0;
      function drawWave() {
        const w = waveCanvas.width = waveCanvas.offsetWidth * (window.devicePixelRatio || 1);
        const h = waveCanvas.height = waveCanvas.offsetHeight * (window.devicePixelRatio || 1);
        ctx.clearRect(0, 0, w, h);
        ctx.strokeStyle = '#7fa8a3';
        ctx.lineWidth = 1.7 * (window.devicePixelRatio || 1);
        ctx.beginPath();
        for (let x = 0; x < w; x++) {
          const progress = (x / w) * 12 + waveT;
          const fundamental = Math.sin(progress * 2.8);
          const dicrotic = Math.sin(progress * 5.6) * 0.35;
          const y = (h / 2) + (fundamental + dicrotic) * (h * 0.32);
          if (x === 0) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        }
        ctx.stroke();
        waveT += 0.04;
        requestAnimationFrame(drawWave);
      }
      drawWave();
    }

    // Set up WebGL Scene, Camera, and High-Performance Renderer
    const container = document.getElementById('stage');
    // Clear out any previous canvases
    container.innerHTML = '';

    const dpr = Math.min(window.devicePixelRatio || 1, 2);

    const renderer = new THREE.WebGLRenderer({
      antialias: false,
      powerPreference: 'high-performance',
      alpha: true
    });
    renderer.setPixelRatio(dpr);
    renderer.setSize(window.innerWidth, window.innerHeight);
    renderer.setClearColor(0x0f110d, 1);
    container.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(30, window.innerWidth / window.innerHeight, 0.1, 100);
    const cameraTarget = new THREE.Vector3(0, -0.15, 0);

    let worldRingRadius = 0.5;
    function updateCamera() {
      const aspect = window.innerWidth / window.innerHeight;
      const tan15 = Math.tan(15 * Math.PI / 180);
      const distance = Math.max(2.35 / tan15, 1.7 / (tan15 * aspect));
      camera.position.set(0, -0.15, distance);
      camera.lookAt(cameraTarget);
      camera.updateProjectionMatrix();

      // Exactly matches 92 CSS pixels at bust center
      const unitsPerPixel = (2 * distance * tan15) / window.innerHeight;
      worldRingRadius = 92 * unitsPerPixel;
    }
    updateCamera();

    // Uniforms for the bust points
    const bustUniforms = {
      uTime: { value: 0 },
      uAssemble: { value: 0 },
      uSize: { value: 26.0 * dpr },
      uGlint: { value: -9.0 },
      uShine: { value: 99.0 },
      uHead: { value: new THREE.Vector2(0, 0) },
      uLight: { value: new THREE.Vector3(-1.4, 1.2, 1.6) },
      uRingRadius: { value: worldRingRadius },
      uInk: { value: new THREE.Color('#c9d4b8') }, // moss dots
      uBlue: { value: new THREE.Color('#7fa8a3') }, // sage glint
      uCream: { value: new THREE.Color('#f0e5c8') } // cream highlight
    };

    // Shaders for bust points
    const bustVertexShader = `
      uniform float uTime;
      uniform float uAssemble;
      uniform float uSize;
      uniform float uGlint;
      uniform float uShine;
      uniform vec2 uHead;
      uniform vec3 uLight;
      uniform float uRingRadius;
      uniform vec3 uInk;
      uniform vec3 uBlue;
      uniform vec3 uCream;

      attribute vec3 homePos;
      attribute vec3 normalVec;
      attribute float aRand;
      attribute vec2 aShade; // x: ridge, y: thin
      attribute float aPart; // 1: bust, 2: leaves, 3: frame, 4: lens

      varying vec3 vColor;
      varying float vAlpha;

      mat3 rotY(float angle) {
        float s = sin(angle);
        float c = cos(angle);
        return mat3(c, 0.0, s,  0.0, 1.0, 0.0,  -s, 0.0, c);
      }

      mat3 rotX(float angle) {
        float s = sin(angle);
        float c = cos(angle);
        return mat3(1.0, 0.0, 0.0,  0.0, c, -s,  0.0, s, c);
      }

      void main() {
        float r2 = fract(sin(aRand * 91.7) * 43758.5453);

        // 1. Head turn rotation about pivot (0, -1, 0)
        float headBlend = smoothstep(-1.3, -0.6, homePos.y);
        mat3 rY = rotY(uHead.x * (0.25 + 0.75 * headBlend));
        mat3 rX = rotX(uHead.y * headBlend);
        mat3 rMat = rY * rX;

        vec3 pivot = vec3(0.0, -1.0, 0.0);
        vec3 turnedPos = (homePos - pivot) * rMat + pivot;
        vec3 turnedNorm = normalVec * rMat;

        // 2. Microvascular physiological breathing along normals
        turnedPos += turnedNorm * (sin(uTime * 1.4 + aRand * 60.0) * 0.006);

        // 3. Dynamic Entrance assembly from the 96-dot ring over 2.6s
        float t = clamp((uAssemble - aRand * 0.45) / 0.55, 0.0, 1.0);
        float e = (t < 0.5) ? 4.0 * t * t * t : 1.0 - pow(-2.0 * t + 2.0, 3.0) * 0.5;

        float ringAngle = aRand * 6.28318530718;
        vec3 ringPos = vec3(
          cos(ringAngle) * uRingRadius * (1.0 + (r2 - 0.5) * 0.06),
          sin(ringAngle) * uRingRadius * (1.0 + (r2 - 0.5) * 0.06) - 0.15,
          0.0
        );

        vec3 arcOffset = vec3(
          sin(aRand * 40.0 + uTime * 0.3),
          cos(aRand * 31.0),
          0.9 + r2 * 1.4
        ) * sin(e * 3.14159265) * 0.45;

        vec3 worldPos = mix(ringPos, turnedPos, e) + arcOffset;

        // 4. Biometric light tracking & cursor illumination
        vec3 toLight = uLight - worldPos;
        float distLightSq = dot(toLight, toLight);
        vec3 toLightDir = normalize(toLight);
        float lit = max(dot(turnedNorm, toLightDir), 0.0) / (1.0 + distLightSq * 0.32);

        vec3 keyDir = normalize(vec3(-0.5, 0.6, 0.7));
        float key = max(dot(turnedNorm, keyDir), 0.0);

        vec4 viewPos = modelViewMatrix * vec4(worldPos, 1.0);
        vec3 viewNormal = normalize(mat3(modelViewMatrix) * turnedNorm);
        float facing = viewNormal.z;
        float rim = pow(1.0 - abs(facing), 3.0);

        // 5. Base brightness
        float b = 0.30 + key * 0.22 + lit * 1.5 + rim * 0.14;
        b *= mix(0.55, 1.0, smoothstep(-0.3, 0.25, facing));

        // 6. Depth ridges & fine hair/leaves thinning
        float ridge = aShade.x;
        float thin = aShade.y;
        b *= (ridge > 0.0) ? (1.0 + ridge * 0.7) : (1.0 + ridge * 0.5);
        b += thin * (0.26 + key * 0.3);

        // 7. Part-specific modulation (leaves sprig & visor)
        if (aPart > 1.5 && aPart < 2.5) { b *= 0.90; } // Leaves sprig
        if (aPart > 2.5) { b *= 0.78; } // Visor frame & lens
        if (aPart > 3.5) { b *= 0.70; } // Lens
        b *= (0.7 + r2 * 0.5);

        // 8. Sage glint sweep across visor and leaf sprig every 4.2s
        float glint = 0.0;
        if (aPart > 1.5) {
          glint = smoothstep(0.09, 0.0, abs(homePos.x - uGlint));
          b += glint * 1.25;
        }

        // 9. Diagonal band shine sweep
        float band = turnedPos.y - turnedPos.x * 0.5 - uShine;
        float shine = exp(-band * band * 4.0);
        b += shine * 1.3;

        // Color blending
        vec3 col = uInk;
        col = mix(col, uCream, shine * 0.6);
        if (aPart > 3.5) {
          col = mix(col, uBlue, 0.65); // Visor lens tint
        }
        col = mix(col, uBlue, glint * 0.75);

        vColor = col * b;
        vAlpha = mix(0.75, 1.0, e);

        // Size modulation
        float pSize = uSize * (0.45 + r2 * r2 * 1.3) * (1.0 + shine * 0.6);
        gl_PointSize = max(1.0, pSize / (-viewPos.z));
        gl_Position = projectionMatrix * viewPos;
      }
    `;

    const bustFragmentShader = `
      varying vec3 vColor;
      varying float vAlpha;

      void main() {
        vec2 coord = gl_PointCoord - vec2(0.5);
        float rSq = dot(coord, coord);
        if (rSq > 0.25) discard;

        // Gaussian lens falloff
        float a = exp(-16.0 * rSq) * vAlpha;
        gl_FragColor = vec4(vColor * a, a);
      }
    `;

    // 2. Cursor light shader
    const lightUniforms = {
      uOn: { value: 0.0 },
      uSize: { value: 240.0 * dpr }
    };
    const lightVertexShader = `
      uniform float uOn;
      uniform float uSize;
      varying float vOn;
      void main() {
        vOn = uOn;
        vec4 viewPos = modelViewMatrix * vec4(position, 1.0);
        gl_PointSize = max(2.0, uSize * uOn / (-viewPos.z));
        gl_Position = projectionMatrix * viewPos;
      }
    `;
    const lightFragmentShader = `
      varying float vOn;
      void main() {
        vec2 coord = gl_PointCoord - vec2(0.5);
        float r = length(coord) * 2.0;
        if (r > 1.0) discard;
        float core = smoothstep(0.14, 0.08, r);
        float glow = exp(-4.0 * r) * 0.45 + exp(-12.0 * r) * 0.7;
        float intensity = (core + glow) * vOn;
        gl_FragColor = vec4(vec3(0.94, 0.96, 0.90) * intensity, intensity * 0.85);
      }
    `;

    // 3. Floating ambient dust particles
    const NUM_DUST = 900;
    const dustGeometry = new THREE.BufferGeometry();
    const dustPositions = new Float32Array(NUM_DUST * 3);
    const dustRand = new Float32Array(NUM_DUST);
    for (let i = 0; i < NUM_DUST; i++) {
      dustPositions[i * 3 + 0] = (Math.random() - 0.5) * 18.0;
      dustPositions[i * 3 + 1] = (Math.random() - 0.5) * 12.0;
      dustPositions[i * 3 + 2] = -6.0 + Math.random() * 8.0;
      dustRand[i] = Math.random();
    }
    dustGeometry.setAttribute('position', new THREE.BufferAttribute(dustPositions, 3));
    dustGeometry.setAttribute('aRand', new THREE.BufferAttribute(dustRand, 1));

    const dustUniforms = {
      uTime: { value: 0 },
      uOn: { value: 0.0 },
      uSize: { value: 22.0 * dpr },
      uInk: { value: new THREE.Color('#c9d4b8') }
    };
    const dustVertexShader = `
      uniform float uTime;
      uniform float uOn;
      uniform float uSize;
      uniform vec3 uInk;
      attribute float aRand;
      varying vec3 vColor;
      varying float vAlpha;

      void main() {
        vec3 p = position;
        float speed = 0.03 + aRand * 0.05;
        p.y = mod(p.y + uTime * speed + 6.0, 12.0) - 6.0;
        p.x += sin(uTime * 0.2 + aRand * 40.0) * 0.15;

        vec4 viewPos = modelViewMatrix * vec4(p, 1.0);
        gl_PointSize = max(1.0, uSize * (0.5 + aRand) / (-viewPos.z));
        gl_Position = projectionMatrix * viewPos;

        vColor = uInk;
        vAlpha = (0.1 + aRand * 0.18) * uOn;
      }
    `;
    const dustFragmentShader = `
      varying vec3 vColor;
      varying float vAlpha;
      void main() {
        vec2 coord = gl_PointCoord - vec2(0.5);
        float rSq = dot(coord, coord);
        if (rSq > 0.25) discard;
        float a = exp(-16.0 * rSq) * vAlpha;
        gl_FragColor = vec4(vColor * a, a);
      }
    `;

    const dustMaterial = new THREE.ShaderMaterial({
      vertexShader: dustVertexShader,
      fragmentShader: dustFragmentShader,
      uniforms: dustUniforms,
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending
    });
    const dustPoints = new THREE.Points(dustGeometry, dustMaterial);
    dustPoints.frustumCulled = false;
    scene.add(dustPoints);

    // Glowing Cursor Light Sprite
    const lightGeometry = new THREE.BufferGeometry();
    const lightPos = new Float32Array([-1.4, 1.2, 1.6]);
    lightGeometry.setAttribute('position', new THREE.BufferAttribute(lightPos, 3));
    const lightMaterial = new THREE.ShaderMaterial({
      vertexShader: lightVertexShader,
      fragmentShader: lightFragmentShader,
      uniforms: lightUniforms,
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending
    });
    const lightPoint = new THREE.Points(lightGeometry, lightMaterial);
    lightPoint.frustumCulled = false;
    scene.add(lightPoint);

    // Model streaming & sampling 66,000 dots
    let bustPoints = null;
    let minNonBustX = -0.5, maxNonBustX = 0.5;

    async function loadModelAndGenerateDots() {
      try {
        const response = await fetch(MODEL_URL);
        if (!response.ok) throw new Error('Network response not ok: ' + response.statusText);

        const contentLength = response.headers.get('content-length');
        const total = contentLength ? parseInt(contentLength, 10) : EXPECTED_BYTES;

        const reader = response.body.getReader();
        let received = 0;
        const chunks = [];

        while (true) {
          const { done, value } = await reader.read();
          if (done) break;
          chunks.push(value);
          received += value.length;
          const pct = Math.min(0.99, received / total);
          updateLoaderProgress(pct);
        }

        updateLoaderProgress(1.0);

        // Combine chunks into ArrayBuffer
        const allBytes = new Uint8Array(received);
        let pos = 0;
        for (const chunk of chunks) {
          allBytes.set(chunk, pos);
          pos += chunk.length;
        }

        // Parse GLTF
        const loader = new GLTFLoader();
        loader.parse(allBytes.buffer, '', (gltf) => {
          processGeometry(gltf);
        }, (err) => {
          console.error('GLTF Parse Error:', err);
          showLoadError();
        });
      } catch (err) {
        console.warn('Fallback standard loader:', err);
        const fallbackLoader = new GLTFLoader();
        fallbackLoader.load(MODEL_URL, (gltf) => {
          updateLoaderProgress(1.0);
          processGeometry(gltf);
        }, (xhr) => {
          if (xhr.total) updateLoaderProgress(xhr.loaded / xhr.total);
        }, (err) => {
          console.error(err);
          showLoadError();
        });
      }
    }

    function showLoadError() {
      if (loaderCounter) loaderCounter.textContent = "ERR";
      if (loaderLabel) loaderLabel.textContent = "PLEASE REFRESH";
    }

    function processGeometry(gltf) {
      let targetMesh = null;
      gltf.scene.traverse((child) => {
        if (child.isMesh && !targetMesh) {
          targetMesh = child;
        }
      });

      if (!targetMesh) {
        showLoadError();
        return;
      }

      const geom = targetMesh.geometry.clone();
      targetMesh.updateWorldMatrix(true, false);
      geom.applyMatrix4(targetMesh.matrixWorld);
      if (!geom.attributes.normal) geom.computeVertexNormals();

      const sampler = new MeshSurfaceSampler(new THREE.Mesh(geom)).build();

      // Sample 330,000 candidate points
      const NUM_CANDIDATES = 330000;
      const candidates = [];
      const dummyP = new THREE.Vector3();
      const dummyN = new THREE.Vector3();

      for (let i = 0; i < NUM_CANDIDATES; i++) {
        sampler.sample(dummyP, dummyN);
        candidates.push({
          x: dummyP.x,
          y: dummyP.y,
          z: dummyP.z,
          nx: dummyN.x,
          ny: dummyN.y,
          nz: dummyN.z
        });
      }

      // 1. Leaf candidates (Part 2)
      const leafCandidates = [];
      const nonLeafCandidates = [];

      for (let i = 0; i < candidates.length; i++) {
        const c = candidates[i];
        const distSq = (c.x - 0.02) * (c.x - 0.02) + (c.z + 0.06) * (c.z + 0.06);
        if (c.x > 0.13 && c.y > 0.6 && distSq > 0.035) {
          leafCandidates.push(c);
        } else {
          nonLeafCandidates.push(c);
        }
      }

      // Keep 60% of leaves
      const keepLeafCount = Math.floor(leafCandidates.length * 0.6);
      const chosenLeaves = leafCandidates.slice(0, keepLeafCount);

      // 2. Visor Procedural Dots (Parts 3 and 4)
      const visorDots = generateVisorDots();

      // 3. Decimate remaining bust to reach exactly 66,000 dots
      const targetBustDots = NUM_DOTS - chosenLeaves.length - visorDots.length;
      const chosenBust = decimateCandidates(nonLeafCandidates, targetBustDots);

      const allDots = [];
      for (const vd of visorDots) allDots.push(vd);
      for (const ld of chosenLeaves) {
        allDots.push({
          x: ld.x, y: ld.y, z: ld.z,
          nx: ld.nx, ny: ld.ny, nz: ld.nz,
          part: 2.0
        });
      }
      for (const bd of chosenBust) {
        allDots.push({
          x: bd.x, y: bd.y, z: bd.z,
          nx: bd.nx, ny: bd.ny, nz: bd.nz,
          part: 1.0
        });
      }

      const finalDots = allDots.slice(0, NUM_DOTS);

      // Bounds of non-bust dots
      minNonBustX = 999;
      maxNonBustX = -999;
      for (const d of finalDots) {
        if (d.part > 1.5) {
          const wx = d.x * 2.8;
          if (wx < minNonBustX) minNonBustX = wx;
          if (wx > maxNonBustX) maxNonBustX = wx;
        }
      }
      if (minNonBustX > maxNonBustX) {
        minNonBustX = -0.5;
        maxNonBustX = 0.5;
      }

      // BufferGeometry
      const finalGeom = new THREE.BufferGeometry();
      const posArr = new Float32Array(NUM_DOTS * 3);
      const homeArr = new Float32Array(NUM_DOTS * 3);
      const normArr = new Float32Array(NUM_DOTS * 3);
      const randArr = new Float32Array(NUM_DOTS);
      const shadeArr = new Float32Array(NUM_DOTS * 2);
      const partArr = new Float32Array(NUM_DOTS);

      for (let i = 0; i < NUM_DOTS; i++) {
        const d = finalDots[i];
        const wx = d.x * 2.8;
        const wy = d.y * 2.8 - 0.68;
        const wz = d.z * 2.8;

        homeArr[i * 3 + 0] = wx;
        homeArr[i * 3 + 1] = wy;
        homeArr[i * 3 + 2] = wz;

        posArr[i * 3 + 0] = wx;
        posArr[i * 3 + 1] = wy;
        posArr[i * 3 + 2] = wz;

        normArr[i * 3 + 0] = d.nx;
        normArr[i * 3 + 1] = d.ny;
        normArr[i * 3 + 2] = d.nz;

        randArr[i] = Math.random();
        
        const ridge = Math.sin(d.x * 14.0 + d.y * 18.0) * 0.4;
        const thin = (d.part === 2.0 || d.y > 0.6) ? 0.6 : 0.05;
        shadeArr[i * 2 + 0] = ridge;
        shadeArr[i * 2 + 1] = thin;

        partArr[i] = d.part;
      }

      finalGeom.setAttribute('position', new THREE.BufferAttribute(posArr, 3));
      finalGeom.setAttribute('homePos', new THREE.BufferAttribute(homeArr, 3));
      finalGeom.setAttribute('normalVec', new THREE.BufferAttribute(normArr, 3));
      finalGeom.setAttribute('aRand', new THREE.BufferAttribute(randArr, 1));
      finalGeom.setAttribute('aShade', new THREE.BufferAttribute(shadeArr, 2));
      finalGeom.setAttribute('aPart', new THREE.BufferAttribute(partArr, 1));

      const bustMaterial = new THREE.ShaderMaterial({
        vertexShader: bustVertexShader,
        fragmentShader: bustFragmentShader,
        uniforms: bustUniforms,
        transparent: true,
        depthWrite: false,
        blending: THREE.AdditiveBlending
      });

      bustPoints = new THREE.Points(finalGeom, bustMaterial);
      bustPoints.frustumCulled = false;
      scene.add(bustPoints);

      startAnimationTimeline();
    }

    function generateVisorDots() {
      const visor = [];
      const W = 0.215;

      // 1. Top bar: 950 dots
      for (let i = 0; i < 950; i++) {
        const x = (Math.random() * 2 - 1) * W;
        const xNorm = x / W;
        const yTop = 0.378 - 0.022 * (xNorm * xNorm);
        const y = yTop - Math.pow(Math.random(), 2.0) * 0.016;
        const z = 0.34 - 2.4 * (x * x) + 0.004;
        const norm = new THREE.Vector3(2 * 2.4 * x, 0, 1).normalize();
        visor.push({ x, y, z, nx: norm.x, ny: norm.y, nz: norm.z, part: 3.0 });
      }

      // 2. Lower edge: 380 dots
      for (let i = 0; i < 380; i++) {
        const x = (Math.random() * 2 - 1) * W;
        const xNorm = x / W;
        const notch = 0.032 * Math.exp(-Math.pow(x / 0.034, 2));
        const taper = 0.026 * Math.pow(xNorm, 4);
        const y = 0.282 + notch + taper + (Math.random() - 0.5) * 0.005;
        const z = 0.34 - 2.4 * (x * x) + 0.002;
        const norm = new THREE.Vector3(2 * 2.4 * x, 0, 1).normalize();
        visor.push({ x, y, z, nx: norm.x, ny: norm.y, nz: norm.z, part: 3.0 });
      }

      // 3. Ends: 70 dots each side
      for (let side of [-1, 1]) {
        for (let i = 0; i < 70; i++) {
          const x = side * (W - Math.random() * 0.012);
          const y = 0.28 + Math.random() * (0.378 - 0.28);
          const z = 0.34 - 2.4 * (x * x);
          const norm = new THREE.Vector3(side * 0.7, 0, 0.7).normalize();
          visor.push({ x, y, z, nx: norm.x, ny: norm.y, nz: norm.z, part: 3.0 });
        }
      }

      // 4. Lens dots: 1500 dots
      for (let i = 0; i < 1500; i++) {
        const x = (Math.random() * 2 - 1) * (W * 0.96);
        const xNorm = x / W;
        const yTop = 0.378 - 0.022 * (xNorm * xNorm);
        const notch = 0.032 * Math.exp(-Math.pow(x / 0.034, 2));
        const taper = 0.026 * Math.pow(xNorm, 4);
        const yBottom = 0.282 + notch + taper;
        const y = yBottom + Math.random() * (yTop - yBottom);
        const z = 0.34 - 2.4 * (x * x);
        const norm = new THREE.Vector3(2 * 2.4 * x, 0, 1).normalize();
        visor.push({ x, y, z, nx: norm.x, ny: norm.y, nz: norm.z, part: 4.0 });
      }

      // 5. Arms: 70 per side
      for (let side of [-1, 1]) {
        for (let i = 0; i < 70; i++) {
          const progress = Math.random();
          const x = side * (W + progress * 0.03);
          const z = (0.34 - 2.4 * (W * W)) - progress * 0.15;
          const y = 0.378 - 0.008 + (Math.random() - 0.5) * 0.004;
          const norm = new THREE.Vector3(side, 0, 0);
          visor.push({ x, y, z, nx: norm.x, ny: norm.y, nz: norm.z, part: 3.0 });
        }
      }

      return visor;
    }

    function decimateCandidates(pool, countNeeded) {
      if (pool.length <= countNeeded) return pool;
      const voxelSize = 0.022;
      const voxelMap = new Map();

      for (let i = 0; i < pool.length; i++) {
        const c = pool[i];
        const vx = Math.floor(c.x / voxelSize);
        const vy = Math.floor(c.y / voxelSize);
        const vz = Math.floor(c.z / voxelSize);
        const key = `${vx}_${vy}_${vz}`;
        if (!voxelMap.has(key)) voxelMap.set(key, []);
        voxelMap.get(key).push(c);
      }

      let low = 1, high = 150, bestCap = 150;
      const targetSum = countNeeded * 1.8;
      while (low <= high) {
        const mid = Math.floor((low + high) / 2);
        let sum = 0;
        for (const list of voxelMap.values()) {
          sum += Math.min(list.length, mid);
        }
        if (sum >= targetSum) {
          bestCap = mid;
          high = mid - 1;
        } else {
          low = mid + 1;
        }
      }

      const keptPool = [];
      for (const list of voxelMap.values()) {
        const take = Math.min(list.length, bestCap);
        for (let k = 0; k < take; k++) keptPool.push(list[k]);
      }

      for (let i = keptPool.length - 1; i > 0; i--) {
        const j = Math.floor(Math.random() * (i + 1));
        const temp = keptPool[i];
        keptPool[i] = keptPool[j];
        keptPool[j] = temp;
      }

      return keptPool.slice(0, countNeeded);
    }

    // Interaction & Animation Timeline
    let appStartTime = null;
    let isReadyPhase = false;
    let pointer = { x: 0, y: 0, active: false, lastActiveTime: 0 };
    let headTarget = { x: 0, y: 0 };
    let currentHead = { x: 0, y: 0 };
    let lightTarget = new THREE.Vector3(-1.4, 1.2, 1.6);
    let currentLight = new THREE.Vector3(-1.4, 1.2, 1.6);
    let uLightOnVal = 0.0;
    let uDustOnVal = 0.0;

    function startAnimationTimeline() {
      setTimeout(() => {
        appStartTime = performance.now();
        requestAnimationFrame(renderLoop);
      }, 380);
    }

    // Cursor tracking
    window.addEventListener('pointermove', (e) => {
      pointer.active = true;
      pointer.lastActiveTime = performance.now();
      const ndcX = (e.clientX / window.innerWidth) * 2 - 1;
      const ndcY = -(e.clientY / window.innerHeight) * 2 + 1;
      pointer.x = ndcX;
      pointer.y = ndcY;

      // Project onto plane z = 2.6
      const ray = new THREE.Ray();
      ray.origin.copy(camera.position);
      const ndcVec = new THREE.Vector3(ndcX, ndcY, 0.5).unproject(camera);
      ray.direction.copy(ndcVec.sub(camera.position).normalize());

      const planeZ = 2.6;
      const t = (planeZ - ray.origin.z) / ray.direction.z;
      if (t > 0) {
        lightTarget.set(
          ray.origin.x + ray.direction.x * t,
          ray.origin.y + ray.direction.y * t,
          planeZ
        );
      }

      headTarget.x = 0.5 * ndcX;
      headTarget.y = 0.18 * ndcY;
    });

    window.addEventListener('pointerleave', () => {
      pointer.active = false;
    });

    window.addEventListener('resize', () => {
      renderer.setSize(window.innerWidth, window.innerHeight);
      updateCamera();
      bustUniforms.uRingRadius.value = worldRingRadius;
    });

    let prevTime = null;
    function renderLoop(timestamp) {
      if (!appStartTime) appStartTime = timestamp;
      const t = (timestamp - appStartTime) / 1000.0;
      const dt = prevTime ? Math.min(0.05, (timestamp - prevTime) / 1000.0) : 0.016;
      prevTime = timestamp;

      bustUniforms.uTime.value = t;
      dustUniforms.uTime.value = t;

      // Dynamic assembly entrance over 2.6s
      const uAssemble = Math.min(1.0, t / 2.6);
      bustUniforms.uAssemble.value = uAssemble;

      // Switch to ready state at 55% assembly
      if (uAssemble > 0.55 && !isReadyPhase) {
        isReadyPhase = true;
        pageRoot.setAttribute('data-phase', 'ready');
        if (loaderPanel) {
          loaderPanel.style.opacity = '0';
          setTimeout(() => {
            loaderPanel.style.display = 'none';
          }, 650);
        }
      }

      // Biometric light & dust particle ramp
      const targetLightOn = Math.min(1.0, 1.6 * uAssemble);
      uLightOnVal += (targetLightOn - uLightOnVal) * (1.0 - Math.exp(-dt * 4.0));
      lightUniforms.uOn.value = uLightOnVal;

      uDustOnVal += (1.0 - uDustOnVal) * (1.0 - Math.exp(-dt * 0.8));
      dustUniforms.uOn.value = uDustOnVal;

      // Diagonal band shine sweep from 2.34s to 4.54s
      if (t >= 2.34 && t <= 4.54) {
        const s = (t - 2.34) / 2.2;
        const easeOut = 1.0 - (1.0 - s) * (1.0 - s);
        bustUniforms.uShine.value = 2.8 - easeOut * 7.4;
      } else {
        bustUniforms.uShine.value = 99.0;
      }

      // Sage glint sweep across visor and leaves every 4.2s
      if (t >= 4.6) {
        const glintCycle = (t - 4.6) % 4.2;
        if (glintCycle < 0.9) {
          const gProgress = glintCycle / 0.9;
          bustUniforms.uGlint.value = (minNonBustX - 0.15) + gProgress * ((maxNonBustX + 0.15) - (minNonBustX - 0.15));
        } else {
          bustUniforms.uGlint.value = -9.0;
        }
      }

      // Autonomous gentle orbit when cursor idle for >1.5s
      const timeSincePointer = performance.now() - pointer.lastActiveTime;
      if (!pointer.active || timeSincePointer > 1500) {
        lightTarget.set(
          1.9 * Math.sin(0.45 * t),
          0.5 + 0.8 * Math.cos(0.33 * t),
          2.6
        );
        headTarget.x = 0.35 * Math.sin(0.45 * t);
        headTarget.y = 0.12 * Math.cos(0.33 * t);
      }

      // Smooth interpolation for light & head rotation easing
      currentLight.x += (lightTarget.x - currentLight.x) * (1.0 - Math.exp(-dt * 5.0));
      currentLight.y += (lightTarget.y - currentLight.y) * (1.0 - Math.exp(-dt * 5.0));
      currentLight.z += (lightTarget.z - currentLight.z) * (1.0 - Math.exp(-dt * 5.0));
      bustUniforms.uLight.value.copy(currentLight);

      const lpArr = lightGeometry.attributes.position.array;
      lpArr[0] = currentLight.x;
      lpArr[1] = currentLight.y;
      lpArr[2] = currentLight.z;
      lightGeometry.attributes.position.needsUpdate = true;

      currentHead.x += (headTarget.x - currentHead.x) * (1.0 - Math.exp(-dt * 3.0));
      currentHead.y += (headTarget.y - currentHead.y) * (1.0 - Math.exp(-dt * 3.0));
      bustUniforms.uHead.value.set(currentHead.x, -currentHead.y);

      renderer.render(scene, camera);
      requestAnimationFrame(renderLoop);
    }

    // Launch streaming download and point synthesis
    loadModelAndGenerateDots();
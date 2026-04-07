import * as THREE from 'three';
import { PointerLockControls } from 'three/addons/controls/PointerLockControls.js';
import { Sky } from 'three/addons/objects/Sky.js';

// ─────────────────────────────────────────────
//  CONSTANTS
// ─────────────────────────────────────────────
const GRAVITY       = 28;
const JUMP_FORCE    = 11;
const WALK_SPEED    = 7;
const SPRINT_SPEED  = 14;
const PLAYER_HEIGHT = 1.75;
const WORLD_HALF    = 580;

// Tile Colors matching World Builder
const TILE_COLORS = {
  1: [0.298, 0.600, 0.000], // Grass
  2: [0.500, 0.500, 0.500], // Stone
  3: [0.545, 0.353, 0.169], // Wood
  4: [0.761, 0.698, 0.502], // Sand
  5: [0.000, 0.412, 0.667], // Water
  6: [0.396, 0.263, 0.129], // Dirt
  7: [0.824, 0.843, 0.941], // Snow
  8: [0.235, 0.243, 0.282], // Wall
  9: [0.784, 0.235, 0.000], // Lava
};

// ─────────────────────────────────────────────
//  RENDERER
// ─────────────────────────────────────────────
const canvas = document.getElementById('world-canvas');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 0.6;
renderer.outputColorSpace = THREE.SRGBColorSpace;

// ─────────────────────────────────────────────
//  SCENE + CAMERA
// ─────────────────────────────────────────────
const scene  = new THREE.Scene();
scene.fog    = new THREE.FogExp2(0x88bde0, 0.007);

const camera = new THREE.PerspectiveCamera(
  78, window.innerWidth / window.innerHeight, 0.05, 2000
);
scene.add(camera); // camera added directly – controls will use it

// ─────────────────────────────────────────────
//  POINTER LOCK CONTROLS
// ─────────────────────────────────────────────
const controls = new PointerLockControls(camera, renderer.domElement);

// ─────────────────────────────────────────────
//  UI ELEMENTS
// ─────────────────────────────────────────────
const loadingEl     = document.getElementById('loading-screen');
const loaderBar     = document.getElementById('loader-bar');
const loaderText    = document.getElementById('loader-text');
const startOverlay  = document.getElementById('start-overlay');
const startBtn      = document.getElementById('start-btn');
const crosshair     = document.getElementById('crosshair');
const hud           = document.getElementById('hud');
const hintsEl       = document.getElementById('controls-hint');
const notifEl       = document.getElementById('notification');
const posXEl        = document.getElementById('pos-x');
const posYEl        = document.getElementById('pos-y');
const posZEl        = document.getElementById('pos-z');
const timeEl        = document.getElementById('world-time');
const speedEl       = document.getElementById('speed-val');

function setProgress(pct, msg) {
  loaderBar.style.width = pct + '%';
  if (msg) loaderText.textContent = msg;
}

function showNotif(msg, ms = 2500) {
  notifEl.textContent = msg;
  notifEl.classList.add('show');
  clearTimeout(showNotif._t);
  showNotif._t = setTimeout(() => notifEl.classList.remove('show'), ms);
}

// ─────────────────────────────────────────────
//  NOISE  (hand-rolled, no imports)
// ─────────────────────────────────────────────
function fade(t) { return t * t * t * (t * (t * 6 - 15) + 10); }
function lerp(a, b, t) { return a + t * (b - a); }

const P = new Uint8Array(512);
(function() {
  for (let i = 0; i < 256; i++) P[i] = i;
  for (let i = 255; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [P[i], P[j]] = [P[j], P[i]];
  }
  for (let i = 0; i < 256; i++) P[i + 256] = P[i];
})();

function grad(h, x, z) {
  h &= 3;
  const u = h < 2 ? x : z;
  const v = h < 2 ? z : x;
  return (h & 1 ? -u : u) + (h & 2 ? -v : v);
}

function noise2(x, z) {
  const X = Math.floor(x) & 255, Z = Math.floor(z) & 255;
  x -= Math.floor(x); z -= Math.floor(z);
  const u = fade(x), w = fade(z);
  const a = P[X] + Z, b = P[X + 1] + Z;
  return lerp(
    lerp(grad(P[a],     x,   z  ), grad(P[b],   x-1, z  ), u),
    lerp(grad(P[a + 1], x,   z-1), grad(P[b+1], x-1, z-1), u),
    w
  );
}

function fbm(x, z) {
  let v = 0, amp = 1, freq = 1, max = 0;
  const octaves = [[0.003, 38], [0.01, 12], [0.04, 4], [0.1, 1.5]];
  for (const [f, a] of octaves) {
    v   += noise2(x * f, z * f) * a;
    max += a;
  }
  return v;
}

function getHeight(x, z) {
  let h = fbm(x, z);
  // Flatten near spawn
  const d = Math.sqrt(x * x + z * z) / 100;
  h -= Math.max(0, 1 - d * d * 0.15) * h * 0.72;
  return h;
}

// ─────────────────────────────────────────────
//  LIGHTS
// ─────────────────────────────────────────────
const ambient = new THREE.AmbientLight(0xffffff, 0.5);
scene.add(ambient);

const sun = new THREE.DirectionalLight(0xfff4e0, 2.5);
sun.position.set(100, 200, 100);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
sun.shadow.camera.near   = 0.5;
sun.shadow.camera.far    = 600;
sun.shadow.camera.left   = -200;
sun.shadow.camera.right  = 200;
sun.shadow.camera.top    = 200;
sun.shadow.camera.bottom = -200;
sun.shadow.bias = -0.001;
scene.add(sun);

const hemi = new THREE.HemisphereLight(0x87ceeb, 0x3a7d3a, 0.6);
scene.add(hemi);

// ─────────────────────────────────────────────
//  SKY
// ─────────────────────────────────────────────
const sky = new Sky();
sky.scale.setScalar(10000);
scene.add(sky);

const skyUni = sky.material.uniforms;
skyUni['turbidity'].value = 10;
skyUni['rayleigh'].value  = 2;
skyUni['mieCoefficient'].value   = 0.005;
skyUni['mieDirectionalG'].value  = 0.8;

// Sun sphere visual
const sunMesh = new THREE.Mesh(
  new THREE.SphereGeometry(18, 12, 12),
  new THREE.MeshBasicMaterial({ color: 0xffffcc })
);
scene.add(sunMesh);

// Stars
const starGeo = new THREE.BufferGeometry();
const starArr = [];
for (let i = 0; i < 8000; i++) {
  const th = Math.random() * Math.PI * 2;
  const ph = Math.acos(2 * Math.random() - 1);
  const r  = 900;
  starArr.push(r*Math.sin(ph)*Math.cos(th), r*Math.sin(ph)*Math.sin(th), r*Math.cos(ph));
}
starGeo.setAttribute('position', new THREE.Float32BufferAttribute(starArr, 3));
const stars = new THREE.Points(starGeo, new THREE.PointsMaterial({ color: 0xffffff, size: 1.5, sizeAttenuation: true }));
stars.visible = false;
scene.add(stars);

let dayTime = 0.35;
let manualNight = false;
const DAY_SPEED = 1 / 240; // full cycle every 4 minutes

function applySun() {
  const phi   = THREE.MathUtils.degToRad(90 - (Math.sin(dayTime * Math.PI * 2) * 45));
  const theta = THREE.MathUtils.degToRad(dayTime * 360);
  const dir   = new THREE.Vector3().setFromSphericalCoords(1, phi, theta);
  skyUni['sunPosition'].value.copy(dir);
  sunMesh.position.copy(dir).multiplyScalar(800);

  const elev = Math.sin(dayTime * Math.PI * 2) * 45; // -45..+45
  if (elev > 0) {
    renderer.toneMappingExposure = THREE.MathUtils.mapLinear(elev, 0, 45, 0.1, 0.65);
    ambient.intensity = THREE.MathUtils.mapLinear(elev, 0, 45, 0.1, 0.5);
    sun.intensity     = THREE.MathUtils.mapLinear(elev, 0, 45, 0.2, 2.5);
    scene.fog.color.setHex(0x88bde0);
    sky.visible = true;
  } else {
    renderer.toneMappingExposure = 0.04;
    ambient.intensity = 0.04;
    sun.intensity     = 0;
    scene.fog.color.setHex(0x08081a);
    sky.visible = false;
  }
  stars.visible = elev < -5;
}

applySun();

// ─────────────────────────────────────────────
//  MAP LOADING
// ─────────────────────────────────────────────
let mapData = null;

async function loadMap() {
  try {
    const res = await fetch('maps/default.json');
    if (!res.ok) throw new Error('Map not found');
    mapData = await res.json();
    console.log('[World] Map loaded:', mapData.name);
  } catch (e) {
    console.warn('[World] Falling back to procedural map:', e.message);
  }
}

function getTileAt(x, z) {
  if (!mapData || !mapData.tiles) return null;
  // Map x/z from [-WORLD_HALF, WORLD_HALF] to [0, map_w]
  const col = Math.floor(((x + WORLD_HALF) / (WORLD_HALF * 2)) * mapData.width);
  const row = Math.floor(((z + WORLD_HALF) / (WORLD_HALF * 2)) * mapData.height);
  if (row >= 0 && row < mapData.height && col >= 0 && col < mapData.width) {
    return mapData.tiles[row][col];
  }
  return null;
}

function buildWorld() {
  // ─────────────────────────────────────────────
  //  TERRAIN
  // ─────────────────────────────────────────────
  setProgress(15, 'Sculpting terrain...');

  const TSIZE = 1200;
  const TSEGS = 180;
  const tGeo  = new THREE.PlaneGeometry(TSIZE, TSIZE, TSEGS, TSEGS);
  tGeo.rotateX(-Math.PI / 2);
  const pos = tGeo.attributes.position;
  const colors = [];

  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i), z = pos.getZ(i);
    let h = getHeight(x, z);
    
    const tid = getTileAt(x, z);
    if (tid === 5 || tid === 9) h -= 2.5; // Lower water/lava
    else if (tid === 2 || tid === 7) h += 4.5; // Raise stone/snow

    pos.setY(i, h);

    if (tid && TILE_COLORS[tid]) {
      colors.push(...TILE_COLORS[tid]);
    } else {
      // Procedural fallback colors
      if      (h < -1.5)  colors.push(0.18, 0.42, 0.55);   // water-edge
      else if (h < 2)     colors.push(0.76, 0.70, 0.50);   // sand
      else if (h < 12)    colors.push(0.25, 0.55, 0.20);   // grass
      else if (h < 24)    colors.push(0.35, 0.50, 0.22);   // highland
      else if (h < 34)    colors.push(0.48, 0.44, 0.35);   // rock
      else                colors.push(0.88, 0.88, 0.92);   // snow
    }
  }
  tGeo.setAttribute('color', new THREE.Float32BufferAttribute(colors, 3));
  tGeo.computeVertexNormals();

  const terrain = new THREE.Mesh(
    tGeo,
    new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.92, metalness: 0 })
  );
  terrain.receiveShadow = true;
  scene.add(terrain);

  // ─────────────────────────────────────────────
  //  WATER
  // ─────────────────────────────────────────────
  setProgress(28, 'Filling lakes...');

  const waterMat = new THREE.MeshStandardMaterial({
    color: 0x1a6fa8, transparent: true, opacity: 0.78,
    roughness: 0.08, metalness: 0.15,
    envMapIntensity: 1.0,
  });
  const waterPlane = new THREE.Mesh(
    new THREE.PlaneGeometry(TSIZE * 2.5, TSIZE * 2.5, 1, 1),
    waterMat
  );
  waterPlane.rotation.x = -Math.PI / 2;
  waterPlane.position.y = -1.0;
  scene.add(waterPlane);

  // ─────────────────────────────────────────────
  //  MAP OBJECTS
  // ─────────────────────────────────────────────
  setProgress(42, 'Placing objects...');
  spawnMapObjects();

  // ─────────────────────────────────────────────
  //  GRASS (instanced)
  // ─────────────────────────────────────────────
  setProgress(80, 'Growing grass...');

  const bladeGeo = new THREE.PlaneGeometry(0.14, 0.65);
  bladeGeo.translate(0, 0.325, 0);
  const bladeMat = new THREE.MeshStandardMaterial({ color: 0x4caf50, side: THREE.DoubleSide, roughness: 1 });
  const GRASS    = 12000;
  const grassMesh = new THREE.InstancedMesh(bladeGeo, bladeMat, GRASS);
  const dummy = new THREE.Object3D();
  let gi = 0;
  while (gi < GRASS) {
    const a = Math.random() * Math.PI * 2;
    const r = 4 + Math.random() * WORLD_HALF * 0.8;
    const x = Math.cos(a)*r, z = Math.sin(a)*r;
    const h = getHeight(x, z);
    if (h < 0.5 || h > 16) {
       // if we have map data, check if it's grass
       if (mapData) {
         const tid = getTileAt(x, z);
         if (tid !== 1) continue;
       } else continue;
    }
    dummy.position.set(x, h, z);
    dummy.rotation.y = Math.random() * Math.PI * 2;
    dummy.scale.setScalar(0.7 + Math.random() * 0.8);
    dummy.updateMatrix();
    grassMesh.setMatrixAt(gi++, dummy.matrix);
  }
  grassMesh.instanceMatrix.needsUpdate = true;
  scene.add(grassMesh);

  // ─────────────────────────────────────────────
  //  TORCHES
  // ─────────────────────────────────────────────
  // Only add default torches if no map objects are present
  if (!mapData) {
    setProgress(90, 'Lighting torches...');
    const torches = [[80,-60],[-120,85],[0,0],[55,55],[-55,-30],[35,-85],[-35,90],[100,20]];
    for (const [tx, tz] of torches) {
      addTorch(tx, tz);
    }
  }

  // Finish Loading
  setProgress(100, 'Ready!');
  setTimeout(() => {
    loadingEl.classList.add('hidden');
  }, 500);
}

function addTorch(tx, tz) {
  const th = getHeight(tx, tz);
  const pt = new THREE.PointLight(0xff7200, 3, 28);
  pt.position.set(tx, th + 4, tz);
  scene.add(pt);

  const tg = new THREE.Group();
  tg.add(Object.assign(
    new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.05, 1.6, 6),
      new THREE.MeshStandardMaterial({ color: 0x6b4b2e })),
    { position: new THREE.Vector3(0, 0.8, 0) }
  ));
  const flame = new THREE.Mesh(
    new THREE.ConeGeometry(0.16, 0.45, 6),
    new THREE.MeshStandardMaterial({ color: 0xff6600, emissive: 0xff4400, emissiveIntensity: 4 })
  );
  flame.position.y = 1.8;
  tg.add(flame);
  tg.position.set(tx, th, tz);
  scene.add(tg);
}

// ─────────────────────────────────────────────
//  TREES
// ─────────────────────────────────────────────
setProgress(42, 'Planting trees...');

function makePine(x, z) {
  const h = getHeight(x, z);
  if (h < 1.2 || h > 34) return null;
  const g = new THREE.Group();

  const trH = 2.5 + Math.random() * 2.5;
  g.add(Object.assign(new THREE.Mesh(
    new THREE.CylinderGeometry(0.1, 0.22, trH, 6),
    new THREE.MeshStandardMaterial({ color: 0x5c3d1e, roughness: 0.9 })
  ), { position: { x: 0, y: trH / 2, z: 0 }, castShadow: true }));

  const layers = 3 + Math.floor(Math.random() * 3);
  for (let i = 0; i < layers; i++) {
    const cone = new THREE.Mesh(
      new THREE.ConeGeometry((2.0 - i * 0.3) * (0.9 + Math.random() * 0.3), 1.4 + Math.random() * 0.6, 7),
      new THREE.MeshStandardMaterial({ color: new THREE.Color().setHSL(0.32, 0.6, 0.2 + Math.random() * 0.08), roughness: 0.9 })
    );
    cone.position.y = trH + 0.3 + i * 1.15;
    cone.castShadow = true;
    g.add(cone);
  }
  g.position.set(x, h, z);
  g.rotation.y = Math.random() * Math.PI * 2;
  g.scale.setScalar(0.75 + Math.random() * 0.6);
  return g;
}

function makeOak(x, z) {
  const h = getHeight(x, z);
  if (h < 1.2 || h > 22) return null;
  const g   = new THREE.Group();
  const trH = 2.2 + Math.random() * 2;

  g.add(Object.assign(new THREE.Mesh(
    new THREE.CylinderGeometry(0.1, 0.2, trH, 6),
    new THREE.MeshStandardMaterial({ color: 0x6b4b2e, roughness: 0.9 })
  ), { castShadow: true }));

  const leaves = new THREE.Mesh(
    new THREE.SphereGeometry(1.5 + Math.random() * 0.9, 7, 6),
    new THREE.MeshStandardMaterial({ color: new THREE.Color().setHSL(0.30 + Math.random() * 0.08, 0.6, 0.25 + Math.random() * 0.12), roughness: 0.9 })
  );
  leaves.position.y = trH + 1.3;
  leaves.castShadow = true;
  g.add(leaves);
  g.position.set(x, h, z);
  g.rotation.y = Math.random() * Math.PI * 2;
  g.scale.setScalar(0.8 + Math.random() * 0.6);
  return g;
}

function addTower(x, z) {
  const h   = getHeight(x, z);
  const g   = new THREE.Group();
  const mat = new THREE.MeshStandardMaterial({ color: 0x888880, roughness: 0.95 });

  const wall = new THREE.Mesh(new THREE.CylinderGeometry(3, 3.4, 20, 12), mat);
  wall.position.y = 10; wall.castShadow = wall.receiveShadow = true;
  g.add(wall);

  for (let bt = 0; bt < 12; bt++) {
    const a = (bt / 12) * Math.PI * 2;
    const b = new THREE.Mesh(new THREE.BoxGeometry(0.8, 1.6, 0.8), mat);
    b.position.set(Math.cos(a)*3, 20.5, Math.sin(a)*3); b.castShadow = true;
    g.add(b);
  }
  const roof = new THREE.Mesh(new THREE.ConeGeometry(3.6, 5.5, 12),
    new THREE.MeshStandardMaterial({ color: 0x7b3f0a, roughness: 0.8 }));
  roof.position.y = 23; roof.castShadow = true;
  g.add(roof);

  const ptl = new THREE.PointLight(0xff8c00, 3, 22);
  ptl.position.set(0, 5, 0);
  g.add(ptl);

  g.position.set(x, h, z);
  scene.add(g);
}

function addCabin(x, z) {
  const h = getHeight(x, z);
  if (h < 0.5 || h > 20) return;
  const g = new THREE.Group();

  const body = new THREE.Mesh(new THREE.BoxGeometry(8, 4.5, 6),
    new THREE.MeshStandardMaterial({ color: 0x7b4f2e, roughness: 0.85 }));
  body.position.y = 2.25; body.castShadow = body.receiveShadow = true;
  g.add(body);

  const roof = new THREE.Mesh(new THREE.ConeGeometry(5.8, 3.2, 4),
    new THREE.MeshStandardMaterial({ color: 0x4a280e, roughness: 0.9 }));
  roof.position.y = 5.8; roof.rotation.y = Math.PI/4; roof.castShadow = true;
  g.add(roof);

  const door = new THREE.Mesh(new THREE.BoxGeometry(1.2, 2.2, 0.25),
    new THREE.MeshStandardMaterial({ color: 0x3a1f05, roughness: 0.9 }));
  door.position.set(0, 1.1, 3.1);
  g.add(door);

  const wl = new THREE.PointLight(0xffd070, 2, 18);
  wl.position.set(0, 2, 0);
  g.add(wl);

  g.position.set(x, h, z);
  g.rotation.y = Math.random() * Math.PI * 2;
  scene.add(g);
}

function makeBirch(x, z) {
  const h = getHeight(x, z);
  if (h < 1.2 || h > 28) return null;
  const g = new THREE.Group();
  const trH = 4.5 + Math.random() * 2;
  // White bark trunk
  g.add(Object.assign(new THREE.Mesh(
    new THREE.CylinderGeometry(0.12, 0.18, trH, 6),
    new THREE.MeshStandardMaterial({ color: 0xd8d0c0, roughness: 0.7 })
  ), { position: { x: 0, y: trH / 2, z: 0 }, castShadow: true }));
  // Light green canopy
  const leaves = new THREE.Mesh(
    new THREE.SphereGeometry(1.8 + Math.random() * 0.5, 7, 6),
    new THREE.MeshStandardMaterial({ color: new THREE.Color().setHSL(0.22, 0.5, 0.45), roughness: 0.9 })
  );
  leaves.position.y = trH + 1.2; leaves.castShadow = true;
  g.add(leaves);
  g.position.set(x, h, z);
  g.rotation.y = Math.random() * Math.PI * 2;
  g.scale.setScalar(0.7 + Math.random() * 0.5);
  return g;
}

function makeWillow(x, z) {
  const h = getHeight(x, z);
  if (h < 0.5 || h > 20) return null;
  const g = new THREE.Group();
  const trH = 3.5 + Math.random() * 2;
  g.add(Object.assign(new THREE.Mesh(
    new THREE.CylinderGeometry(0.2, 0.35, trH, 7),
    new THREE.MeshStandardMaterial({ color: 0x5c4a2e, roughness: 0.9 })
  ), { position: { x: 0, y: trH / 2, z: 0 }, castShadow: true }));
  // Wide drooping canopy
  const canopy = new THREE.Mesh(
    new THREE.SphereGeometry(3.0 + Math.random() * 0.8, 8, 6),
    new THREE.MeshStandardMaterial({ color: new THREE.Color().setHSL(0.30, 0.55, 0.30), roughness: 0.95 })
  );
  canopy.position.y = trH + 0.8;
  canopy.scale.set(1, 1.4, 1);
  canopy.castShadow = true;
  g.add(canopy);
  g.position.set(x, h, z);
  g.rotation.y = Math.random() * Math.PI * 2;
  g.scale.setScalar(0.8 + Math.random() * 0.5);
  return g;
}

function makeMaple(x, z) {
  const h = getHeight(x, z);
  if (h < 1.2 || h > 25) return null;
  const g = new THREE.Group();
  const trH = 3.0 + Math.random() * 2;
  g.add(Object.assign(new THREE.Mesh(
    new THREE.CylinderGeometry(0.14, 0.22, trH, 6),
    new THREE.MeshStandardMaterial({ color: 0x6b4226, roughness: 0.85 })
  ), { position: { x: 0, y: trH / 2, z: 0 }, castShadow: true }));
  // Red/orange autumn canopy
  const canopy = new THREE.Mesh(
    new THREE.DodecahedronGeometry(2.0 + Math.random() * 0.6, 1),
    new THREE.MeshStandardMaterial({ color: new THREE.Color().setHSL(0.05 + Math.random()*0.05, 0.7, 0.35), roughness: 0.9 })
  );
  canopy.position.y = trH + 1.5; canopy.castShadow = true;
  g.add(canopy);
  g.position.set(x, h, z);
  g.rotation.y = Math.random() * Math.PI * 2;
  g.scale.setScalar(0.75 + Math.random() * 0.5);
  return g;
}

function makeDeadTree(x, z) {
  const h = getHeight(x, z);
  if (h < 0.5) return null;
  const g = new THREE.Group();
  const trH = 3.0 + Math.random() * 2.5;
  const barkMat = new THREE.MeshStandardMaterial({ color: 0x5a4a3a, roughness: 0.95 });
  g.add(Object.assign(new THREE.Mesh(
    new THREE.CylinderGeometry(0.08, 0.25, trH, 5),
    barkMat
  ), { position: { x: 0, y: trH / 2, z: 0 }, castShadow: true }));
  // Bare branches
  for (let i = 0; i < 3; i++) {
    const br = new THREE.Mesh(
      new THREE.CylinderGeometry(0.03, 0.06, 1.8 + Math.random(), 4),
      barkMat
    );
    br.position.set(0, trH * 0.6 + i * 0.5, 0);
    br.rotation.z = 0.5 + Math.random() * 0.6;
    br.rotation.y = i * 2.1;
    br.castShadow = true;
    g.add(br);
  }
  g.position.set(x, h, z);
  g.rotation.y = Math.random() * Math.PI * 2;
  g.scale.setScalar(0.7 + Math.random() * 0.6);
  return g;
}

function makeBush(x, z) {
  const h = getHeight(x, z);
  if (h < 1.0 || h > 25) return null;
  const g = new THREE.Group();
  // Cluster of small spheres
  for (let i = 0; i < 3; i++) {
    const s = new THREE.Mesh(
      new THREE.SphereGeometry(0.6 + Math.random() * 0.4, 6, 5),
      new THREE.MeshStandardMaterial({ color: new THREE.Color().setHSL(0.28 + Math.random()*0.06, 0.6, 0.22 + Math.random()*0.08), roughness: 0.95 })
    );
    s.position.set((Math.random()-0.5)*0.8, 0.4 + Math.random()*0.3, (Math.random()-0.5)*0.8);
    s.castShadow = true;
    g.add(s);
  }
  g.position.set(x, h, z);
  g.rotation.y = Math.random() * Math.PI * 2;
  g.scale.setScalar(0.8 + Math.random() * 0.4);
  return g;
}

function spawnMapObjects() {
  if (!mapData || !mapData.objects) {
    // Initial random trees fallback
    for (let i = 0; i < 900; i++) {
      const a = Math.random() * Math.PI * 2;
      const r = 25 + Math.random() * WORLD_HALF;
      const x = Math.cos(a) * r, z = Math.sin(a) * r;
      const t = Math.random() > 0.45 ? makePine(x, z) : makeOak(x, z);
      if (t) scene.add(t);
    }
    return;
  }

  mapData.objects.forEach(obj => {
    // Map grid (col, row) to world (x, z)
    const x = ((obj.x / mapData.width) * (WORLD_HALF * 2)) - WORLD_HALF;
    const z = ((obj.y / mapData.height) * (WORLD_HALF * 2)) - WORLD_HALF;
    
    let t = null;
    if (obj.type === 'tree_pine') t = makePine(x, z);
    else if (obj.type === 'tree_oak') t = makeOak(x, z);
    else if (obj.type === 'tree_birch') t = makeBirch(x, z);
    else if (obj.type === 'tree_willow') t = makeWillow(x, z);
    else if (obj.type === 'tree_maple') t = makeMaple(x, z);
    else if (obj.type === 'tree_dead') t = makeDeadTree(x, z);
    else if (obj.type === 'bush') t = makeBush(x, z);
    else if (obj.type === 'rock') {
       const rockGeo = new THREE.DodecahedronGeometry(1.5, 0);
       t = new THREE.Mesh(rockGeo, new THREE.MeshStandardMaterial({ color: 0x777777, roughness: 0.9 }));
       t.position.set(x, getHeight(x, z), z);
       t.castShadow = t.receiveShadow = true;
    } else if (obj.type === 'cabin') {
       addCabin(x, z);
    } else if (obj.type === 'fire') {
       const h = getHeight(x, z);
       const fg = new THREE.Group();
       // Flame cone
       const flame = new THREE.Mesh(
         new THREE.ConeGeometry(0.6, 2.5, 6),
         new THREE.MeshStandardMaterial({ color: 0xff6600, emissive: 0xff4400, emissiveIntensity: 2, transparent: true, opacity: 0.85 })
       );
       flame.position.y = 1.25;
       fg.add(flame);
       // Inner bright core
       const core = new THREE.Mesh(
         new THREE.ConeGeometry(0.3, 1.5, 5),
         new THREE.MeshStandardMaterial({ color: 0xffcc00, emissive: 0xffaa00, emissiveIntensity: 3, transparent: true, opacity: 0.9 })
       );
       core.position.y = 1.0;
       fg.add(core);
       // Warm light
       const fl = new THREE.PointLight(0xff6622, 5, 25);
       fl.position.y = 2;
       fg.add(fl);
       fg.position.set(x, h, z);
       scene.add(fg);
    } else if (obj.type === 'tower') {
       addTower(x, z);
    } else if (obj.type === 'spawn') {
       const h = getHeight(x, z);
       camera.position.set(x, h + PLAYER_HEIGHT, z);
    }
    
    if (t) scene.add(t);
  });
}

// ─────────────────────────────────────────────
//  FLASHLIGHT
// ─────────────────────────────────────────────
const flashlight = new THREE.SpotLight(0xffffff, 0, 80, Math.PI / 9, 0.35, 1.5);
flashlight.target.position.set(0, 0, -1);
camera.add(flashlight);
camera.add(flashlight.target);
let flashOn = false;

// ─────────────────────────────────────────────
//  INPUT
// ─────────────────────────────────────────────
const K = { w:false, a:false, s:false, d:false, space:false, shift:false };

window.addEventListener('keydown', e => {
  if (!controls.isLocked) return;
  switch(e.code) {
    case 'KeyW':     K.w     = true; break;
    case 'KeyA':     K.a     = true; break;
    case 'KeyS':     K.s     = true; break;
    case 'KeyD':     K.d     = true; break;
    case 'Space':    K.space = true; e.preventDefault(); break;
    case 'ShiftLeft':case 'ShiftRight': K.shift = true; break;
    case 'KeyF':
      flashOn = !flashOn;
      flashlight.intensity = flashOn ? 80 : 0;
      showNotif(flashOn ? '🔦 Flashlight ON' : '🔦 Flashlight OFF');
      break;
    case 'KeyN':
      manualNight = !manualNight;
      if (manualNight) { dayTime = 0; }
      else             { dayTime = 0.35; }
      applySun();
      showNotif(manualNight ? '🌙 Night' : '☀️ Day');
      break;
  }
});
window.addEventListener('keyup', e => {
  switch(e.code) {
    case 'KeyW':     K.w     = false; break;
    case 'KeyA':     K.a     = false; break;
    case 'KeyS':     K.s     = false; break;
    case 'KeyD':     K.d     = false; break;
    case 'Space':    K.space = false; break;
    case 'ShiftLeft':case 'ShiftRight': K.shift = false; break;
  }
});

// ─────────────────────────────────────────────
//  POINTER LOCK UI
// ─────────────────────────────────────────────
startBtn.addEventListener('click', () => controls.lock());

controls.addEventListener('lock', () => {
  startOverlay.classList.add('hidden');
  crosshair.classList.add('visible');
  hud.classList.add('visible');
  hintsEl.classList.add('visible');
  showNotif('🌍 Welcome!  Hold SHIFT to sprint', 3500);
});

controls.addEventListener('unlock', () => {
  crosshair.classList.remove('visible');
  hud.classList.remove('visible');
  hintsEl.classList.remove('visible');
  startOverlay.classList.remove('hidden');
});

// ─────────────────────────────────────────────
//  PLAYER STATE
// ─────────────────────────────────────────────
// Place player above spawn
camera.position.set(0, getHeight(0, 0) + PLAYER_HEIGHT, 0);

let velY      = 0;
let grounded  = false;
let bobPhase  = 0;

// ─────────────────────────────────────────────
//  RESIZE
// ─────────────────────────────────────────────
window.addEventListener('resize', () => {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
});

// ─────────────────────────────────────────────
//  FINISH LOADING
// ─────────────────────────────────────────────
setProgress(100, 'Ready!');
setTimeout(() => {
  loadingEl.classList.add('hidden');
}, 500);

// ─────────────────────────────────────────────
//  MAIN LOOP
// ─────────────────────────────────────────────
const clock = new THREE.Clock();

function animate() {
  requestAnimationFrame(animate);
  const dt = Math.min(clock.getDelta(), 0.05);

  // Day cycle
  if (!manualNight) {
    dayTime = (dayTime + DAY_SPEED * dt) % 1;
    applySun();
    const elev = Math.sin(dayTime * Math.PI * 2) * 45;
    const hr   = ((dayTime + 0.25) % 1) * 24 | 0;
    timeEl.textContent =
      hr >= 5 && hr < 8  ? 'Dawn'      :
      hr >= 8 && hr < 12 ? 'Morning'   :
      hr >= 12 && hr < 17? 'Afternoon' :
      hr >= 17 && hr < 20? 'Dusk'      : 'Night';
  }

  // Torch flicker
  scene.traverse(obj => {
    if (obj.isPointLight && obj.color.r > 0.9 && obj.color.b < 0.5) {
      obj.intensity = 2.5 + Math.sin(Date.now() * 0.01 * (1 + obj.id * 0.001)) * 0.6;
    }
  });

  // ── MOVEMENT ──
  if (controls.isLocked) {
    const speed = (K.shift ? SPRINT_SPEED : WALK_SPEED);
    let moving = false;

    if (K.w) { controls.moveForward( speed * dt); moving = true; }
    if (K.s) { controls.moveForward(-speed * dt); moving = true; }
    if (K.a) { controls.moveRight(  -speed * dt); moving = true; }
    if (K.d) { controls.moveRight(   speed * dt); moving = true; }

    // Clamp to world boundary
    camera.position.x = THREE.MathUtils.clamp(camera.position.x, -WORLD_HALF, WORLD_HALF);
    camera.position.z = THREE.MathUtils.clamp(camera.position.z, -WORLD_HALF, WORLD_HALF);

    // Gravity
    velY -= GRAVITY * dt;
    camera.position.y += velY * dt;

    const groundY = getHeight(camera.position.x, camera.position.z) + PLAYER_HEIGHT;
    if (camera.position.y <= groundY) {
      camera.position.y = groundY;
      grounded = true;
      velY     = 0;
    } else {
      grounded = false;
    }

    // Jump
    if (K.space && grounded) {
      velY     = JUMP_FORCE;
      grounded = false;
    }

    // Head bob
    if (moving && grounded) {
      bobPhase += (K.shift ? 12 : 7) * dt;
      camera.position.y += Math.sin(bobPhase) * 0.055;
    }

    // HUD
    posXEl.textContent  = camera.position.x.toFixed(1);
    posYEl.textContent  = (camera.position.y - PLAYER_HEIGHT).toFixed(1); // Show ground Y
    posZEl.textContent  = camera.position.z.toFixed(1);
    speedEl.textContent = (moving ? speed : 0).toFixed(0);
  }

  renderer.render(scene, camera);
}

// ─────────────────────────────────────────────
//  INITIALIZATION
// ─────────────────────────────────────────────
async function init() {
  try {
    await loadMap();
    buildWorld();
    animate();
  } catch (err) {
    console.error('[World] Initialization failed:', err);
    // Force hide loader bar at least
    setProgress(100, 'Error: ' + err.message);
    setTimeout(() => loadingEl.classList.add('hidden'), 2000);
  }
}

init();

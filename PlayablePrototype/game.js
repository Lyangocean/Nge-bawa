import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const ENV_GLB_URL = '../Art/Exports/myanmar_schoolyard_env.glb';
const CHAR_GLB_URL = '../Art/Exports/myanmar_student_walk.glb';

// Note Blender (bx, by, bz) -> glTF/Three.js (tx = bx, ty = bz, tz = -by)
function fromBlender(bx, by, bz = 0) {
  return new THREE.Vector3(bx, bz, -by);
}

// ============================================================================
// PROCEDURAL ZERO-ASSET WEBAUDIO SYNTHESIZER
// ============================================================================
class RetroAudio {
  constructor() {
    this.enabled = true;
    this.ctx = null;
  }
  ensure() {
    if (!this.enabled) return null;
    if (!this.ctx) {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (AC) this.ctx = new AC();
    }
    if (this.ctx && this.ctx.state === 'suspended') {
      this.ctx.resume().catch(() => {});
    }
    return this.ctx;
  }
  playBell() {
    const ctx = this.ensure();
    if (!ctx) return;
    const t = ctx.currentTime;
    [520, 780, 1245, 1690].forEach((freq, i) => {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = i % 2 === 0 ? 'triangle' : 'sine';
      osc.frequency.setValueAtTime(freq, t);
      gain.gain.setValueAtTime(0.18 / (i + 1), t);
      gain.gain.exponentialRampToValueAtTime(0.001, t + 1.6);
      osc.connect(gain).connect(ctx.destination);
      osc.start(t);
      osc.stop(t + 1.65);
    });
  }
  playKick() {
    const ctx = this.ensure();
    if (!ctx) return;
    const t = ctx.currentTime;
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = 'sine';
    osc.frequency.setValueAtTime(175, t);
    osc.frequency.exponentialRampToValueAtTime(48, t + 0.14);
    gain.gain.setValueAtTime(0.28, t);
    gain.gain.exponentialRampToValueAtTime(0.001, t + 0.16);
    osc.connect(gain).connect(ctx.destination);
    osc.start(t);
    osc.stop(t + 0.17);
  }
  playWhistleGoal() {
    const ctx = this.ensure();
    if (!ctx) return;
    const t = ctx.currentTime;
    [0, 0.22].forEach((offset, idx) => {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = 'triangle';
      osc.frequency.setValueAtTime(idx === 0 ? 2250 : 2480, t + offset);
      gain.gain.setValueAtTime(0.14, t + offset);
      gain.gain.exponentialRampToValueAtTime(0.001, t + offset + (idx === 0 ? 0.16 : 0.42));
      osc.connect(gain).connect(ctx.destination);
      osc.start(t + offset);
      osc.stop(t + offset + 0.45);
    });
  }
  playChime(success = true) {
    const ctx = this.ensure();
    if (!ctx) return;
    const t = ctx.currentTime;
    const notes = success ? [523.25, 659.25, 783.99, 1046.5] : [330, 261.63];
    notes.forEach((f, idx) => {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = 'sine';
      osc.frequency.setValueAtTime(f, t + idx * 0.08);
      gain.gain.setValueAtTime(0.12, t + idx * 0.08);
      gain.gain.exponentialRampToValueAtTime(0.001, t + idx * 0.08 + 0.28);
      osc.connect(gain).connect(ctx.destination);
      osc.start(t + idx * 0.08);
      osc.stop(t + idx * 0.08 + 0.30);
    });
  }
}

const sfx = new RetroAudio();

// ============================================================================
// STORYBOARD STATE, MISSIONS & HOTSPOTS
// ============================================================================
const QUESTS = [
  { id: 'bell', label: '1. Ring the Lunch Recess Bell (သံချောင်း)', targetId: 'bell' },
  { id: 'goal', label: '2. Score a Goal on the Green Field (ဘောလုံး)', targetId: 'stadium_kickoff' },
  { id: 'gawli', label: '3. Win Banyan Gaw Li Marbles (ဂေါ်လီ)', targetId: 'gawli' },
  { id: 'monezay', label: '4. Snack at Mone Zay Tan Stall (မုန့်ဈေးတန်း)', targetId: 'monezay' },
  { id: 'teashop', label: '5. Shwe Thazin Teashop & Comics (လက်ဖက်ရည်)', targetId: 'teashop' },
];

const state = {
  kyat: 500,
  goals: 0,
  marbles: 0,
  speedBoostTimer: 0,
  completed: new Set(),
  modalOpen: false,
  gameMinutes: 12 * 60 + 30, // 12:30 PM Recess
  toastTimer: 0,
};

// Interactive triggers using exact Blender -> Three.js coordinates
const HOTSPOTS = [
  {
    id: 'bell',
    questId: 'bell',
    pos: fromBlender(3.8, 22.0, 0.53),
    radius: 2.3,
    color: 0xf0b22a,
    prompt: '[E] Ring School Bell (သံချောင်းခေါက်ရန်)',
    onUse: () => triggerSchoolBell(),
  },
  {
    id: 'balcony',
    questId: null,
    pos: fromBlender(0.0, 22.8, 4.19),
    radius: 2.6,
    color: 0x4ca6ff,
    prompt: '[E] Overlook Schoolyard from 2F Balcony',
    onUse: () => showStoryCard(
      'Second-Floor Veranda · ဒုတိယထပ် စင်္ကြံ',
      'Sunlight Over Shwe Thazin Campus',
      'Looking down across the white flagpole, terracotta classroom roofs, emerald green football pitch, and ancient Banyan grove feels like 2004 lunch recess frozen in time. Your schoolmates are already dribbling out on the turf!',
      [{ text: 'Keep Exploring', primary: true, action: closeModal }]
    ),
  },
  {
    id: 'stadium_kickoff',
    questId: 'goal',
    pos: fromBlender(-34.5, 4.2, 0.0),
    radius: 3.2,
    color: 0x39c964,
    prompt: '[Space] Kick Football / [E] Reset Ball to Center',
    onUse: () => {
      resetFootball(true);
      showToast('⚽ Ball spotted at Center Circle! Sprint into it or press SPACE to shoot!');
    },
  },
  {
    id: 'gawli',
    questId: 'gawli',
    pos: fromBlender(25.5, -2.5, 0.0),
    radius: 2.6,
    color: 0x389cff,
    prompt: '[E] Play Gaw Li & Shun Khwet Pauk (ဂေါ်လီကစားရန်)',
    onUse: () => openMarbleMinigame(),
  },
  {
    id: 'shunpauk',
    questId: 'gawli',
    pos: fromBlender(22.5, -7.5, 0.02),
    radius: 2.4,
    color: 0xd94b38,
    prompt: '[E] Play Red-Clay Shun Khwet Pauk (ရွှံ့ခွက်ပေါက်)',
    onUse: () => openMarbleMinigame(true),
  },
  {
    id: 'monezay',
    questId: 'monezay',
    pos: fromBlender(10.8, -10.0, 0.0),
    radius: 2.8,
    color: 0xff8c2b,
    prompt: '[E] Visit Mone Zay Tan Stall (မုန့်ဈေးတန်း)',
    onUse: () => openMoneZayStall(),
  },
  {
    id: 'teashop',
    questId: 'teashop',
    pos: fromBlender(-9.0, -25.2, 0.07),
    radius: 3.0,
    color: 0xd9442c,
    prompt: '[E] Sit at Shwe Thazin Teashop (လက်ဖက်ရည်ဆိုင်)',
    onUse: () => openTeashopDialogue(),
  },
  {
    id: 'comicshop',
    questId: 'teashop',
    pos: fromBlender(5.5, -25.8, 0.07),
    radius: 2.8,
    color: 0x2d7ef0,
    prompt: '[E] Browse Moe Thauk Pan Comic Books (စာအုပ်အငှားဆိုင်)',
    onUse: () => openComicShopDialogue(),
  },
  {
    id: 'bridge',
    questId: null,
    pos: fromBlender(43.5, -21.0, 0.48),
    radius: 3.0,
    color: 0x4cc9f0,
    prompt: '[E] Watch Paper Boats on Stone Bridge (စက္ကူလှေ)',
    onUse: () => {
      sfx.playChime(true);
      showStoryCard(
        'East Creek Bridge · တံတားလေး',
        'Paper Boats Floating Downstream',
        'Three folded notebook paper boats (စက္ကူလှေ) bob gently along the rain-swollen stream outside town. Rainy afternoons never felt lonely with friends beside the parapet.',
        [{ text: 'Nice!', primary: true, action: closeModal }]
      );
    },
  },
];

// District Teleport targets in Three.js space
const TELEPORTS = {
  quad: { pos: fromBlender(-2.2, 13.8, 0.0), yaw: Math.PI },
  balcony: { pos: fromBlender(0.0, 23.0, 4.2), yaw: 0 },
  stadium: { pos: fromBlender(-29.0, 4.2, 0.0), yaw: -Math.PI * 0.5 },
  banyan: { pos: fromBlender(23.5, -0.5, 0.0), yaw: Math.PI * 0.38 },
  teashop: { pos: fromBlender(-4.0, -22.5, 0.0), yaw: -Math.PI * 0.22 },
};

// ============================================================================
// COLLISION VOLUMES IN THREE.JS COORDINATES (minX, maxX, minZ, maxZ, maxY)
// ============================================================================
// Derived cleanly from build_world.py Blender coordinates: tx = bx, tz = -by
const SOLID_BOXES = [
  // Main School ground/upper walls (z in [-32.2, -25.8]) leaving front colonnade veranda [-25.8, -21.5] open!
  { minX: -18.4, maxX: 18.4, minZ: -32.3, maxZ: -25.7, maxY: 9.0 },
  // East Wing classroom closed wall (veranda left open west of x=21.5)
  { minX: 21.6, maxX: 25.8, minZ: -19.2, maxZ: -3.8, maxY: 5.0 },
  // West Annex classroom closed wall (veranda left open east of x=-18.4)
  { minX: -22.7, maxX: -18.4, minZ: -20.2, maxZ: -4.8, maxY: 5.0 },
  // Central Flagpole plinth
  { minX: -1.5, maxX: 1.5, minZ: -13.0, maxZ: -10.0, maxY: 3.0 },
  // Perimeter Gate Pillars & Campus Walls (z in [13.6, 14.4]), Gate gap [-4.7, 4.7] wide open!
  { minX: -48.9, maxX: -3.6, minZ: 13.5, maxZ: 14.6, maxY: 3.5 },
  { minX: 3.6, maxX: 40.9, minZ: 13.5, maxZ: 14.6, maxY: 3.5 },
  // Mone Zay Tan stall counter boxes
  { minX: 7.4, maxX: 10.2, minZ: 10.8, maxZ: 12.2, maxY: 2.5 },
  { minX: 11.4, maxX: 14.2, minZ: 10.8, maxZ: 12.2, maxY: 2.5 },
  // Banyan main trunk
  { minX: 29.7, maxX: 32.3, minZ: -0.3, maxZ: 2.3, maxY: 5.0 },
  // Spectator grandstand bleacher tiers along west edge
  { minX: -55.8, maxX: -51.9, minZ: -15.2, maxZ: 6.8, maxY: 4.5 },
  // Town Street South Buildings (back walls & rooms behind open front awnings)
  { minX: -14.0, maxX: -4.0, minZ: 31.2, maxZ: 34.8, maxY: 7.5 }, // Teashop core
  { minX: 1.4, maxX: 9.7, minZ: 30.8, maxZ: 34.8, maxY: 5.5 },   // ComicShop shelves & back
  { minX: -27.3, maxX: -18.7, minZ: 28.6, maxZ: 35.4, maxY: 7.5 }, // House 0
  { minX: 14.3, maxX: 22.7, minZ: 28.6, maxZ: 35.4, maxY: 7.5 },  // House 1
  { minX: 26.8, maxX: 35.2, minZ: 28.6, maxZ: 35.4, maxY: 7.5 },  // House 2
  // Creek water bounds north & south of bridge (z in [-38, 16.7] and [25.3, 42])
  { minX: 40.1, maxX: 46.9, minZ: -45.0, maxZ: 16.7, maxY: 2.0 },
  { minX: 40.1, maxX: 46.9, minZ: 25.3, maxZ: 45.0, maxY: 2.0 },
];

// ============================================================================
// THREE.JS SETUP (Style 4: Sun-Baked Tactile 3D Feature Film)
// ============================================================================
const canvas = document.getElementById('game-canvas');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.04;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;

const scene = new THREE.Scene();
scene.fog = new THREE.FogExp2(0xf2d9b3, 0.0022);

const camera = new THREE.PerspectiveCamera(52, window.innerWidth / window.innerHeight, 0.15, 290);

// Warm-horizon sunlit tropical sky dome with drifting cumulus cloud puffs
const skyGeo = new THREE.SphereGeometry(200, 32, 20);
const skyMat = new THREE.ShaderMaterial({
  side: THREE.BackSide,
  depthWrite: false,
  uniforms: {
    uTime: { value: 0.0 },
    horizonColor: { value: new THREE.Color(0xffd29d) },
    midColor: { value: new THREE.Color(0x9bd4f0) },
    zenithColor: { value: new THREE.Color(0x327ae0) },
  },
  vertexShader: `
    varying vec3 vWorldPos;
    void main() {
      vec4 wp = modelMatrix * vec4(position, 1.0);
      vWorldPos = wp.xyz;
      gl_Position = projectionMatrix * viewMatrix * wp;
    }
  `,
  fragmentShader: `
    uniform float uTime;
    uniform vec3 horizonColor;
    uniform vec3 midColor;
    uniform vec3 zenithColor;
    varying vec3 vWorldPos;

    float hash(vec2 p) {
      return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453123);
    }
    float noise(vec2 p) {
      vec2 i = floor(p);
      vec2 f = fract(p);
      vec2 u = f * f * (3.0 - 2.0 * f);
      return mix(
        mix(hash(i + vec2(0.0, 0.0)), hash(i + vec2(1.0, 0.0)), u.x),
        mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), u.x),
        u.y
      );
    }
    float fbm(vec2 p) {
      float v = 0.0;
      float a = 0.5;
      for (int i = 0; i < 4; i++) {
        v += a * noise(p);
        p *= 2.04;
        a *= 0.5;
      }
      return v;
    }

    void main() {
      vec3 dir = normalize(vWorldPos);
      float h = clamp(dir.y, 0.0, 1.0);
      vec3 col = mix(horizonColor, midColor, smoothstep(0.0, 0.18, h));
      col = mix(col, zenithColor, smoothstep(0.18, 0.68, h));

      // Soft sunlit cumulus clouds above horizon
      if (dir.y > 0.04) {
        vec2 uv = dir.xz / (dir.y + 0.18) * 1.45 + vec2(uTime * 0.008, uTime * 0.003);
        float cl = smoothstep(0.50, 0.78, fbm(uv));
        float horizonFade = smoothstep(0.04, 0.24, dir.y);
        vec3 cloudCol = mix(vec3(1.0, 0.91, 0.78), vec3(1.0, 0.98, 0.94), smoothstep(0.10, 0.45, h));
        col = mix(col, cloudCol, cl * horizonFade * 0.72);
      }
      gl_FragColor = vec4(col, 1.0);
    }
  `,
});
scene.add(new THREE.Mesh(skyGeo, skyMat));

// Golden-Hour Sun (~24 deg elevation) + Warm Bounce Hemisphere + Local Teashop/Stall Glows
const hemiLight = new THREE.HemisphereLight(0x98d6ff, 0xa87c52, 1.12);
scene.add(hemiLight);

const sunLight = new THREE.DirectionalLight(0xffdca0, 2.55);
sunLight.position.set(-54, 34, 42);
sunLight.castShadow = true;
sunLight.shadow.mapSize.set(2048, 2048);
sunLight.shadow.camera.near = 10;
sunLight.shadow.camera.far = 175;
sunLight.shadow.camera.left = -65;
sunLight.shadow.camera.right = 65;
sunLight.shadow.camera.top = 65;
sunLight.shadow.camera.bottom = -65;
sunLight.shadow.bias = -0.0005;
sunLight.shadow.normalBias = 0.025;
scene.add(sunLight);

// Practical warm tungsten point lights at Teashop, Comic Shop & Mone Zay Tan
[
  { pos: fromBlender(-9.0, -27.2, 2.7), color: 0xffb34d, intensity: 4.5, dist: 12 },
  { pos: fromBlender(5.5, -27.8, 2.6), color: 0xffbe5c, intensity: 3.2, dist: 10 },
  { pos: fromBlender(10.5, -11.5, 2.1), color: 0xffbf66, intensity: 2.4, dist: 7 },
].forEach((pl) => {
  const pt = new THREE.PointLight(pl.color, pl.intensity, pl.dist, 1.6);
  pt.position.copy(pl.pos);
  scene.add(pt);
});

// Subtle golden-hour sunlit dust motes drifting across the schoolyard
const MOTE_COUNT = 160;
const motePositions = new Float32Array(MOTE_COUNT * 3);
const motePhases = new Float32Array(MOTE_COUNT);
for (let i = 0; i < MOTE_COUNT; i++) {
  motePositions[i * 3] = (Math.random() - 0.5) * 90;
  motePositions[i * 3 + 1] = 0.5 + Math.random() * 5.5;
  motePositions[i * 3 + 2] = (Math.random() - 0.5) * 72;
  motePhases[i] = Math.random() * Math.PI * 2;
}
const moteGeo = new THREE.BufferGeometry();
moteGeo.setAttribute('position', new THREE.BufferAttribute(motePositions, 3));
const moteMat = new THREE.PointsMaterial({
  color: 0xffe4a8,
  size: 0.09,
  transparent: true,
  opacity: 0.58,
  depthWrite: false,
});
const motePoints = new THREE.Points(moteGeo, moteMat);
scene.add(motePoints);

// ============================================================================
// GAME ENTITIES & PHYSICS VARIABLES
// ============================================================================
let playerRoot = new THREE.Group();
let mixer = null;
let idleAction = null;
let walkAction = null;
let activeClip = null;
let playerYaw = Math.PI;
let playerVelY = 0;
let onGround = true;

let footballMesh = null;
const ballVel = new THREE.Vector3(0, 0, 0);
let goalCooldown = 0;

let walkableMeshes = [];
const hotspotMarkers = [];

const camState = {
  yaw: 0.25,
  pitch: 0.34,
  distance: 6.4,
  dragging: false,
  lastX: 0,
  lastY: 0,
};

const keys = new Set();
const touchDirs = { up: false, down: false, left: false, right: false };

const raycaster = new THREE.Raycaster();
const downDir = new THREE.Vector3(0, -1, 0);

// ============================================================================
// HELPER FUNCTIONS
// ============================================================================
function isWalkableMeshName(name) {
  if (!name) return false;
  if (
    name === 'Stadium_Football' ||
    name.includes('Rail') ||
    name.includes('Goal') ||
    name.includes('Roof') ||
    name.startsWith('ExtStair_Sup_')
  ) {
    return false;
  }
  return (
    name.startsWith('OpenWorld_') ||
    name.startsWith('Path_') ||
    name.startsWith('MainSchool_Plinth') ||
    name.startsWith('MainSchool_VerandaFloor') ||
    name.startsWith('MainSchool_Step_') ||
    name === 'Main_2F_Deck' ||
    name.startsWith('ExtStair_') ||
    name.endsWith('_Plinth') ||
    name.endsWith('_Deck') ||
    name === 'Stadium_RedTrackBase' ||
    name === 'Football_GreenTurf' ||
    name.startsWith('Stadium_Grass') ||
    name.startsWith('Stadium_Field') ||
    name.startsWith('TownRoad_') ||
    name.startsWith('TownSidewalk_') ||
    name === 'Town_StoneBridge'
  );
}

function polishMaterial(mat, meshObj = null) {
  if (!mat) return;
  const maxAniso = renderer.capabilities.getMaxAnisotropy();
  if (mat.map) {
    mat.map.anisotropy = maxAniso;
    mat.map.colorSpace = THREE.SRGBColorSpace;
    mat.map.needsUpdate = true;
  }
  if (mat.normalMap) {
    mat.normalMap.anisotropy = maxAniso;
    mat.normalMap.needsUpdate = true;
  }
  if (mat.roughnessMap) {
    mat.roughnessMap.anisotropy = maxAniso;
    mat.roughnessMap.needsUpdate = true;
  }

  // Alpha-cutout foliage sprigs & hanging snack sachets with real dappled shadow casting!
  if (
    mat.name &&
    (mat.name.startsWith('Foliage_Leaf') ||
      mat.name.startsWith('Foliage_Bougainvillea') ||
      mat.name.startsWith('MZT_SnackSachets'))
  ) {
    mat.alphaTest = 0.45;
    mat.transparent = false;
    mat.side = THREE.DoubleSide;
    mat.needsUpdate = true;
    if (meshObj && mat.map && !meshObj.customDepthMaterial) {
      meshObj.customDepthMaterial = new THREE.MeshDepthMaterial({
        depthPacking: THREE.RGBADepthPacking,
        map: mat.map,
        alphaTest: 0.45,
      });
    }
  } else if (mat.name && mat.name.startsWith('CandyJar_Glass')) {
    mat.transparent = true;
    mat.opacity = 0.34;
    mat.roughness = 0.08;
    mat.depthWrite = false;
    mat.needsUpdate = true;
  } else if (mat.name && mat.name.startsWith('Tungsten_Bulb')) {
    mat.color.setHex(0xffe59d);
    mat.emissive.setHex(0xffb844);
    mat.emissiveIntensity = 1.8;
  }
}

function buildHotspotMarkers() {
  HOTSPOTS.forEach((spot) => {
    const group = new THREE.Group();
    group.position.set(spot.pos.x, spot.pos.y + 0.05, spot.pos.z);

    const ringGeo = new THREE.RingGeometry(0.62, 0.86, 28);
    ringGeo.rotateX(-Math.PI / 2);
    const ringMat = new THREE.MeshBasicMaterial({
      color: spot.color,
      transparent: true,
      opacity: 0.72,
      side: THREE.DoubleSide,
    });
    const ring = new THREE.Mesh(ringGeo, ringMat);
    group.add(ring);

    const gemGeo = new THREE.OctahedronGeometry(0.18, 0);
    const gemMat = new THREE.MeshStandardMaterial({
      color: spot.color,
      emissive: spot.color,
      emissiveIntensity: 0.7,
      roughness: 0.25,
    });
    const gem = new THREE.Mesh(gemGeo, gemMat);
    gem.position.y = 1.05;
    group.add(gem);

    scene.add(group);
    hotspotMarkers.push({ spot, group, ring, gem });
  });
}

function createTouchControls() {
  document.querySelectorAll('.dpad-btn[data-dir]').forEach((btn) => {
    const dir = btn.dataset.dir;
    const setOn = () => { touchDirs[dir] = true; };
    const setOff = () => { touchDirs[dir] = false; };
    btn.addEventListener('pointerdown', setOn);
    btn.addEventListener('pointerup', setOff);
    btn.addEventListener('pointerleave', setOff);
    btn.addEventListener('pointercancel', setOff);
  });
  document.getElementById('btn-kick-touch').addEventListener('click', () => handleJumpOrKick());
  document.getElementById('btn-use-touch').addEventListener('click', () => triggerNearestHotspot());
}

// ============================================================================
// UI & STORYBOARD INTERACTIONS
// ============================================================================
const modalEl = document.getElementById('story-modal');
const modalBadge = document.getElementById('modal-badge');
const modalTitle = document.getElementById('modal-title');
const modalBody = document.getElementById('modal-body');
const modalActions = document.getElementById('modal-actions');
const minigameStage = document.getElementById('minigame-stage');
const minigameInstr = document.getElementById('minigame-instructions');
const minigameResult = document.getElementById('minigame-result');
const meterCursor = document.getElementById('meter-cursor');

let minigameRunning = false;
let meterPhase = 0;

function showStoryCard(badge, title, bodyHtml, buttons) {
  state.modalOpen = true;
  minigameStage.style.display = 'none';
  minigameRunning = false;
  modalBadge.textContent = badge;
  modalTitle.textContent = title;
  modalBody.innerHTML = bodyHtml;
  modalActions.innerHTML = '';
  buttons.forEach((b) => {
    const el = document.createElement('button');
    el.type = 'button';
    el.className = b.primary ? 'btn btn-primary' : 'btn';
    el.textContent = b.text;
    el.addEventListener('click', b.action);
    modalActions.appendChild(el);
  });
  modalEl.classList.add('open');
}

function closeModal() {
  state.modalOpen = false;
  minigameRunning = false;
  modalEl.classList.remove('open');
}

function showToast(msg, duration = 3.2) {
  const banner = document.getElementById('toast-banner');
  banner.textContent = msg;
  banner.classList.add('show');
  state.toastTimer = duration;
}

function completeQuest(questId, rewardKyat = 0) {
  const firstTime = !state.completed.has(questId);
  state.completed.add(questId);
  if (firstTime && rewardKyat > 0) state.kyat += rewardKyat;
  updateHudStats();
  if (firstTime && state.completed.size === QUESTS.length) {
    setTimeout(() => {
      sfx.playChime(true);
      showStoryCard(
        'Story Complete! · ကျောင်းသားဘဝ အမှတ်တရ',
        'Shwe Thazin Golden Recess Complete!',
        'You rang the recess bell, scored on the sunlit emerald pitch, tested your aim beneath the ancient Banyan tree, grabbed traditional snacks at Mone Zay Tan, and hung out at Shwe Thazin Teashop & Comics. Free-roam stays wide open — keep kicking goals or exploring!',
        [{ text: 'Continue Free-Roam', primary: true, action: closeModal }]
      );
    }, 650);
  }
}

function triggerSchoolBell() {
  sfx.playBell();
  const isNew = !state.completed.has('bell');
  completeQuest('bell', 100);
  showToast(isNew ? '🔔 CLANG! Lunch Recess Starts! (+100 ကျပ်)' : '🔔 CLANG! The iron bell echoes across the quad!');
}

function openMarbleMinigame(isShunPauk = false) {
  showStoryCard(
    isShunPauk ? 'Red-Clay Game · ရွှံ့ခွက်ပေါက်' : 'Banyan Grove · ဂေါ်လီပစ်',
    isShunPauk ? 'Shun Khwet Pauk Aim Challenge' : 'Gaw Li Marbles Chalk-Ring Shot',
    isShunPauk
      ? 'Press <strong>Strike!</strong> when the golden marker enters the green target zone to burst your wet clay bowl loudest!'
      : 'Line up your favorite glass shooter! Press <strong>Shoot Marble!</strong> inside the green zone to win marbles.',
    [
      { text: 'Strike!', primary: true, action: resolveMinigameShot },
      { text: 'Leave', primary: false, action: closeModal },
    ]
  );
  minigameStage.style.display = 'block';
  minigameInstr.textContent = 'Hit the green center zone!';
  minigameResult.textContent = '';
  minigameRunning = true;
}

function resolveMinigameShot() {
  if (!minigameRunning) {
    minigameRunning = true;
    minigameResult.textContent = '';
    return;
  }
  minigameRunning = false;
  const pct = 50 + Math.sin(meterPhase) * 46;
  const win = pct >= 38 && pct <= 62;
  if (win) {
    sfx.playChime(true);
    state.marbles += 3;
    state.kyat += 150;
    completeQuest('gawli', 0);
    minigameResult.style.color = '#146b32';
    minigameResult.textContent = '✨ Bullseye! Won +3 Marbles (ဂေါ်လီ) & +150 ကျပ်!';
    updateHudStats();
  } else {
    sfx.playChime(false);
    minigameResult.style.color = '#a62e1e';
    minigameResult.textContent = 'Just missed the ring! Click Strike! again to retry!';
  }
}

function openMoneZayStall() {
  showStoryCard(
    'School Gate Stall · မုန့်ဈေးတန်း',
    'Daw Aye’s Recess Snack Cart',
    `Pocket Money: <strong>${state.kyat} ကျပ်</strong><br/>Pick a traditional schoolyard treat to refill your energy and boost sprint speed!`,
    [
      {
        text: '🍨 Mont Let Saung (100 Kyat)',
        primary: true,
        action: () => buySnack('Mont Let Saung (မုန့်လက်ဆောင်း)', 100),
      },
      {
        text: '🥭 Pickled Mango (100 Kyat)',
        primary: false,
        action: () => buySnack('Thayet Chin Thoke (သရက်ချဉ်သုပ်)', 100),
      },
      { text: 'Close', primary: false, action: closeModal },
    ]
  );
}

function buySnack(name, cost) {
  if (state.kyat < cost) {
    sfx.playChime(false);
    showToast('Not enough Kyats! Kick a goal or play marbles to earn more!');
    closeModal();
    return;
  }
  state.kyat -= cost;
  state.speedBoostTimer = 25;
  sfx.playChime(true);
  completeQuest('monezay', 0);
  closeModal();
  showToast(`Delicious ${name}! ⚡ Sprint Energy Boost active for 25s!`);
}

function openTeashopDialogue() {
  sfx.playChime(true);
  const firstVisit = !state.completed.has('teashop');
  completeQuest('teashop', 150);
  showStoryCard(
    'Shwe Thazin Teashop · ရွှေသဇင် လက်ဖက်ရည်ဆိုင်',
    'Uncle Zaw’s Roadside Wooden Teashop',
    'The brass tea kettle hisses gently beside low painted tables. Uncle pours sweet <em>Cho Seint</em> (ချိုစိမ့်) milk tea and hands you crispy samosas while students chatter about afternoon football matches.',
    [{ text: firstVisit ? 'Thanks, Uncle! (+150 Kyat Story Bonus)' : 'Thanks, Uncle!', primary: true, action: closeModal }]
  );
}

function openComicShopDialogue() {
  sfx.playChime(true);
  const firstVisit = !state.completed.has('teashop');
  completeQuest('teashop', 150);
  showStoryCard(
    'Moe Thauk Pan · မိုးသောက်ပန်း စာအုပ်အငှားဆိုင်',
    'Golden-Age Burmese Comic Rental Shop',
    'Rows of brightly illustrated comics fill the shelves at 20 Kyats a day! Next to the ledger desk sits a stack of classic adventure tales waiting for after-school reading.',
    [{ text: firstVisit ? 'Stamp Rental Ledger (+150 Kyat Story Bonus)' : 'Stamp Rental Ledger', primary: true, action: closeModal }]
  );
}

function updateHudStats() {
  document.getElementById('stat-kyat').textContent = `💰 ${state.kyat} ကျပ်`;
  document.getElementById('stat-goals').textContent = `⚽ Goals: ${state.goals}`;
  document.getElementById('stat-marbles').textContent = `🔮 ဂေါ်လီ: ${state.marbles}`;
  document.getElementById('stat-quests').textContent = `📖 Story: ${state.completed.size}/${QUESTS.length}`;

  const qList = document.getElementById('quest-list');
  qList.innerHTML = '';
  let nextFound = false;
  QUESTS.forEach((q) => {
    const li = document.createElement('li');
    const done = state.completed.has(q.id);
    const active = !done && !nextFound;
    if (active) nextFound = true;
    li.className = 'quest-item' + (done ? ' done' : active ? ' active' : '');
    li.textContent = (done ? '✅ ' : active ? '▶ ' : '○ ') + q.label;
    qList.appendChild(li);
  });

  const progText = state.completed.size === QUESTS.length
    ? 'All Complete!'
    : `Task ${Math.min(state.completed.size + 1, QUESTS.length)}/${QUESTS.length}`;
  document.getElementById('story-progress-text').textContent = progText;
}

function updateDistrictBadge() {
  const p = playerRoot.position;
  let title = 'ကျောင်းဝင်းကြီး • School Quadrangle';
  let sub = 'B.E.H.S (1) Shwe Thazin • Main Campus';
  if (p.y > 3.2 && p.z < -18) {
    title = 'ဒုတိယထပ် စင်္ကြံ • 2nd Floor Veranda';
    sub = 'Elevated Colonial Balcony Overlook';
  } else if (p.x < -21 && p.z > -20 && p.z < 14) {
    title = 'မြက်ခင်းစိမ်း ဘောလုံးကွင်း • Football Stadium';
    sub = 'Sprint into the ball or press Space to shoot!';
  } else if (p.x > 13 && p.z > -10 && p.z < 13) {
    title = 'ညောင်ပင်ရိပ် • Banyan Traditional Games Grove';
    sub = 'Htote See Toe, Gaw Li Marbles, Gyin & Shun Pauk';
  } else if (p.z >= 14.2) {
    title = 'မြို့မလမ်း • Teashop & Comic Rental Street';
    sub = 'Shwe Thazin Teashop · Moe Thauk Pan Comics · Stone Bridge';
  }
  document.getElementById('district-title').textContent = title;
  document.getElementById('district-sub').textContent = sub;
}

// ============================================================================
// MINIMAP RENDERER
// ============================================================================
const miniCanvas = document.getElementById('minimap');
const mCtx = miniCanvas.getContext('2d');

// World extent mapped to canvas: x in [-56, 48] (span 104), z in [-38, 40] (span 78)
function worldToMini(wx, wz) {
  const nx = (wx - -56) / 104;
  const nz = (wz - -38) / 78;
  return [nx * miniCanvas.width, nz * miniCanvas.height];
}

function drawMinimap() {
  const w = miniCanvas.width;
  const h = miniCanvas.height;
  mCtx.fillStyle = '#c4a678';
  mCtx.fillRect(0, 0, w, h);

  // Road (Three.js z around +21)
  const [, rTop] = worldToMini(0, 16.9);
  const [, rBot] = worldToMini(0, 25.1);
  mCtx.fillStyle = '#474c54';
  mCtx.fillRect(0, rTop, w, rBot - rTop);

  // Creek (x around 43.5)
  const [cL] = worldToMini(40.1, 0);
  const [cR] = worldToMini(46.9, 0);
  mCtx.fillStyle = '#4688ad';
  mCtx.fillRect(cL, 0, cR - cL, h);

  // Green Football Stadium (Blender cx=-34.5, cy=4.2, w=22, h=29 -> Three x [-45.5,-23.5], z [-18.7,10.3])
  const [fL, fT] = worldToMini(-45.5, -18.7);
  const [fR, fB] = worldToMini(-23.5, 10.3);
  mCtx.fillStyle = '#298c44';
  mCtx.fillRect(fL, fT, fR - fL, fB - fT);
  mCtx.strokeStyle = '#ffffff';
  mCtx.lineWidth = 1;
  mCtx.strokeRect(fL, fT, fR - fL, fB - fT);

  // Main School Building (Blender bx=0, by=27.5 -> Three x [-19,19], z [-33,-22])
  const [sL, sT] = worldToMini(-19, -33);
  const [sR, sB] = worldToMini(19, -22);
  mCtx.fillStyle = '#b4432a';
  mCtx.fillRect(sL, sT, sR - sL, sB - sT);

  // Town Shops south of road
  mCtx.fillStyle = '#754427';
  const [tL, tT] = worldToMini(-14, 28);
  const [tR, tB] = worldToMini(-4, 35);
  mCtx.fillRect(tL, tT, tR - tL, tB - tT);
  const [cmL, cmT] = worldToMini(1, 28);
  const [cmR, cmB] = worldToMini(10, 35);
  mCtx.fillRect(cmL, cmT, cmR - cmL, cmB - cmT);

  // Active Story Objective Gold Star
  const nextQ = QUESTS.find((q) => !state.completed.has(q.id));
  if (nextQ) {
    const spot = HOTSPOTS.find((hs) => hs.id === nextQ.targetId);
    if (spot) {
      const [qx, qy] = worldToMini(spot.pos.x, spot.pos.z);
      mCtx.fillStyle = '#ffd54f';
      mCtx.beginPath();
      mCtx.arc(qx, qy, 4.5, 0, Math.PI * 2);
      mCtx.fill();
      mCtx.strokeStyle = '#63391e';
      mCtx.lineWidth = 1.5;
      mCtx.stroke();
    }
  }

  // Football dot
  if (footballMesh) {
    const bp = new THREE.Vector3();
    footballMesh.getWorldPosition(bp);
    const [bx, by] = worldToMini(bp.x, bp.z);
    mCtx.fillStyle = '#ffffff';
    mCtx.beginPath();
    mCtx.arc(bx, by, 3, 0, Math.PI * 2);
    mCtx.fill();
  }

  // Player directional marker
  const [px, py] = worldToMini(playerRoot.position.x, playerRoot.position.z);
  mCtx.save();
  mCtx.translate(px, py);
  mCtx.rotate(-playerYaw);
  mCtx.fillStyle = '#ff3b30';
  mCtx.beginPath();
  mCtx.moveTo(0, 6);
  mCtx.lineTo(-4.2, -4.5);
  mCtx.lineTo(4.2, -4.5);
  mCtx.closePath();
  mCtx.fill();
  mCtx.strokeStyle = '#ffffff';
  mCtx.lineWidth = 1.2;
  mCtx.stroke();
  mCtx.restore();
}

// ============================================================================
// COLLISION, FOOTBALL PHYSICS & FLOOR RAYCASTING
// ============================================================================
function resolveHorizontalCollisions(pos) {
  pos.x = THREE.MathUtils.clamp(pos.x, -54.5, 46.5);
  pos.z = THREE.MathUtils.clamp(pos.z, -36.5, 38.5);
  const r = 0.34;
  for (const b of SOLID_BOXES) {
    if (pos.y > b.maxY) continue;
    const cx = THREE.MathUtils.clamp(pos.x, b.minX, b.maxX);
    const cz = THREE.MathUtils.clamp(pos.z, b.minZ, b.maxZ);
    const dx = pos.x - cx;
    const dz = pos.z - cz;
    const distSq = dx * dx + dz * dz;
    if (distSq < r * r) {
      if (distSq < 1e-6) {
        // Inside box: push out shortest axis
        const dLeft = Math.abs(pos.x - b.minX);
        const dRight = Math.abs(b.maxX - pos.x);
        const dTop = Math.abs(pos.z - b.minZ);
        const dBot = Math.abs(b.maxZ - pos.z);
        const minD = Math.min(dLeft, dRight, dTop, dBot);
        if (minD === dLeft) pos.x = b.minX - r;
        else if (minD === dRight) pos.x = b.maxX + r;
        else if (minD === dTop) pos.z = b.minZ - r;
        else pos.z = b.maxZ + r;
      } else {
        const dist = Math.sqrt(distSq);
        const push = (r - dist) / dist;
        pos.x += dx * push;
        pos.z += dz * push;
      }
    }
  }
}

function getFloorHeightAt(x, z, currentY) {
  if (walkableMeshes.length === 0) return 0;
  // Cast from waist height (currentY + 1.05m) so player steps up stairs smoothly without hitting 2F slab from below!
  raycaster.set(new THREE.Vector3(x, currentY + 1.05, z), downDir);
  raycaster.far = 25;
  const hits = raycaster.intersectObjects(walkableMeshes, false);
  for (const hit of hits) {
    if (hit.point.y <= currentY + 0.85) {
      return hit.point.y;
    }
  }
  return 0;
}

function resetFootball(zeroVel = false) {
  if (!footballMesh) return;
  const startPos = fromBlender(-34.0, 4.0, 0.20);
  footballMesh.position.copy(startPos);
  if (zeroVel) ballVel.set(0, 0, 0);
}

function updateFootball(dt) {
  if (!footballMesh) return;
  if (goalCooldown > 0) {
    goalCooldown -= dt;
    return;
  }

  // Push ball if player touches it while running
  const dx = footballMesh.position.x - playerRoot.position.x;
  const dz = footballMesh.position.z - playerRoot.position.z;
  const dist = Math.hypot(dx, dz);
  if (dist < 0.65 && playerRoot.position.y < 1.2) {
    const nx = dist > 0.01 ? dx / dist : Math.sin(playerYaw);
    const nz = dist > 0.01 ? dz / dist : Math.cos(playerYaw);
    ballVel.x = nx * 5.2;
    ballVel.z = nz * 5.2;
    sfx.playKick();
  }

  // Integrate & damp ball
  footballMesh.position.x += ballVel.x * dt;
  footballMesh.position.z += ballVel.z * dt;
  const spd = Math.hypot(ballVel.x, ballVel.z);
  if (spd > 0.02) {
    footballMesh.rotation.x += ballVel.z * dt * 3.5;
    footballMesh.rotation.z -= ballVel.x * dt * 3.5;
    const damp = Math.exp(-2.1 * dt);
    ballVel.multiplyScalar(damp);
  } else {
    ballVel.set(0, 0, 0);
  }

  // Goal detection! Stadium pitch: Three.js X in [-45.5,-23.5], Z in [-18.7, +10.3]
  // North goal X in [-36.8, -32.2], Z < -18.7; South goal X in [-36.8, -32.2], Z > +10.3
  const bx = footballMesh.position.x;
  const bz = footballMesh.position.z;
  const inGoalMouthX = bx >= -36.8 && bx <= -32.2;
  if (inGoalMouthX && (bz < -18.75 || bz > 10.35)) {
    state.goals += 1;
    state.kyat += 200;
    goalCooldown = 1.8;
    sfx.playWhistleGoal();
    completeQuest('goal', 0);
    updateHudStats();
    showToast(`⚽ GOAL!! Incredible strike! (Total Goals: ${state.goals}, +200 ကျပ်)`, 3.6);
    setTimeout(() => resetFootball(true), 1400);
    return;
  }

  // Keep ball inside Stadium fence/track bounds [-48, -21] x [-22, 13]
  if (footballMesh.position.x < -48.5) { footballMesh.position.x = -48.5; ballVel.x *= -0.7; }
  if (footballMesh.position.x > -21.5) { footballMesh.position.x = -21.5; ballVel.x *= -0.7; }
  if (footballMesh.position.z < -20.5) { footballMesh.position.z = -20.5; ballVel.z *= -0.7; }
  if (footballMesh.position.z > 12.8) { footballMesh.position.z = 12.8; ballVel.z *= -0.7; }
}

function handleJumpOrKick() {
  if (state.modalOpen) {
    if (minigameRunning) resolveMinigameShot();
    return;
  }
  // Check football kick first if close to ball!
  if (footballMesh) {
    const dx = footballMesh.position.x - playerRoot.position.x;
    const dz = footballMesh.position.z - playerRoot.position.z;
    const d = Math.hypot(dx, dz);
    if (d < 2.2) {
      const fx = Math.sin(playerYaw);
      const fz = Math.cos(playerYaw);
      ballVel.x = fx * 15.5;
      ballVel.z = fz * 15.5;
      sfx.playKick();
      return;
    }
  }
  if (onGround) {
    playerVelY = 6.2;
    onGround = false;
  }
}

function getNearestHotspot() {
  let best = null;
  let bestD = Infinity;
  for (const hs of HOTSPOTS) {
    const d = Math.hypot(playerRoot.position.x - hs.pos.x, playerRoot.position.z - hs.pos.z);
    const dy = Math.abs(playerRoot.position.y - hs.pos.y);
    if (d < hs.radius && dy < 2.2 && d < bestD) {
      best = hs;
      bestD = d;
    }
  }
  return best;
}

function triggerNearestHotspot() {
  if (state.modalOpen) return;
  const hs = getNearestHotspot();
  if (hs) hs.onUse();
}

// ============================================================================
// ASSET LOADING
// ============================================================================
const loader = new GLTFLoader();
const loadBar = document.getElementById('loading-progress');
const loadStatus = document.getElementById('loading-status');

async function loadWorld() {
  loadStatus.textContent = 'Loading Style-4 Pixar Shwe Thazin campus, stadium & town...';
  loadBar.style.width = '30%';
  const envGltf = await loader.loadAsync(ENV_GLB_URL);
  const envRoot = envGltf.scene;
  scene.add(envRoot);

  envRoot.traverse((obj) => {
    if (obj.isMesh) {
      const bigGround = obj.name.startsWith('OpenWorld_') || obj.name.startsWith('TownRoad_');
      obj.castShadow = !bigGround;
      obj.receiveShadow = true;
      if (Array.isArray(obj.material)) obj.material.forEach((m) => polishMaterial(m, obj));
      else polishMaterial(obj.material, obj);

      if (isWalkableMeshName(obj.name)) {
        walkableMeshes.push(obj);
      }
      if (obj.name === 'Stadium_Football') {
        footballMesh = obj;
        // Detach into world root so coordinate frame is crystal clear
        const wp = new THREE.Vector3();
        obj.getWorldPosition(wp);
        scene.attach(obj);
        obj.position.copy(wp);
      }
    }
  });

  loadStatus.textContent = 'Loading Myanmar student rig & walk animations...';
  loadBar.style.width = '75%';
  const charGltf = await loader.loadAsync(CHAR_GLB_URL);
  const charScene = charGltf.scene;
  charScene.traverse((obj) => {
    if (obj.isMesh) {
      if (obj.name === 'Icosphere') {
        obj.visible = false; // Hide Blender custom bone shape helper
        return;
      }
      obj.castShadow = true;
      obj.receiveShadow = true;
      if (Array.isArray(obj.material)) obj.material.forEach((m) => polishMaterial(m, obj));
      else polishMaterial(obj.material, obj);
    }
  });

  playerRoot.add(charScene);
  playerRoot.position.copy(fromBlender(-2.2, 13.8, 0.0));
  playerRoot.rotation.y = playerYaw;
  scene.add(playerRoot);

  mixer = new THREE.AnimationMixer(charScene);
  const idleClip = charGltf.animations.find((c) => c.name.includes('Idle')) || charGltf.animations[0];
  const walkClip = charGltf.animations.find((c) => c.name.includes('Walk')) || charGltf.animations[0];
  if (idleClip) {
    idleAction = mixer.clipAction(idleClip);
    idleAction.play();
    activeClip = idleAction;
  }
  if (walkClip) {
    walkAction = mixer.clipAction(walkClip);
  }

  buildHotspotMarkers();
  createTouchControls();
  updateHudStats();
  loadBar.style.width = '100%';
  setTimeout(() => document.getElementById('loading-screen').classList.add('hidden'), 220);
}

// ============================================================================
// INPUT EVENTS
// ============================================================================
window.addEventListener('keydown', (e) => {
  const code = e.code;
  keys.add(code);
  if (code === 'Space') {
    e.preventDefault();
    handleJumpOrKick();
  } else if (code === 'KeyE') {
    e.preventDefault();
    if (state.modalOpen) closeModal();
    else triggerNearestHotspot();
  } else if (code === 'KeyF') {
    handleJumpOrKick();
  } else if (code === 'Escape' && state.modalOpen) {
    closeModal();
  }
});

window.addEventListener('keyup', (e) => keys.delete(e.code));

canvas.addEventListener('pointerdown', (e) => {
  camState.dragging = true;
  camState.lastX = e.clientX;
  camState.lastY = e.clientY;
});
window.addEventListener('pointerup', () => { camState.dragging = false; });
window.addEventListener('pointermove', (e) => {
  if (!camState.dragging) return;
  const dx = e.clientX - camState.lastX;
  const dy = e.clientY - camState.lastY;
  camState.lastX = e.clientX;
  camState.lastY = e.clientY;
  camState.yaw -= dx * 0.0065;
  camState.pitch = THREE.MathUtils.clamp(camState.pitch + dy * 0.0055, 0.08, 1.05);
});
canvas.addEventListener('wheel', (e) => {
  camState.distance = THREE.MathUtils.clamp(camState.distance + e.deltaY * 0.005, 3.6, 15.5);
}, { passive: true });

document.getElementById('interact-prompt').addEventListener('click', triggerNearestHotspot);

document.getElementById('btn-grain').addEventListener('click', (e) => {
  const ov = document.getElementById('film-overlay');
  ov.classList.toggle('cinema-warm');
  e.target.textContent = ov.classList.contains('cinema-warm') ? '🎬 Lens: Golden' : '🎬 Lens: Clean';
});

document.getElementById('btn-audio').addEventListener('click', (e) => {
  sfx.enabled = !sfx.enabled;
  e.target.textContent = sfx.enabled ? '🔊 Sound: On' : '🔇 Sound: Off';
});

document.getElementById('teleport-select').addEventListener('change', (e) => {
  const dest = TELEPORTS[e.target.value];
  if (dest) {
    playerRoot.position.copy(dest.pos);
    playerYaw = dest.yaw;
    playerVelY = 0;
    onGround = true;
    camState.yaw = dest.yaw + Math.PI;
    sfx.playChime(true);
    updateDistrictBadge();
  }
  e.target.value = '';
});

window.addEventListener('resize', () => {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
});

// ============================================================================
// MAIN GAME LOOP
// ============================================================================
const clock = new THREE.Clock();

function switchAnim(targetAction, timeScale = 1.0) {
  if (!targetAction) return;
  targetAction.timeScale = timeScale;
  if (activeClip === targetAction) return;
  if (activeClip) activeClip.fadeOut(0.16);
  targetAction.reset().fadeIn(0.16).play();
  activeClip = targetAction;
}

function animate() {
  requestAnimationFrame(animate);
  const dt = Math.min(clock.getDelta(), 0.05);

  if (state.toastTimer > 0) {
    state.toastTimer -= dt;
    if (state.toastTimer <= 0) {
      document.getElementById('toast-banner').classList.remove('show');
    }
  }

  if (state.speedBoostTimer > 0) state.speedBoostTimer = Math.max(0, state.speedBoostTimer - dt);

  if (minigameRunning) {
    meterPhase += dt * 4.4;
    const pct = 50 + Math.sin(meterPhase) * 46;
    meterCursor.style.left = `calc(${pct.toFixed(1)}% - 4px)`;
  }

  // Advance gentle storybook clock (1 real sec = 1.5 in-game min, looping 12:30 -> 5:30 PM)
  state.gameMinutes += dt * 0.4;
  if (state.gameMinutes >= 17 * 60 + 30) state.gameMinutes = 12 * 60 + 30;
  const hh24 = Math.floor(state.gameMinutes / 60);
  const mm = Math.floor(state.gameMinutes % 60);
  const hh12 = hh24 > 12 ? hh24 - 12 : hh24;
  document.getElementById('clock-display').textContent = `${hh12}:${String(mm).padStart(2, '0')} PM`;

  // Player Movement
  let moveX = 0;
  let moveZ = 0;
  if (!state.modalOpen) {
    if (keys.has('KeyW') || keys.has('ArrowUp') || touchDirs.up) moveZ -= 1;
    if (keys.has('KeyS') || keys.has('ArrowDown') || touchDirs.down) moveZ += 1;
    if (keys.has('KeyA') || keys.has('ArrowLeft') || touchDirs.left) moveX -= 1;
    if (keys.has('KeyD') || keys.has('ArrowRight') || touchDirs.right) moveX += 1;
  }

  const moving = moveX !== 0 || moveZ !== 0;
  if (moving) {
    const sprinting = keys.has('ShiftLeft') || keys.has('ShiftRight') || state.speedBoostTimer > 0;
    const speed = sprinting ? 7.4 : 4.4;
    const inputAngle = Math.atan2(moveX, moveZ);
    const targetYaw = camState.yaw + inputAngle;

    // Smooth angular wrap turn
    let diff = ((targetYaw - playerYaw + Math.PI * 3) % (Math.PI * 2)) - Math.PI;
    playerYaw += diff * Math.min(1, dt * 12);
    playerRoot.rotation.y = playerYaw;

    playerRoot.position.x += Math.sin(targetYaw) * speed * dt;
    playerRoot.position.z += Math.cos(targetYaw) * speed * dt;
    resolveHorizontalCollisions(playerRoot.position);
    switchAnim(walkAction, sprinting ? 1.55 : 1.0);
  } else {
    switchAnim(idleAction, 1.0);
  }

  // Gravity & Step-Up Raycast Grounding (handles stairs & 2F balcony seamlessly!)
  const groundY = getFloorHeightAt(playerRoot.position.x, playerRoot.position.z, playerRoot.position.y);
  if (!onGround || playerRoot.position.y > groundY + 0.08) {
    playerVelY -= 18.0 * dt;
    playerRoot.position.y += playerVelY * dt;
    if (playerRoot.position.y <= groundY) {
      playerRoot.position.y = groundY;
      playerVelY = 0;
      onGround = true;
    }
  } else {
    playerRoot.position.y = THREE.MathUtils.lerp(playerRoot.position.y, groundY, Math.min(1, dt * 18));
    playerVelY = 0;
    onGround = true;
  }

  if (mixer) mixer.update(dt);
  updateFootball(dt);

  // Hotspot markers bobbing + sky clouds + golden dust motes
  const t = clock.elapsedTime;
  skyMat.uniforms.uTime.value = t;
  const posAttr = moteGeo.attributes.position;
  for (let i = 0; i < MOTE_COUNT; i++) {
    const ph = motePhases[i];
    posAttr.array[i * 3] += Math.sin(t * 0.4 + ph) * dt * 0.08;
    posAttr.array[i * 3 + 1] += Math.cos(t * 0.6 + ph) * dt * 0.04;
  }
  posAttr.needsUpdate = true;

  for (const hm of hotspotMarkers) {
    hm.gem.rotation.y = t * 1.8;
    hm.gem.position.y = 1.0 + Math.sin(t * 2.6 + hm.spot.pos.x) * 0.14;
    hm.ring.scale.setScalar(1.0 + Math.sin(t * 3.0) * 0.07);
  }

  const nearSpot = getNearestHotspot();
  const promptEl = document.getElementById('interact-prompt');
  if (nearSpot && !state.modalOpen) {
    promptEl.textContent = nearSpot.prompt;
    promptEl.classList.add('visible');
  } else {
    promptEl.classList.remove('visible');
  }

  updateDistrictBadge();
  drawMinimap();

  // Third-person smooth orbit follow camera
  const focus = new THREE.Vector3(
    playerRoot.position.x,
    playerRoot.position.y + 1.15,
    playerRoot.position.z
  );
  const camOffset = new THREE.Vector3(
    Math.sin(camState.yaw) * Math.cos(camState.pitch) * camState.distance,
    Math.sin(camState.pitch) * camState.distance,
    Math.cos(camState.yaw) * Math.cos(camState.pitch) * camState.distance
  );
  const desiredCam = focus.clone().add(camOffset);
  desiredCam.y = Math.max(desiredCam.y, focus.y - 0.3);
  camera.position.lerp(desiredCam, Math.min(1, dt * 10));
  camera.lookAt(focus);

  renderer.render(scene, camera);
}

loadWorld().then(() => animate()).catch((err) => {
  console.error('World load error:', err);
  loadStatus.textContent = 'Error loading 3D world: ' + err.message;
});

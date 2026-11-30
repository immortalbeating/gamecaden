// glTF/GLB, FBX and OBJ candidates: loaded on demand with the vendored three.js, measured once, and shown with review-oriented render modes.
import * as THREE from './vendor/three/three.module.min.js';
import { OrbitControls } from './vendor/three/addons/controls/OrbitControls.js';
import { sha256Hex } from './analysis.mjs';

const models = new Map();
export function invalidateModel(url) { models.delete(url); }
// Original materials per mesh, recorded once at load: display modes swap object.material on the cached scene.
const originals = new WeakMap();

// model: { scene, animations, external } normalised from any supported format.
function measure(model) {
  let triangles = 0, vertices = 0, meshes = 0;
  const materials = new Set(), textures = new Set();
  model.scene.updateMatrixWorld(true);
  model.scene.traverse(object => {
    if (!object.isMesh) return;
    const geometry = object.geometry, position = geometry.attributes.position;
    const instances = object.isInstancedMesh ? object.count : 1;
    meshes++;
    vertices += position.count * instances;
    triangles += Math.floor((geometry.index ? geometry.index.count : position.count) / 3) * instances;
    for (const material of [].concat(object.material)) {
      materials.add(material.uuid);
      for (const value of Object.values(material)) if (value?.isTexture) textures.add(value.uuid);
    }
  });
  const box = new THREE.Box3().setFromObject(model.scene);
  const empty = box.isEmpty();
  const vec = v => (empty ? [0, 0, 0] : [v.x, v.y, v.z]);
  return {
    triangles, vertices, meshes, materials: materials.size, textures: textures.size, external: model.external,
    clips: model.animations.map(clip => clip.name || '(unnamed)'),
    size: vec(box.getSize(new THREE.Vector3())), min: vec(box.min), center: vec(box.getCenter(new THREE.Vector3()))
  };
}

export const modelFormat = (url, format) => (format || url.split(/[?#]/)[0].split('.').pop() || '').toLowerCase();

// Parses glTF/GLB, FBX or OBJ into { scene, animations, external }. external counts resources referenced by URI, which the
// candidate digest does not cover: glTF buffers/images, OBJ material libraries (not loaded); FBX does not expose it (null).
async function parse(buffer, url, format) {
  const base = url.slice(0, url.lastIndexOf('/') + 1);
  if (format === 'glb' || format === 'gltf') {
    const { GLTFLoader } = await import('./vendor/three/addons/loaders/GLTFLoader.js');
    const gltf = await new GLTFLoader().parseAsync(buffer, base);
    const json = gltf.parser?.json || {};
    return { scene: gltf.scene, animations: gltf.animations, external: [...(json.buffers || []), ...(json.images || [])].filter(e => e.uri && !e.uri.startsWith('data:')).length };
  }
  if (format === 'fbx') {
    const { FBXLoader } = await import('./vendor/three/addons/loaders/FBXLoader.js');
    const group = new FBXLoader().parse(buffer, base);
    return { scene: group, animations: group.animations || [], external: null };
  }
  if (format === 'obj') {
    const { OBJLoader } = await import('./vendor/three/addons/loaders/OBJLoader.js');
    const text = new TextDecoder().decode(buffer);
    return { scene: new OBJLoader().parse(text), animations: [], external: (text.match(/^\s*mtllib\s/gm) || []).length };
  }
  throw new Error(`unsupported model format: ${format || '?'}`);
}

export function loadModel(url, format) {
  if (!models.has(url)) {
    const promise = (async () => {
      const response = await fetch(url, { cache: 'no-cache' });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const buffer = await response.arrayBuffer();
      const model = await parse(buffer, url, modelFormat(url, format));
      model.scene.traverse(object => {
        if (!object.isMesh) return;
        originals.set(object, object.material);
        // Lit materials need normals; files without them get computed ones for display (counts are unaffected).
        if (!object.geometry.attributes.normal) object.geometry.computeVertexNormals();
      });
      return { model, sha256: await sha256Hex(buffer), bytes: buffer.byteLength, stats: measure(model) };
    })();
    promise.catch(() => models.delete(url));
    models.set(url, promise);
  }
  return models.get(url);
}

export function createModelView(host) {
  const canvas = document.createElement('canvas');
  host.replaceChildren(canvas);
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true });
  renderer.setPixelRatio(window.devicePixelRatio || 1);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(35, 1, 0.01, 1000);
  const controls = new OrbitControls(camera, canvas);
  controls.enableDamping = true;
  scene.add(new THREE.HemisphereLight(0xffffff, 0x3a3a3a, 1.4));
  const sun = new THREE.DirectionalLight(0xffffff, 1.8);
  sun.position.set(3, 5, 4);
  scene.add(sun);
  const clay = new THREE.MeshStandardMaterial({ color: 0xbdbdbd, roughness: 0.85, metalness: 0 });
  const normals = new THREE.MeshNormalMaterial();
  const wire = new THREE.MeshBasicMaterial({ color: 0x9fd3ff, wireframe: true });
  const clock = new THREE.Clock();
  const state = { mode: 'shaded', grid: true, bounds: false, turntable: false };
  let root = null, grid = null, axes = null, boxHelper = null, mixer = null, clips = [], radius = 1, center = new THREE.Vector3(), raf = 0;

  function applyMode() {
    if (!root) return;
    root.traverse(object => {
      if (!object.isMesh) return;
      object.material = { clay, normals, wire }[state.mode] || originals.get(object);
    });
  }

  function helpers() {
    for (const helper of [grid, axes, boxHelper]) if (helper) scene.remove(helper);
    const extent = Math.max(1, Math.ceil(radius * 2));
    grid = new THREE.GridHelper(extent * 2, extent * 8, 0x8a8a8a, 0x4a4a4a);
    axes = new THREE.AxesHelper(radius * 0.6);
    boxHelper = root ? new THREE.Box3Helper(new THREE.Box3().setFromObject(root), 0xffd27a) : null;
    grid.visible = axes.visible = state.grid;
    if (boxHelper) boxHelper.visible = state.bounds;
    scene.add(grid, axes, ...(boxHelper ? [boxHelper] : []));
  }

  function view(preset = 'iso') {
    const d = radius * 4.5;
    const offsets = { front: [0, 0, d], side: [d, 0, 0], top: [0, d, 0.0001], iso: [d * 0.7, d * 0.5, d * 0.7] };
    const [x, y, z] = offsets[preset] || offsets.iso;
    camera.position.set(center.x + x, center.y + y, center.z + z);
    camera.near = radius / 100;
    camera.far = radius * 100;
    camera.updateProjectionMatrix();
    controls.target.copy(center);
    controls.update();
  }

  function resize() {
    const w = host.clientWidth, h = host.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
  }

  let active = false;
  function loop() {
    raf = requestAnimationFrame(loop);
    const delta = clock.getDelta();
    if (!host.isConnected || host.closest('[hidden]')) { active = false; return; }
    // Discard time spent detached or hidden, including the first frame after returning.
    const elapsed = active ? delta : 0;
    active = true;
    mixer?.update(elapsed);
    if (root && state.turntable) root.rotation.y += elapsed * 0.6;
    controls.update();
    renderer.render(scene, camera);
  }
  new ResizeObserver(resize).observe(host);
  loop();

  return {
    // isCurrent: returns false once the stage has moved on, so a slow load never replaces a newer candidate.
    async show(media, background = '#6b6b6b', isCurrent = () => true) {
      const loaded = await loadModel(media.url, media.format);
      if (!isCurrent()) return null;
      if (root) scene.remove(root);
      root = loaded.model.scene;
      root.rotation.set(0, 0, 0);
      applyMode();
      scene.add(root);
      scene.background = new THREE.Color(background);
      const box = new THREE.Box3().setFromObject(root);
      center = box.isEmpty() ? new THREE.Vector3() : box.getCenter(new THREE.Vector3());
      radius = box.isEmpty() ? 1 : Math.max(0.001, box.getSize(new THREE.Vector3()).length() / 2);
      clips = loaded.model.animations;
      mixer = clips.length ? new THREE.AnimationMixer(root) : null;
      helpers();
      resize();
      view('iso');
      return { clips: clips.map(c => c.name || '(unnamed)'), stats: loaded.stats };
    },
    set(options) {
      Object.assign(state, options);
      applyMode();
      if (grid) grid.visible = axes.visible = state.grid;
      if (boxHelper) boxHelper.visible = state.bounds;
      if (options.background) scene.background = new THREE.Color(options.background);
    },
    view,
    play(name) {
      if (!mixer) return;
      mixer.stopAllAction();
      const clip = clips.find(c => (c.name || '(unnamed)') === name);
      if (clip) mixer.clipAction(clip).reset().play();
    },
    get: () => state,
    destroy() { cancelAnimationFrame(raf); controls.dispose(); renderer.dispose(); }
  };
}

import * as THREE from 'three';
import * as CANNON from 'cannon-es';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { SLOTS } from './slots.js';

const $ = s => document.querySelector(s);
const store = { get(k, d) { try { const v = localStorage.getItem('shaky.' + k); return v === null ? d : JSON.parse(v); } catch (e) { return d; } }, set(k, v) { try { localStorage.setItem('shaky.' + k, JSON.stringify(v)); } catch (e) {} } };
const cfg = { piece: store.get('piece', 'dice'), shake: store.get('shake', 1), sound: store.get('sound', true) };
if (!SLOTS.stack_piece.variants[cfg.piece]) cfg.piece = 'dice';

// ---------- renderer / scene ----------
const canvas = $('#c');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2)); renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = .95;
const scene = new THREE.Scene(); scene.background = new THREE.Color(0x0b0907); scene.fog = new THREE.Fog(0x0b0907, 60, 200);
scene.environment = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), .04).texture; scene.environmentIntensity = .35;
const camera = new THREE.PerspectiveCamera(38, 1, .5, 400);
scene.add(new THREE.HemisphereLight(0xffe9cf, 0x2a1a10, .25));

// table + spotlight (slots: table, spotlight)
const wood = (() => { const c = document.createElement('canvas'); c.width = c.height = 512; const g = c.getContext('2d'); g.fillStyle = '#8b5a32'; g.fillRect(0, 0, 512, 512);
  for (let i = 0; i < 900; i++) { const y = Math.random() * 512, a = Math.random() * .12; g.strokeStyle = Math.random() < .5 ? `rgba(40,20,5,${a})` : `rgba(255,200,140,${a * .6})`; g.lineWidth = Math.random() * 2.5 + .3;
    g.beginPath(); g.moveTo(0, y); for (let x = 0; x <= 512; x += 64) g.lineTo(x, y + Math.sin(x * .02 + i) * 3); g.stroke(); }
  for (let p = 0; p < 4; p++) { g.fillStyle = 'rgba(0,0,0,.35)'; g.fillRect(0, p * 128, 512, 2); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(10, 10); t.anisotropy = 8; return t; })();
const table = new THREE.Mesh(new THREE.PlaneGeometry(400, 400), new THREE.MeshStandardMaterial({ map: wood, roughness: .6 }));
table.rotation.x = -Math.PI / 2; table.receiveShadow = true; scene.add(table);
const spot = new THREE.SpotLight(0xfff0d8, 1500, 0, .5, .7, 1.4); spot.castShadow = true; spot.shadow.mapSize.set(2048, 2048); spot.shadow.bias = -.0004; spot.shadow.normalBias = .02;
spot.shadow.camera.near = 10; spot.shadow.camera.far = 220; scene.add(spot, spot.target);

// ---------- physics ----------
const world = new CANNON.World({ gravity: new CANNON.Vec3(0, -90, 0) });
world.allowSleep = true; world.solver.iterations = 30; world.solver.tolerance = 1e-4;
const mPiece = new CANNON.Material('piece'), mTable = new CANNON.Material('table');
world.addContactMaterial(new CANNON.ContactMaterial(mPiece, mPiece, { friction: .6, restitution: .03 }));
world.addContactMaterial(new CANNON.ContactMaterial(mPiece, mTable, { friction: .6, restitution: .03 }));
const ground = new CANNON.Body({ mass: 0, material: mTable, shape: new CANNON.Plane() }); ground.quaternion.setFromEuler(-Math.PI / 2, 0, 0); world.addBody(ground);

// ---------- game state ----------
let spec, pieces = [], held = null, state = 'title', count = 0, topY = 0, axis = { x: 0, z: 0 };
let aim = { x: 0, z: 0 }, hand = { x: 0, y: 0, z: 0 }, rise = 0, open = 1, t = 0, fullView = false, settleT = 0, dropT = 0, collapseT = 0, dropped = null, wait = 0;
const tool = SLOTS.tool.variants[SLOTS.tool.default].build(); tool.traverse(o => o.isMesh && (o.castShadow = true)); tool.rotation.set(.16, 0, -.3); const toolWrap = new THREE.Group(); toolWrap.add(tool); scene.add(toolWrap);
const rings = []; const ringGeo = new THREE.RingGeometry(.95, 1.15, 56).rotateX(-Math.PI / 2);
const marker = new THREE.Mesh(ringGeo, new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: .3, depthWrite: false })); scene.add(marker);
const YAW = .55;
const guideMat = new THREE.LineDashedMaterial({ color: 0xffd28a, dashSize: .35, gapSize: .25, transparent: true, opacity: .55 });
const guide = new THREE.Line(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(), new THREE.Vector3(0, -1, 0)]), guideMat); scene.add(guide);
const dot = new THREE.Mesh(new THREE.CircleGeometry(.32, 32).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0xffd28a, transparent: true, opacity: .7, depthWrite: false })); scene.add(dot);
const rnd = (a, b) => a + Math.random() * (b - a);
const ph = Array.from({ length: 14 }, () => Math.random() * 6.28);

function clearPieces() { pieces.forEach(p => { scene.remove(p.mesh); world.removeBody(p.body); }); pieces = []; if (held) { scene.remove(held.mesh); world.removeBody(held.body); held = null; } }
function newPiece() {
  const mesh = spec.build(); mesh.traverse(o => { if (o.isMesh) { o.castShadow = o.receiveShadow = true; } }); scene.add(mesh);
  const body = new CANNON.Body({ mass: 0, type: CANNON.Body.KINEMATIC, material: mPiece, allowSleep: true, sleepSpeedLimit: .35, sleepTimeLimit: .5, linearDamping: .02, angularDamping: .05 });
  body.addShape(new CANNON.Box(new CANNON.Vec3(spec.size[0] / 2, spec.size[1] / 2, spec.size[2] / 2)));
  body.quaternion.setFromEuler(0, rnd(0, 6.28), 0); world.addBody(body);
  body.addEventListener('collide', e => { const v = Math.abs(e.contact.getImpactVelocityAlongNormal()); if (v > 4 && state !== 'title') tick(Math.min(1, v / 40), .5 + Math.random() * .6); });
  return { mesh, body, h: spec.size[1] };
}
function spawn() {
  held = newPiece(); const a = rnd(0, 6.28), r = rnd(2.2, 3.4);
  aim.x = axis.x + Math.cos(a) * r; aim.z = axis.z + Math.sin(a) * r; if (!count) { aim.x = rnd(-1.5, 1.5); aim.z = rnd(-1, 1); }
  held.appear = 0; open = 1; rise = 7; state = state === 'title' ? 'title' : 'ready';
}
function reset() {
  clearPieces(); spec = SLOTS.stack_piece.variants[cfg.piece]; count = 0; topY = 0; axis = { x: 0, z: 0 }; collapseT = 0; dropped = null; fullView = false; $('#bFull').classList.remove('on');
  spawn(); hud(); $('#result').hidden = true;
}
const tremor = () => Math.min(1.5, (.045 + .022 * count) * cfg.shake);
function shake(i) { const A = tremor(); return A * (.55 * Math.sin(t * 33 + ph[i]) + .3 * Math.sin(t * 52 + ph[i + 2]) + .45 * Math.sin(t * 4.2 + ph[i + 4]) + .35 * Math.sin(t * 1.3 + ph[i + 1])); }

function release() {
  if (state !== 'ready' || !held || held.appear < 1) return;
  const b = held.body; b.type = CANNON.Body.DYNAMIC; b.mass = spec.mass; b.updateMassProperties(); b.velocity.set(0, 0, 0); b.angularVelocity.set(0, 0, 0); b.wakeUp();
  dropped = held; pieces.push(held); held = null; state = 'dropping'; dropT = 0; settleT = 0; open = 1; rise = 7;
}
function judge() {
  // collapse: any piece but the base touching the table, or falling off it
  for (let i = 0; i < pieces.length; i++) { const p = pieces[i], y = p.body.position.y; if (y < -20 || (i > 0 && y < p.h * .9)) return true; }
  return false;
}
function ring(x, y, z, col, big) {
  const m = new THREE.Mesh(ringGeo, new THREE.MeshBasicMaterial({ color: col, transparent: true, opacity: 1, depthWrite: false, depthTest: false })); m.position.set(x, y + .03, z); m.renderOrder = 5; m.userData = { t: 0, big }; scene.add(m); rings.push(m);
}
function placed() {
  const p = dropped, pos = p.body.position, prev = pieces[pieces.length - 2], ref = prev ? prev.body.position : { x: pos.x, z: pos.z };
  if (count === 0) { axis = { x: pos.x, z: pos.z }; }
  const off = Math.hypot(pos.x - ref.x, pos.z - ref.z), perfect = off < .22;
  count++; topY = Math.max(topY, pos.y + p.h / 2);
  ring(pos.x, topY, pos.z, 0xffc83d, 1); if (perfect) ring(pos.x, topY, pos.z, 0xfff0a0, 1.7);
  chime(perfect); toast(perfect ? 'Perfect!' : '+1'); hud(); dropped = null; wait = .45; state = 'next';
}
function collapse() { state = 'collapse'; collapseT = 0; fullView = true; $('#bFull').classList.add('on'); boom(); $('#hud').classList.add('bad'); }

// ---------- audio ----------
let ac; const audio = () => ac || (ac = new (window.AudioContext || window.webkitAudioContext)());
function tone(f, d, type = 'sine', v = .15, f2) { if (!cfg.sound) return; try { const a = audio(), o = a.createOscillator(), g = a.createGain(); o.type = type; o.frequency.setValueAtTime(f, a.currentTime); if (f2) o.frequency.exponentialRampToValueAtTime(f2, a.currentTime + d);
  g.gain.setValueAtTime(v, a.currentTime); g.gain.exponentialRampToValueAtTime(.0001, a.currentTime + d); o.connect(g).connect(a.destination); o.start(); o.stop(a.currentTime + d); } catch (e) {} }
function noise(d, v, hp) { if (!cfg.sound) return; try { const a = audio(), n = a.sampleRate * d, b = a.createBuffer(1, n, a.sampleRate), c = b.getChannelData(0); for (let i = 0; i < n; i++) c[i] = (Math.random() * 2 - 1) * (1 - i / n);
  const s = a.createBufferSource(), g = a.createGain(), f = a.createBiquadFilter(); f.type = 'bandpass'; f.frequency.value = hp; s.buffer = b; g.gain.value = v; s.connect(f).connect(g).connect(a.destination); s.start(); } catch (e) {} }
const tick = (v, r) => { noise(.05, .5 * v, 1800 * r); tone(380 * r, .05, 'triangle', .08 * v); };
const chime = perfect => { tone(1180, .12, 'square', .05); tone(perfect ? 1760 : 1480, .2, 'sine', .12); };
const boom = () => { noise(.9, .7, 220); tone(90, .6, 'sine', .3, 40); };

// ---------- HUD / UI ----------
const RANKS = [[0, 'Jittery Beginner'], [5, 'Careful Hand'], [10, 'Steady Hand'], [15, 'Tower Builder'], [20, "Surgeon's Grip"], [30, 'Zen Master'], [40, 'Impossible Hands']];
const rank = n => RANKS.filter(r => n >= r[0]).pop()[1];
let toastT; function toast(s) { const e = $('#toast'); e.textContent = s; e.classList.remove('show'); void e.offsetWidth; e.classList.add('show'); clearTimeout(toastT); }
function hud() { $('#n').textContent = count; $('#nl').textContent = spec.label; $('#h').textContent = (topY).toFixed(1); $('#hud').classList.remove('bad'); }
function showResult() {
  const best = Math.max(store.get('best.' + cfg.piece, 0), count); store.set('best.' + cfg.piece, best);
  $('#rN').textContent = count; $('#rL').textContent = spec.label; $('#rH').textContent = topY.toFixed(1) + ' cm'; $('#rR').textContent = rank(count); $('#rB').textContent = 'Best: ' + best;
  $('#result').hidden = false; state = 'result';
}
function startGame() { if (state !== 'title') return; $('#title').hidden = true; state = 'ready'; try { audio().resume(); } catch (e) {} }
$('#title').addEventListener('click', startGame);
$('#bRetry').onclick = () => { reset(); state = 'ready'; };
$('#bFull').onclick = () => { fullView = !fullView; $('#bFull').classList.toggle('on', fullView); };
const snd = () => { $('#bSnd').classList.toggle('off', !cfg.sound); $('#bSnd').setAttribute('aria-pressed', cfg.sound); };
$('#bSnd').onclick = () => { cfg.sound = !cfg.sound; store.set('sound', cfg.sound); snd(); }; snd();
$('#bSet').onclick = () => { $('#settings').hidden = !$('#settings').hidden; };
$('#bShare').onclick = async () => {
  const txt = `I stacked ${count} ${spec.label} (${topY.toFixed(1)} cm) in Shaky Stack and got "${rank(count)}". Can you beat it?`, url = location.href.split('#')[0];
  try { if (navigator.share) { await navigator.share({ text: txt, url }); return; } } catch (e) { if (e && e.name === 'AbortError') return; }
  try { await navigator.clipboard.writeText(txt + ' ' + url); toast('Copied to clipboard'); } catch (e) { prompt && 0; $('#shareTxt').hidden = false; $('#shareTxt').value = txt + ' ' + url; $('#shareTxt').select(); }
};
function seg(id, key, vals) { const el = $(id); el.innerHTML = vals.map(([v, l]) => `<button data-v="${v}">${l}</button>`).join('');
  const sync = () => [...el.children].forEach(b => b.classList.toggle('on', String(cfg[key]) === b.dataset.v));
  el.onclick = e => { const b = e.target.closest('button'); if (!b) return; cfg[key] = key === 'shake' ? +b.dataset.v : b.dataset.v; store.set(key, cfg[key]); sync(); if (key === 'piece') { reset(); if (state !== 'title') state = 'ready'; } }; sync(); }
seg('#sPiece', 'piece', Object.entries(SLOTS.stack_piece.variants).map(([k, v]) => [k, v.name]));
seg('#sShake', 'shake', [[.6, 'Steady'], [1, 'Normal'], [1.6, 'Wild']]);

// ---------- input ----------
let drag = null;
const cmPerPx = () => { const d = camera.position.distanceTo(look); return 2 * d * Math.tan(camera.fov * Math.PI / 360) / canvas.clientHeight; };
canvas.addEventListener('pointerdown', e => { if (state === 'title') { startGame(); return; } if (state !== 'ready') return; drag = { x: e.clientX, y: e.clientY }; canvas.setPointerCapture(e.pointerId); });
canvas.addEventListener('pointermove', e => { if (!drag) return; const k = cmPerPx(); const dx = (e.clientX - drag.x) * k, dz = (e.clientY - drag.y) * k * 1.5; aim.x += Math.cos(YAW) * dx + Math.sin(YAW) * dz; aim.z += -Math.sin(YAW) * dx + Math.cos(YAW) * dz; drag = { x: e.clientX, y: e.clientY }; });
const up = () => { if (drag) { drag = null; release(); } };
canvas.addEventListener('pointerup', up); canvas.addEventListener('pointercancel', () => { drag = null; });
const keys = {}; addEventListener('keydown', e => { if (!box.clientWidth || box.getBoundingClientRect().bottom < 0) return; if (e.code === 'Space') { e.preventDefault(); if (state === 'title') startGame(); else release(); } keys[e.code] = 1; }); addEventListener('keyup', e => { keys[e.code] = 0; });
addEventListener('keydown', e => { if (box.clientWidth && e.code.startsWith('Arrow') && box.matches(':hover')) e.preventDefault(); });

// ---------- loop ----------
const look = new THREE.Vector3(), camGoal = new THREE.Vector3(), lookGoal = new THREE.Vector3(); let first = true;
const box = canvas.parentElement;
function resize() { const w = box.clientWidth, h = box.clientHeight; if (!w || !h) return; renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); }
addEventListener('resize', resize); if ('ResizeObserver' in window) new ResizeObserver(resize).observe(box); resize();
let last = performance.now();
function frame(now) {
  const dt = Math.min(.05, (now - last) / 1000); last = now;
  if (!box.clientWidth) { requestAnimationFrame(frame); return; }  // game hidden: pause
  t += dt;
  if (keys.ArrowLeft) aim.x -= dt * 6; if (keys.ArrowRight) aim.x += dt * 6; if (keys.ArrowUp) aim.z -= dt * 6; if (keys.ArrowDown) aim.z += dt * 6;
  aim.x = Math.max(axis.x - 8, Math.min(axis.x + 8, aim.x)); aim.z = Math.max(axis.z - 8, Math.min(axis.z + 8, aim.z));
  world.step(1 / 120, dt, 8);
  pieces.forEach(p => { p.mesh.position.copy(p.body.position); p.mesh.quaternion.copy(p.body.quaternion); });

  // held piece + tool
  const gap = 2.3, hy = topY + spec.size[1] / 2 + gap;
  if (held) { held.appear = Math.min(1, held.appear + dt * 3.2); const e = 1 - Math.pow(1 - held.appear, 3);
    hand.x += (aim.x + shake(0) - hand.x) * Math.min(1, dt * 18); hand.z += (aim.z + shake(3) - hand.z) * Math.min(1, dt * 18); hand.y = hy + shake(5) * .5;
    const px = hand.x + (1 - e) * 8, py = hand.y + (1 - e) * 5, pz = hand.z;
    held.body.position.set(px, py, pz); held.body.velocity.set(0, 0, 0); held.mesh.position.set(px, py, pz); held.mesh.quaternion.copy(held.body.quaternion); }
  const tgtOpen = held ? 0 : 1, tgtRise = held && held.appear >= 1 ? 0 : (held ? 4 * (1 - held.appear) : 7);
  open += (tgtOpen - open) * Math.min(1, dt * 12); rise += (tgtRise - rise) * Math.min(1, dt * 7);
  const tx = held ? held.mesh.position.x : hand.x, ty = (held ? held.mesh.position.y : hand.y) + rise, tz = held ? held.mesh.position.z : hand.z;
  toolWrap.position.set(tx, ty, tz); tool.userData.update(open, spec.size[0] / 2 * (spec.size[0] > spec.size[2] ? 1 : 1) + .08);
  toolWrap.rotation.set(0, YAW, shake(6) * .01); toolWrap.visible = true;

  // state machine
  if (state === 'dropping') {
    dropT += dt; const b = dropped.body; const calm = b.velocity.length() < .6 && b.angularVelocity.length() < 1.2 && pieces.every(p => p.body.velocity.length() < 1.2);
    settleT = calm ? settleT + dt : 0;
    if (judge()) collapse(); else if (settleT > .45 || (dropT > 3.2)) { if (judge()) collapse(); else placed(); }
  } else if (state === 'next') { wait -= dt; if (judge()) collapse(); else if (wait <= 0) { state = 'ready'; spawn(); } }
  else if (state === 'collapse') { collapseT += dt; if (collapseT > 2.6) showResult(); }
  else if (state === 'ready' && judge()) collapse();

  // drop guide
  const showG = held && held.appear >= 1 && state === 'ready';
  guide.visible = dot.visible = !!showG;
  if (showG) { const p = held.mesh.position, by = p.y - spec.size[1] / 2, ty2 = count ? topY : 0; const pos = guide.geometry.attributes.position;
    pos.setXYZ(0, p.x, by, p.z); pos.setXYZ(1, p.x, ty2 + .02, p.z); pos.needsUpdate = true; guide.computeLineDistances(); dot.position.set(p.x, ty2 + .03, p.z);
    const off = Math.hypot(p.x - axis.x, p.z - axis.z); dot.material.color.set(count && off < .25 ? 0x9dff8a : 0xffd28a); }
  // marker + rings
  marker.visible = state === 'ready' || state === 'title'; marker.position.set(axis.x, topY + .04, axis.z); marker.material.opacity = count ? .22 + .1 * Math.sin(t * 4) : 0;
  for (let i = rings.length - 1; i >= 0; i--) { const r = rings[i]; r.userData.t += dt; const k = r.userData.t / .7; r.scale.setScalar(1 + k * 2.2 * r.userData.big); r.material.opacity = Math.max(0, 1 - k); if (k >= 1) { scene.remove(r); rings.splice(i, 1); } }

  // camera
  const asp = camera.aspect, tanV = Math.tan(camera.fov * Math.PI / 360);
  const sy = Math.sin(YAW), cy = Math.cos(YAW);
  if (fullView) { const H = Math.max(topY + 8, 14), d = Math.max(H / 2 / tanV, 12 / (tanV * asp)) * 1.12; lookGoal.set(axis.x, H / 2, axis.z); camGoal.set(axis.x + sy * d, H / 2 + d * .16, axis.z + cy * d); }
  else { const d = Math.max(18, 7.5 / (tanV * asp)); lookGoal.set(axis.x, topY + 1.8, axis.z); camGoal.set(axis.x + sy * d, topY + 1.8 + d * .24, axis.z + cy * d); }
  if (state === 'title') { const a = t * .18, d = Math.max(20, 9 / (tanV * asp)); lookGoal.set(0, 2.5, 0); camGoal.set(Math.sin(a) * d, 2.5 + d * .26, Math.cos(a) * d); }
  if (first) { look.copy(lookGoal); camera.position.copy(camGoal); first = false; }
  const k = 1 - Math.pow(.003, dt); look.lerp(lookGoal, k); camera.position.lerp(camGoal, k); camera.lookAt(look);
  spot.position.set(14, topY + 46, 22); spot.target.position.set(axis.x, topY * .5, axis.z); spot.target.updateMatrixWorld();
  renderer.render(scene, camera); requestAnimationFrame(frame);
}
reset(); requestAnimationFrame(frame);
window.__game = { get state() { return state; }, get count() { return count; }, get height() { return topY; }, release, aim, get pieces() { return pieces; } };

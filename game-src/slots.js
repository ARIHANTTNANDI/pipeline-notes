// MODEL SLOTS: every visual object in the game is built by one function registered here.
// To replace a model, change the `build` function (or set `glb` to a .glb file, see README-slots.md).
// Physics, tremble, HUD and ranking are procedural and do not depend on the model.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';

const cv = (w, h, draw) => { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; };

// ---- dice ----
const PIPS = { 1: [[.5, .5]], 2: [[.27, .27], [.73, .73]], 3: [[.27, .27], [.5, .5], [.73, .73]], 4: [[.27, .27], [.73, .27], [.27, .73], [.73, .73]],
  5: [[.27, .27], [.73, .27], [.5, .5], [.27, .73], [.73, .73]], 6: [[.27, .25], [.73, .25], [.27, .5], [.73, .5], [.27, .75], [.73, .75]] };
let diceMats;
function diceMaterials() {
  if (diceMats) return diceMats;
  const face = n => cv(256, 256, (g, w) => {
    g.fillStyle = '#f7f3ea'; g.fillRect(0, 0, w, w);
    const gr = g.createRadialGradient(w / 2, w / 2, w * .2, w / 2, w / 2, w * .75); gr.addColorStop(0, 'rgba(0,0,0,0)'); gr.addColorStop(1, 'rgba(120,100,70,.18)');
    g.fillStyle = gr; g.fillRect(0, 0, w, w);
    PIPS[n].forEach(([x, y]) => { g.beginPath(); g.arc(x * w, y * w, n === 1 ? 40 : 23, 0, 7); g.fillStyle = n === 1 ? '#d3202a' : '#15110e'; g.fill(); });
  });
  // opposite faces sum to 7: +x 3, -x 4, +y 1, -y 6, +z 2, -z 5
  diceMats = [3, 4, 1, 6, 2, 5].map(n => new THREE.MeshStandardMaterial({ map: face(n), roughness: .35, metalness: 0 }));
  return diceMats;
}
const bookCover = (hue) => new THREE.MeshStandardMaterial({ color: new THREE.Color().setHSL(hue, .5, .38), roughness: .6 });
let pageMat;
const pages = () => pageMat || (pageMat = new THREE.MeshStandardMaterial({ map: cv(128, 128, (g, w) => { g.fillStyle = '#efe6d2'; g.fillRect(0, 0, w, w); g.strokeStyle = 'rgba(120,100,70,.35)'; for (let y = 3; y < w; y += 4) { g.beginPath(); g.moveTo(0, y); g.lineTo(w, y); g.stroke(); } }), roughness: .9 }));

export const SLOTS = {
  // The thing being stacked. size = [w, h, d] in cm (the physics box), mass in arbitrary units.
  stack_piece: {
    default: 'dice',
    variants: {
      dice: { label: 'dice', name: 'Dice', size: [1.6, 1.6, 1.6], mass: 1, build: () => { const m = new THREE.Mesh(new RoundedBoxGeometry(1.6, 1.6, 1.6, 4, .16), diceMaterials()); return m; } },
      books: { label: 'books', name: 'Books', size: [3.2, .6, 2.3], mass: 1, build: () => { const c = bookCover(Math.random()); const m = new THREE.Mesh(new RoundedBoxGeometry(3.2, .6, 2.3, 3, .06), [pages(), c, c, c, pages(), pages()]); return m; } },
      blocks: { label: 'blocks', name: 'Wood blocks', size: [2, 2, 2], mass: 1, build: () => { const hs = [.02, .1, .33, .55, .6, .95]; const m = new THREE.Mesh(new RoundedBoxGeometry(2, 2, 2, 4, .12), new THREE.MeshStandardMaterial({ color: new THREE.Color().setHSL(hs[Math.random() * hs.length | 0], .6, .55), roughness: .55 })); return m; } },
    },
  },
  // The tool that holds the piece. Origin = the grip point; +y up. update(open 0..1) animates the pose.
  tool: {
    default: 'tweezers',
    variants: {
      tweezers: { name: 'Tweezers', build: () => {
        // two tapered round steel arms joined at the top; tips flare inward to grip
        const g = new THREE.Group(), mat = new THREE.MeshStandardMaterial({ color: 0xdfe3ea, metalness: 1, roughness: .18 });
        const L = 22, arms = [-1, 1].map(s => { const pivot = new THREE.Group();
          const a = new THREE.Mesh(new THREE.CylinderGeometry(.2, .1, L, 14), mat); a.position.y = L / 2 + 1.1; a.scale.z = 2.2; pivot.add(a);
          const grip = new THREE.Mesh(new THREE.BoxGeometry(.28, 5, .9), new THREE.MeshStandardMaterial({ color: 0xb9bec7, metalness: 1, roughness: .45 })); grip.position.y = L * .62; pivot.add(grip);
          const tip = new THREE.Mesh(new THREE.CylinderGeometry(.1, .14, 1.3, 12), mat); tip.position.set(-s * .1, .6, 0); tip.rotation.z = s * .18; tip.scale.z = 2.6; pivot.add(tip);
          pivot.traverse(o => o.isMesh && (o.castShadow = true)); g.add(pivot); return { pivot, s }; });
        const top = new THREE.Mesh(new THREE.CapsuleGeometry(.45, .6, 6, 12), mat); top.rotation.z = Math.PI / 2; top.position.y = L + 1.1; g.add(top);
        g.userData.update = (open, grip) => arms.forEach(({ pivot, s }) => { const gap = grip + open * 1.6; pivot.position.x = s * gap; pivot.rotation.z = -s * Math.atan2(gap, L); });
        return g; } },
    },
  },
};

// Optional: swap a variant's model for a .glb. The model is scaled to fit `size` and replaces the procedural mesh.
export function loadGLB(variant, url) {
  const loader = new GLTFLoader(); const orig = variant.build;
  loader.load(url, gltf => { variant.build = () => { const root = gltf.scene.clone(true); const box = new THREE.Box3().setFromObject(root), s = box.getSize(new THREE.Vector3());
    const k = Math.min(variant.size[0] / s.x, variant.size[1] / s.y, variant.size[2] / s.z); root.scale.setScalar(k);
    const c = box.getCenter(new THREE.Vector3()).multiplyScalar(k); const wrap = new THREE.Group(); root.position.sub(c); wrap.add(root); return wrap; }; }, undefined, () => { variant.build = orig; });
}

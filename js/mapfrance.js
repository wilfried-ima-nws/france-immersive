import * as THREE from 'three';
import { FRANCE, CORSE, proj } from './geo.js';

// Carte 3D stylisée de la France, rendue dans le même canvas que le monde.
export class FranceMap {
  constructor(regions) {
    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera(32, 1, 1, 2000);
    this.group = new THREE.Group(); this.scene.add(this.group);
    this.regions = regions; this.points = []; this.hover = null; this.selected = null;
    this.mouse = new THREE.Vector2(); this.tilt = new THREE.Vector2();
    this.camBase = new THREE.Vector3(0, 118, 98); this.look = new THREE.Vector3(0, 0, 6); this.focus = this.look.clone();
    this.scene.background = new THREE.Color(0x080B0E);
    this.scene.fog = new THREE.Fog(0x080B0E, 170, 320);
    this.scene.add(new THREE.AmbientLight(0x8a9aa8, 0.6));
    const d = new THREE.DirectionalLight(0xffe2b8, 2.2); d.position.set(-60, 120, 40); this.scene.add(d);
    const d2 = new THREE.DirectionalLight(0x6f9ab8, 0.8); d2.position.set(80, 40, -60); this.scene.add(d2);
    this._land(FRANCE); this._land(CORSE);
    this._grid();
    for (const r of regions) this._point(r);
  }
  _shape(arr) {
    const s = new THREE.Shape(); arr.forEach(([lo, la], i) => { const [x, y] = proj(lo, la); i ? s.lineTo(x, -y) : s.moveTo(x, -y); }); s.closePath(); return s;
  }
  _land(arr) {
    const geo = new THREE.ExtrudeGeometry(this._shape(arr), { depth: 1.6, bevelEnabled: true, bevelThickness: .5, bevelSize: .35, bevelSegments: 3 });
    geo.rotateX(-Math.PI / 2);
    const top = new THREE.MeshStandardMaterial({ color: 0x1c2328, roughness: .55, metalness: .35 });
    const m = new THREE.Mesh(geo, top); this.group.add(m);
    const pts = arr.map(([lo, la]) => { const [x, y] = proj(lo, la); return new THREE.Vector3(x, 2.25, y); });
    const line = new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints(pts), new THREE.LineBasicMaterial({ color: 0xC8A875, transparent: true, opacity: .85 }));
    this.group.add(line);
    // halo du littoral
    const glow = new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints(pts.map(p => p.clone().setY(.2))), new THREE.LineBasicMaterial({ color: 0x163D55, transparent: true, opacity: .9 }));
    this.group.add(glow);
  }
  _grid() {
    const pos = []; for (let x = -90; x <= 90; x += 3) for (let z = -80; z <= 80; z += 3) pos.push(x, -.6, z);
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    this.group.add(new THREE.Points(g, new THREE.PointsMaterial({ color: 0x627C68, size: .22, transparent: true, opacity: .35 })));
  }
  _point(r) {
    const [x, y] = proj(r.lon, r.lat);
    const g = new THREE.Group(); g.position.set(x, 2.3, y);
    const pin = new THREE.Mesh(new THREE.CylinderGeometry(.06, .06, 5, 6), new THREE.MeshBasicMaterial({ color: 0xC8A875, transparent: true, opacity: .55 }));
    pin.position.y = 2.5; g.add(pin);
    const dot = new THREE.Mesh(new THREE.SphereGeometry(.75, 20, 14), new THREE.MeshStandardMaterial({ color: 0xF4F1E9, emissive: 0xC8A875, emissiveIntensity: .7, roughness: .3 }));
    dot.position.y = 5.2; g.add(dot);
    const ring = new THREE.Mesh(new THREE.RingGeometry(1.1, 1.35, 40), new THREE.MeshBasicMaterial({ color: 0xC8A875, transparent: true, opacity: .6, side: THREE.DoubleSide }));
    ring.rotation.x = -Math.PI / 2; ring.position.y = .1; g.add(ring);
    const hit = new THREE.Mesh(new THREE.SphereGeometry(3, 8, 6), new THREE.MeshBasicMaterial({ visible: false }));
    hit.position.y = 4; hit.userData.region = r.id; g.add(hit);
    this.group.add(g);
    this.points.push({ r, g, dot, ring, hit, phase: Math.random() * 6 });
  }
  resize(w, h) { this.camera.aspect = w / h; this.camera.fov = w / h < 1 ? 52 : 32; this.camera.updateProjectionMatrix(); this.group.position.x = w / h > 1.2 ? 14 : w / h < 0.6 ? -5 : 0; this.group.position.z = w / h < 0.8 ? 12 : 0; this.zoomOut = w / h > 1.2 ? 1.14 : w / h < 0.6 ? 1.78 : w / h < 0.8 ? 1.15 : 1; this.scene.fog.near = 170 * this.zoomOut; this.scene.fog.far = 320 * this.zoomOut; }
  pick(ndc) {
    const rc = new THREE.Raycaster(); rc.setFromCamera(ndc, this.camera);
    const hits = rc.intersectObjects(this.points.map(p => p.hit), false);
    return hits.length ? hits[0].object.userData.region : null;
  }
  focusOn(id) {
    const p = this.points.find(p => p.r.id === id); this.selected = id;
    if (p) this.focus.set(p.g.position.x * .55 + this.group.position.x * .5, 0, p.g.position.z * .55 + 6); else this.focus.copy(this.look);
  }
  update(t, dt) {
    this.tilt.lerp(this.mouse, 1 - Math.pow(0.001, dt));
    this.group.rotation.y = this.tilt.x * 0.12 + Math.sin(t * 0.15) * 0.02;
    this.group.rotation.x = this.tilt.y * 0.05;
    const zoom = (this.selected ? 0.72 : 1) * (this.zoomOut || 1);
    const target = this.camBase.clone().multiplyScalar(zoom).add(new THREE.Vector3(this.focus.x, 0, this.focus.z - 6));
    this.camera.position.lerp(target, 1 - Math.pow(0.02, dt));
    this._look = (this._look || this.look.clone()).lerp(this.focus, 1 - Math.pow(0.02, dt));
    this.camera.lookAt(this._look);
    for (const p of this.points) {
      const on = p.r.id === this.hover || p.r.id === this.selected;
      const s = 1 + Math.sin(t * 2 + p.phase) * .08 + (on ? .45 : 0);
      p.dot.scale.setScalar(s); p.dot.material.emissiveIntensity = on ? 1.6 : .7;
      const k = (t * .6 + p.phase) % 1; p.ring.scale.setScalar(1 + k * 2.2); p.ring.material.opacity = (1 - k) * (on ? .9 : .5);
    }
  }
  labelPositions(w, h) {
    const v = new THREE.Vector3();
    return this.points.map(p => { p.dot.getWorldPosition(v); v.project(this.camera); return { id: p.r.id, x: (v.x * .5 + .5) * w, y: (-v.y * .5 + .5) * h, vis: v.z < 1 }; });
  }
}

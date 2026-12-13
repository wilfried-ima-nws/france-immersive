// État partagé, constantes et utilitaires communs à tous les modules.
import * as THREE from 'three';
import { CHAPTERS, REGIONS } from '../content.js';
import { illustration } from '../illus.js';

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const lerp = (a, b, t) => a + (b - a) * t;
const IMG = (n, lq) => `media/img/${n}${lq ? '_lq' : ''}.jpg`;
const regionById = Object.fromEntries(REGIONS.map(r => [r.id, r]));
const chapterById = Object.fromEntries(CHAPTERS.map(c => [c.id, c]));
const regionImage = (r) => r.img ? IMG(r.img) : illustration(r.illu);
const isTouch = matchMedia('(pointer:coarse)').matches;
const isMobile = isTouch || innerWidth < 760;
// valeurs partagées et modifiables par plusieurs modules (anciennes variables de app.js)
const ctx = {
  reduced: matchMedia('(prefers-reduced-motion: reduce)').matches,   // mode sans animation
  world: null, path: null, fmap: null, data: null,                  // moteur 3D, trajectoire, carte, données
  lenis: null, L: {},                                               // défilement doux, mise en page
  pointerSeen: false, cx: 0, cy: 0,                                 // pointeur
};
try { const s = localStorage.getItem('fi-reduced'); if (s !== null) ctx.reduced = s === '1'; } catch (e) {}
const S = { mode: 'world', overlay: null, frame: 1, heroQ: 0, p: 0, finaleQ: 0, fiche: null, orbitA: 0, drag: 0, hover: null, cloud: 0 };
const mouse = new THREE.Vector2(), mouseS = new THREE.Vector2(), ndc = new THREE.Vector2();

export { $, $$, IMG, S, chapterById, clamp, ctx, isMobile, isTouch, lerp, mouse, mouseS, regionById, regionImage };

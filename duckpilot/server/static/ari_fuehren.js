// Ari führen ohne Kamera (seit 0.60): mit Maus, Finger oder Tastatur – wie LeRobots Führen mit Führungsarm, nur ohne
// zweiten Arm. Das Feld ist die Werkbank von oben (oben: Aris Sockel, unten: du), der Regler die Höhe, der Knopf der
// Greifer. Gesendet wird nur das Ziel der Spitze ({type: 'ari_fuehren', x, y, z, zu}) – dieselbe Strecke wie beim
// Vormachen mit der Hand, also auch dieselbe Aufnahme für „Ari lernt die Aufgabe“ und den Export für LeRobot.

import { uebersetzeText } from './i18n.js';

const tr = (t) => uebersetzeText(t) || t;

// Arbeitsraum wie in mentor.py (BEREICH_X/Y/Z), in m im Rahmen des Sockels
const X = [0.05, 0.28];                                  // nah am Sockel (über den Kisten) … vorn bei dir
const Y = [-0.26, 0.26];                                 // deine linke … deine rechte Seite
const Z = [0.025, 0.12];
const TAKT_MS = 80;                                      // auch still halten zählt: die Aufnahme braucht frische Ziele
const SCHRITT = 0.01;                                    // Pfeiltasten: 1 cm

const eng = (v, [a, b]) => Math.min(b, Math.max(a, v));

// Punkt im Feld (0…1, 0…1 von links oben) → Ziel x, y
export function feldZiel(fx, fy) {
  return { x: +(X[0] + eng(fy, [0, 1]) * (X[1] - X[0])).toFixed(4), y: +(Y[0] + eng(fx, [0, 1]) * (Y[1] - Y[0])).toFixed(4) };
}

// Lage auf der Werkbank → Stelle im Feld in % (links, oben)
const stelle = (x, y) => [((y - Y[0]) / (Y[1] - Y[0])) * 100, ((x - X[0]) / (X[1] - X[0])) * 100];

// Würfel und Kisten ins Feld zeichnen, damit man sieht, wohin man führt
function werkbankZeichnen(ebene, wb) {
  const teile = [];
  for (const k of wb.kisten || []) {
    const [l, o] = stelle(k.x + k.s / 2, k.y - k.s / 2);
    const el = document.createElement('span');
    el.className = 'ari-feld-kiste';
    Object.assign(el.style, { left: `${l}%`, top: `${o}%`, width: `${(k.s / (Y[1] - Y[0])) * 100}%`,
      height: `${(k.s / (X[1] - X[0])) * 100}%`, transform: 'translateY(-100%)' });
    teile.push(el);
  }
  for (const d of wb.dinge || []) {
    const [l, o] = stelle(d.x, d.y);
    const el = document.createElement('span');
    el.className = 'ari-feld-wuerfel';
    Object.assign(el.style, { left: `${l}%`, top: `${o}%`, background: d.farbe || 'currentColor' });
    teile.push(el);
  }
  ebene.replaceChildren(...teile);
}

export function initAriFuehren(h) {
  const { $, send } = h;
  const feld = $('ari-feld');
  const punkt = $('ari-feld-punkt');
  const hoehe = $('ari-hoehe');
  const greifer = $('ari-greifer');
  const ziel = { x: 0.215, y: 0, z: 0.07, zu: false };
  let takt = null;
  let wbKey = '';
  window.addEventListener('knowlin:state', (ev) => {
    const wb = ev.detail && ev.detail.werkbank;
    if (!takt || !wb) return;
    const key = JSON.stringify([wb.dinge, wb.kisten]);
    if (key !== wbKey) { wbKey = key; werkbankZeichnen($('ari-feld-bank'), wb); }
  });

  function zeichnen() {
    [punkt.style.left, punkt.style.top] = stelle(ziel.x, ziel.y).map((v) => `${v}%`);
    feld.setAttribute('aria-valuetext', `${tr('Spitze')} ${Math.round(ziel.y * 100)} cm ${tr('seitlich')}, `
      + `${Math.round(ziel.x * 100)} cm ${tr('vor dem Sockel')}, ${Math.round(ziel.z * 100)} cm ${tr('hoch')}`);
    greifer.textContent = tr(ziel.zu ? 'Greifer öffnen' : 'Greifer schließen');
    greifer.setAttribute('aria-pressed', String(ziel.zu));
    hoehe.value = String(Math.round(ziel.z * 1000));
  }
  const senden = () => send({ type: 'ari_fuehren', quelle: 'maus', ...ziel });

  function setzen(ev) {
    const r = feld.getBoundingClientRect();
    Object.assign(ziel, feldZiel((ev.clientX - r.left) / r.width, (ev.clientY - r.top) / r.height));
    zeichnen();
  }
  feld.addEventListener('pointerdown', (ev) => { feld.setPointerCapture(ev.pointerId); setzen(ev); feld.focus(); });
  feld.addEventListener('pointermove', (ev) => { if (feld.hasPointerCapture(ev.pointerId)) setzen(ev); });
  feld.addEventListener('wheel', (ev) => {
    ev.preventDefault();
    ziel.z = eng(ziel.z - Math.sign(ev.deltaY) * SCHRITT / 2, Z);
    zeichnen();
  }, { passive: false });
  feld.addEventListener('keydown', (ev) => {
    const d = { ArrowUp: ['x', -SCHRITT], ArrowDown: ['x', SCHRITT], ArrowLeft: ['y', -SCHRITT], ArrowRight: ['y', SCHRITT],
      PageUp: ['z', SCHRITT], PageDown: ['z', -SCHRITT] }[ev.key];
    if (ev.key === ' ') { ziel.zu = !ziel.zu; } else if (d) {
      ziel[d[0]] = eng(ziel[d[0]] + d[1], { x: X, y: Y, z: Z }[d[0]]);
    } else return;
    ev.preventDefault();
    zeichnen();
  });
  hoehe.addEventListener('input', () => { ziel.z = eng(Number(hoehe.value) / 1000, Z); zeichnen(); });
  greifer.addEventListener('click', () => { ziel.zu = !ziel.zu; zeichnen(); });

  return {
    an() {
      wbKey = '';
      zeichnen();
      clearInterval(takt);
      takt = setInterval(senden, TAKT_MS);
    },
    aus() {
      if (!takt) return;
      clearInterval(takt);
      takt = null;
      send({ type: 'mentor_ende' });
    },
  };
}

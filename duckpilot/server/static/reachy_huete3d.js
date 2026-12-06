// NFC-Hüte auf Reachys Kopf (seit 0.59): Kochmütze, Krone, Piratenhut – einfache eigene Formen, kein Modell von Pollen.
// reachy3d.js setzt den Hut nach st.zubehoer.hut auf den Kopf (headRoll), zwischen die Antennen.
import * as THREE from './vendor/three.module.min.js';
import { stoff, teil } from './formen3d.js';

const OBEN = 0.068;                                   // Oberkante des Kopfs im Rahmen von headRoll

function kochmuetze(g) {
  const weiss = stoff(0xfafaf7, 'soft');
  teil(g, new THREE.CylinderGeometry(0.019, 0.019, 0.014, 32), weiss, 0, 0.007, 0);
  for (const [x, z, r] of [[0, 0, 0.017], [0.01, 0.01, 0.012], [-0.01, 0.01, 0.012], [0.01, -0.01, 0.012], [-0.01, -0.01, 0.012]]) {
    teil(g, new THREE.SphereGeometry(r, 20, 12), weiss, x, 0.024, z);
  }
}

function krone(g) {
  const gold = stoff(0xe2b33c, 'metal');
  teil(g, new THREE.CylinderGeometry(0.02, 0.019, 0.01, 32, 1, true), gold, 0, 0.005, 0);
  const farben = [0xc0283c, 0x2c5fb8, 0x2f9a5a];
  for (let i = 0; i < 6; i++) {
    const a = (i * Math.PI) / 3;
    teil(g, new THREE.ConeGeometry(0.0045, 0.012, 8), gold, 0.0195 * Math.cos(a), 0.016, 0.0195 * Math.sin(a));
    if (i % 2 === 0) teil(g, new THREE.SphereGeometry(0.0028, 12, 8), stoff(farben[i / 2], 'glass'), 0.021 * Math.cos(a), 0.005, 0.021 * Math.sin(a));
  }
}

function piratenhut(g) {
  const schwarz = stoff(0x232326, 'soft');
  const krempe = teil(g, new THREE.CylinderGeometry(0.034, 0.034, 0.004, 3), schwarz, 0, 0.004, 0);
  krempe.rotation.y = Math.PI;                         // Dreispitz: eine Spitze nach vorn
  teil(g, new THREE.SphereGeometry(0.018, 24, 12, 0, Math.PI * 2, 0, Math.PI / 2), schwarz, 0, 0.003, 0);
  const feder = teil(g, new THREE.SphereGeometry(0.006, 14, 10), stoff(0xd94a3a, 'soft'), -0.008, 0.02, 0.012, 0.5, 0, 0.6);
  feder.scale.set(0.5, 3.2, 0.5);
}

const BAU = { koch: kochmuetze, krone, pirat: piratenhut };

// Gruppe mit dem Hut (oder null für „kein Hut“ und Unbekanntes)
export function hutBauen(art) {
  const bau = BAU[art];
  if (!bau) return null;
  const g = new THREE.Group();
  g.position.set(0.004, OBEN, 0);
  g.scale.setScalar(1.3);                              // gut sichtbar, bleibt zwischen den Antennen
  bau(g);
  return g;
}

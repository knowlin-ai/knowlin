// Kamerabilder zu Aris Beispielen (seit 0.58, wie die zwei Kameras bei Hiwonders SO-ARM101: oben und am Greifer).
// Der Server merkt sich beim Aufnehmen je Takt die Ansicht (Gelenke, Werkbank – arm_bilder.py). Hier stellt die 3D-Szene
// jeden Takt nach, rendert beide Kameras klein (160 × 120) und schickt die JPEGs. Danach lädt der Export sie mit.
// Während des Renderns steht die Live-Ansicht kurz still; danach geht es weiter wie vorher.

const KAMERAS = ['oben', 'greifer'];

function alsJpeg(canvas) {
  return new Promise((ok) => canvas.toBlob((b) => {
    const r = new FileReader();
    r.onload = () => ok(String(r.result).split(',')[1]);
    r.readAsDataURL(b);
  }, 'image/jpeg', 0.85));
}

// Rendert alle fehlenden Bilder; `melde(text)` zeigt den Fortschritt. Gibt die Zahl der Beispiele mit Bildern zurück.
export async function bilderRendern({ scene, api, melde }) {
  const arm = scene.duck;
  if (!arm || !arm.istArm || !arm.kameras) throw new Error('Erst Ari im Simulator wählen');
  const liste = await api('/api/ari_lernen/ansichten');
  const offen = (liste.beispiele || []).filter((b) => !b.fertig);
  const canvas = document.createElement('canvas');
  canvas.width = 160; canvas.height = 120;
  const vorher = { paused: scene.paused, wahl: scene.kameraWahl, gelenke: { ...arm.current } };
  scene.paused = true;
  try {
    for (const [n, b] of offen.entries()) {
      for (const [takt, a] of b.ansicht.entries()) {
        const g = {};
        arm.head.joints.forEach((name, i) => { g[name] = a.j[i]; });
        arm.setJoints(g);
        arm.root.updateMatrixWorld(true);
        arm._werkbank(a.wb);
        for (const kamera of KAMERAS) {
          scene.kameraWahl = kamera;
          scene.snapshotPov(canvas);
          const r = await api('/api/ari_lernen/bild', 'POST', { id: b.id, takt, kamera, jpg: await alsJpeg(canvas) });
          if (!r.ok) throw new Error(r.fehler || 'Bild nicht gespeichert');
        }
        if (takt % 10 === 0) melde(`Kamerabilder: Beispiel ${n + 1} von ${offen.length}, Takt ${takt + 1} von ${b.takte} …`);
      }
    }
  } finally {
    arm.setJoints(vorher.gelenke);
    scene.kameraWahl = vorher.wahl;
    scene.paused = vorher.paused;
  }
  return (liste.beispiele || []).length;
}

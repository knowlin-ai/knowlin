// Ari lernt durch Vormachen (seit 0.38.64, Stufe A; Maintainer: „Ari zuerst“, „A, dann B“). Im Vormach-Fenster:
// Aufgabe wählen, Beispiele aufnehmen (deine Hand führt Ari, bis der Würfel in der Kiste liegt), lernen, selbst
// ausprobieren, als ZIP für LeRobot mitnehmen – oder auf den Hugging Face Hub laden (seit 0.42, Zwei-Klick, privat). Gerechnet wird auf dem Server (arm_lernen.py, arm_schule.py).

import { bilderRendern } from './ari_bilder.js';

export function initAriLernen({ $, api, toast, scene }) {
  const box = $('ari-lernen');
  if (!box) return { zeigen() {}, aus() {} };
  const text = $('ari-lernen-text');
  const knopf = {
    aufnehmen: $('ari-aufnehmen'), neu: $('ari-neu'), lernen: $('ari-lernen-los'), probieren: $('ari-probieren'),
    ueben: $('ari-ueben'),                                   // Stufe B: selbst üben (seit 0.41)
  };
  let poll = null;
  let stand = null;

  function optionen(sel, liste, wert) {
    sel.replaceChildren(...liste.map((n) => { const o = document.createElement('option'); o.value = n; o.textContent = n; return o; }));
    sel.value = wert;
  }

  function anzeigen(s) {
    stand = s;
    if (s.grund) { box.hidden = true; return; }
    box.hidden = false;
    optionen($('ari-wuerfel'), s.wahl.wuerfel, s.aufgabe.wuerfel);
    optionen($('ari-kiste'), s.wahl.kisten, s.aufgabe.kiste);
    const t = s.taetigkeit;
    knopf.aufnehmen.textContent = t === 'aufnahme' ? 'Aufnahme beenden' : 'Aufnehmen';
    knopf.probieren.textContent = t === 'ausprobieren' ? 'Anhalten' : 'Ausprobieren';
    knopf.aufnehmen.disabled = !!t && t !== 'aufnahme';
    knopf.probieren.disabled = (!!t && t !== 'ausprobieren') || (!s.gelernt && t !== 'ausprobieren');
    knopf.neu.disabled = knopf.lernen.disabled = !!t;
    if (knopf.ueben) {
      knopf.ueben.textContent = t === 'ueben' ? 'Üben anhalten' : 'Selbst üben';
      knopf.ueben.disabled = (!!t && t !== 'ueben') || (!s.gelernt && t !== 'ueben');
    }
    $('ari-wuerfel').disabled = $('ari-kiste').disabled = !!t;
    const u = s.gelernt && s.gelernt.geuebt;
    const g = s.gelernt ? `Gelernt: ${s.gelernt.geschafft} von ${s.gelernt.versuche} im Test${u ? ` (nach dem Üben, vorher ${u.vorher})` : ''}.`
      : 'Noch nichts gelernt.';
    text.textContent = [s.meldung, s.fortschritt, `${s.beispiele} eigene Beispiele. ${g}`].filter(Boolean).join(' ');
    $('ari-weiter').hidden = !s.beispiele && !s.gelernt;
    if ($('ari-weiter').hidden) $('ari-hub-box').hidden = true;
    clearTimeout(poll);
    if (t && !box.closest('[hidden]')) poll = setTimeout(laden, 700);   // solange etwas läuft, nachsehen
  }

  async function laden() {
    const s = await api('/api/ari_lernen').catch(() => null);
    if (s && s.ok) anzeigen(s);
  }

  async function tun(aktion, extra = {}) {
    const r = await api('/api/ari_lernen', 'POST', { aktion, ...extra }).catch(() => null);
    if (!r || !r.ok) { toast((r && r.fehler) || 'Keine Antwort', true); laden(); return; }
    anzeigen(r);
  }

  const aufgabe = () => tun('aufgabe', { wuerfel: $('ari-wuerfel').value, kiste: $('ari-kiste').value });
  $('ari-wuerfel').addEventListener('change', aufgabe);
  $('ari-kiste').addEventListener('change', aufgabe);
  knopf.aufnehmen.addEventListener('click', () => tun(stand && stand.taetigkeit === 'aufnahme' ? 'abbrechen' : 'aufnehmen'));
  knopf.neu.addEventListener('click', () => tun('neu_legen'));
  knopf.lernen.addEventListener('click', () => tun('lernen', { lehrer: $('ari-lehrer').checked }));
  knopf.ueben?.addEventListener('click', () => tun(stand && stand.taetigkeit === 'ueben' ? 'abbrechen' : 'ueben'));
  knopf.probieren.addEventListener('click', () => tun(stand && stand.taetigkeit === 'ausprobieren' ? 'abbrechen' : 'ausprobieren'));

  // Mit Kamerabildern (seit 0.58): erst die fehlenden Bilder im Browser rendern, dann das ZIP mit Bildern laden
  $('ari-export-bilder')?.addEventListener('click', async () => {
    const b = $('ari-export-bilder');
    b.disabled = true;
    try {
      const n = await bilderRendern({ scene, api, melde: (t) => { text.textContent = t; } });
      if (!n) throw new Error('Erst ein Beispiel aufnehmen – ältere Beispiele haben keine gemerkte Ansicht');
      const a = document.createElement('a');
      a.href = '/api/ari_lernen/export?bilder=1';
      a.download = '';
      a.click();
      text.textContent = 'Kamerabilder fertig – das ZIP lädt.';
    } catch (e) { toast(e.message || 'Bilder gingen nicht', true); }
    b.disabled = false;
  });

  // Hub: erster Klick öffnet das Kästchen, „Jetzt hochladen“ ist der zweite
  $('ari-hub').addEventListener('click', () => { $('ari-hub-box').hidden = false; $('ari-hub-los').focus(); });
  $('ari-hub-ab').addEventListener('click', () => { $('ari-hub-box').hidden = true; });
  $('ari-hub-los').addEventListener('click', async () => {
    const b = $('ari-hub-los');
    b.disabled = true;
    const r = await api('/api/ari_lernen/hub', 'POST', { bestaetigt: true, oeffentlich: $('ari-hub-oeffentlich').checked })
      .catch(() => null);
    b.disabled = false;
    if (!r || !r.ok) { toast((r && r.fehler) || 'Hochladen ging nicht', true); return; }
    $('ari-hub-box').hidden = true;
    toast(r.oeffentlich ? `Geteilt: ${r.repo} (öffentlich)` : `Hochgeladen: ${r.repo} (privat)`);
  });

  return {
    zeigen: laden,
    aus() {                                                   // Fenster zu: eine laufende Aufnahme gilt nicht mehr
      clearTimeout(poll);
      if (stand && stand.taetigkeit === 'aufnahme') tun('abbrechen');
    },
  };
}

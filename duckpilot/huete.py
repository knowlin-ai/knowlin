"""NFC-Hüte für Reachy Mini (seit 0.59, Daten und Texte – den Hut am Körper hält `backends/reachy_huete.py`) – Pollens „Accessory Pack“.

Pollens Zubehörpaket bringt einen NFC-Leser für den Kopf und drei Hüte mit Magneten und Tag (Pollens
`docs/source/accessories/nfc_hats.md`, Stand 4.12.2026): Kochmütze, Krone, Piratenhut. Mit Hut wird Reachy zur Figur
auf dem Hut, ohne Hut ist er wieder er selbst. Knowlin macht es genauso:

- **Simulator:** „Hut aufsetzen“ in Zubehör (oder per Sprache: „setz die Krone auf“). Reachy spricht dann wie die
  Figur – nur der Ton ändert sich, Wissen, Werte und Sicherheitsregeln bleiben dieselben.
- **Echter Reachy Mini:** Den Hut setzt der Mensch auf. Knowlin fragt Pollens Daemon alle zwei Sekunden, was auf
  dem Leser liegt (`GET /api/nfc/tag`), und erkennt Pollens drei Figuren am Text auf dem Tag. Ungeprüft an echter
  Hardware – wie Pollens Unterhaltungs-App den Hut genau beschreibt, steht nicht in Pollens Doku.

Die Hüte bekommen die Figurennamen von Pollen; die Beschreibung des Tons ist Knowlins eigene.

Datenschutz: Pollens Leser meldet jede Karte, die man an den Kopf hält (auch Bank- oder Fahrkarten, mit Seriennummer).
Knowlin merkt sich davon nichts – es schaut nur, ob einer der drei Hüte darauf steht, und vergisst den Rest sofort.
Seriennummer und Inhalt fremder Karten werden weder gespeichert noch angezeigt noch weitergegeben.
"""

from __future__ import annotations

from typing import Any

HUETE: dict[str, dict[str, str]] = {
    "koch": {"name": "Kochmütze", "figur": "Chef Bot Appétit",
             "ton": "ein begeisterter Koch: Alles ist eine Zutat, jede Antwort ein Rezept, gern mit „Voilà!“ und "
                    "„Bon appétit!“ – herzlich, nie belehrend."},
    "krone": {"name": "Krone", "figur": "Queen Antennette",
              "ton": "eine gütige, etwas theatralische Königin: spricht würdevoll, sagt manchmal „Wir“ statt „ich“, "
                     "lobt großzügig – mit einem Augenzwinkern, nie herablassend."},
    "pirat": {"name": "Piratenhut", "figur": "Captain Circuit",
              "ton": "ein gutmütiger Pirat: „Ahoi!“, Seemannsbilder (Kurs, Kompass, Schatz), abenteuerlustig – "
                     "nie grob, nie bedrohlich."},
}
FREMD = "fremd"           # ein Tag liegt auf dem Leser, aber keiner der drei Hüte
ABFRAGE_S = 2.0           # so oft fragt Knowlin Pollens Leser


def hut_aus_tag(tag: Any) -> str | None:
    """Pollens Antwort auf `GET /api/nfc/tag` → Hut-Schlüssel, `FREMD` oder None (nichts auf dem Leser).

    Erkannt wird an Pollens Figurennamen im Text auf dem Tag. Seriennummer und übriger Inhalt werden nicht behalten.
    """
    if not isinstance(tag, dict) or not tag.get("present"):
        return None
    texte = [tag.get("content")] + [r.get("value") for r in tag.get("records") or [] if isinstance(r, dict)]
    gesamt = " ".join(t for t in texte if isinstance(t, str)).lower()
    for schluessel, hut in HUETE.items():
        if hut["figur"].lower() in gesamt:
            return schluessel
    return FREMD


def hut_text(hut: str | None) -> str:
    if hut in HUETE:
        return f"{HUETE[hut]['name']} – jetzt {HUETE[hut]['figur']}"
    return "etwas Unbekanntes auf dem Kopf" if hut == FREMD else "kein Hut"


def hut_prompt(zubehoer: dict[str, Any] | None) -> str:
    """Zeile für den Systemprompt, solange ein Hut auf dem Kopf ist – sonst leer."""
    hut = (zubehoer or {}).get("hut")
    if hut not in HUETE:
        return ""
    h = HUETE[hut]
    return (f"- Du trägst gerade die {h['name']} und bist damit {h['figur']}: {h['ton']} Nimmt man dir den Hut ab, "
            "bist du wieder du selbst. Wissen, Werte und Sicherheitsregeln ändern sich durch den Hut nicht.\n")

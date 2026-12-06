# duckpilot – Architektur

Kurzer Lageplan für alle, die am Code arbeiten (auch für Claude). Ziel: an der richtigen Stelle anfangen,
ohne große Dateien ganz lesen zu müssen.

## Schichten

```
Oberfläche (server/static/*.js, eine Seite, ES-Module)
   │  WebSocket /ws (state 20 Hz, Ereignisse, Chat) + HTTP /api/*
Server  server/app.py  ── setzt zusammen ──  server/routes/<bereich>.py  (je Bereich register(app, runtime))
   │                                         server/security.py         (Herkunft, Host, Handys, Weiterleiter)
   │                                         server/startdiagnose.py    (Startfehler, Abweisung, Schleifenwächter; seit 0.38.66)
Laufzeit server/runtime.py: Runtime hält alles zusammen (Körper, Engine, Claude, Stimme, Training …)
   │
Gehirn   brain/agent.py (Claude, Tool-Use)  brain/tools.py (Werkzeuge)  brain/fallback.py (ohne Claude)
         brain/anbieter.py (andere KI: OpenAI-kompatibel, seit 0.35)  brain/local.py (Ollama)  brain/memory.py (Gedächtnis)  brain/usage.py (Tokenzähler)
   │
Erfahrung brain/erfahrung.py (assoziatives Netz)  erfahrung_service.py (Quellen, Rahmen, Prägung, für Claude)
   │
Bewegung motion/engine.py (20 Hz, Sicherheit, Warteschlange)  motion/behaviors.py (Verhalten)
         motion/stabilizer.py (Kopf ruhig)  motion/mood.py, character.py (Gefühle, Leerlauf)
         motion/tanz.py (Tanzen im Takt, nach Gehör)  choreo.py (Tanzplan, Teile, Speichern – Kern)
         musik_struktur.py (Teile und Wiederholungen aus dem Klangbild je Takt – Kern)
         knowlets.py (Pakete packen/prüfen, nur Daten – Kern)  knowlet_hub.py (Hugging Face – Basis)
   │
Körper   backends/sim.py (einfach)  backends/physics.py (MuJoCo + Pollens Policies)  backends/robotd.py (echt)
         backends/wonderduck_physik.py (MuJoCo + Hiwonders Modell und Lauf-Policy, Profil in physics/core.py)
         backends/reachy*.py (Reachy Mini: Simulator, Pollens Daemon)  backends/open_duck.py (Open Duck Mini v2)
         backends/begleiter.py (weitere Enten im Simulator)  backends/lerobot.py (LeRobot-Roboter, seit 0.38.35)
         backends/so101.py (SO-101-Arm im Simulator, seit 0.38.47)  backends/stackchan.py (Stack-chan im Simulator, seit 0.38.58)  backends/bittle.py (Bittle X, seit 0.38.59)  backends/tischplatz.py (Tischroboter: Reachy, SO-101)
         arm.py (Arm-Haltungen und -Gesten in Grad – Basis)  arm_kinematik.py (SO-101: Spitze, Greifhaltung – Basis)  arm_huelle.py (Fühlpunkte auf Greifer und Backe, erzeugt von tools/arm_huelle_erzeugen.py – Basis, seit 0.38.55)  mentor.py (Vormachen: Handpunkte → Ziel der Greiferspitze – Basis, seit 0.38.57)
         backends/werkbank.py (Werkbank des SO-101: Würfel, Kisten, Greifen und Ablegen, seit 0.38.48)
         arm_lernen.py (Ari lernt durch Vormachen: Beobachtung, Lehrer, kleines Netz, Prüfen – Lab, seit 0.38.64)
         arm_schule.py (Aufnehmen, Lernen, Ausprobieren in der App – Lab)  arm_export.py (ZIP für LeRobot – Lab)  arm_bilder.py (Kamerabilder oben/Greifer, seit 0.58 – Lab)
         werkbank_auftrag.py (Aufträge als Daten: Regeln, Prüfung, eigene merken – Basis, seit 0.38.54)
         backends/werkbank_spiel.py (Tic-Tac-Toe an der Werkbank, seit 0.38.54)  backends/werkbank_weg.py (freier Weg: tastet jede Bewegung mit der Hülle ab, seit 0.38.55)
         gemeinsames Interface: api.py (DuckBackend, DuckState, Perception)
         Körperschnittstelle 1.0: koerper.py (Profile, Wortschatz, Erweiterungen per Entry Point „knowlin.koerper“),
         koerper_pruefung.py (Pflichten P1–P9) – Spezifikation docs/koerper-schnittstelle.md
```

### Schnitt der Suite Knowlin (seit 0.33, intern)

duckpilot ist das Enten-Modul der Suite Knowlin (Microduck, Open Duck Mini); stationäre Roboter (Reachy Mini) laufen
unter dem Codenamen **deskpilot**. Beides ist vorerst eine Benennung – der Code liegt gemeinsam im Paket `duckpilot`,
die Körper unterscheidet `config.modul`. Jedes Modul gehört zu einer Schicht – festgelegt in
`duckpilot/schichten.py`, geprüft von `tests/test_schichten.py` (auch Importe in Funktionen):

| Schicht | Was | Darf nicht importieren |
|---|---|---|
| Kern (Gehirn) | brain/, Stimme, Erfahrung, Alltag, Personen, Handy, MCP | Körper |
| Motorik (Kleinhirn) | motion/, `api.py`, Gelenke, Beschwerden, Laser | Kern, Lab, Körper |
| Lab (Trainingshalle) | physics/, Training, Kaggle, Lernschleife, Parcours, Akrobatik, Stoßreihe, Kollision, Ari lernt (arm_lernen, arm_schule, arm_export) | Kern |
| Körper (Microduck) | backends/, modell/, Pflege, Kamera/Enten-Erkenner, Skill-Pakete der Microduck | Kern |
| Basis / Verbindung | Einstellungen, Hub, Hilfen / Server, Routen, Laufzeit, Start | – |

Die Laufzeit ist nach Bereichen geteilt: `server/runtime.py` (Zusammenbau, Zustand, Fenster),
`runtime_gespraech.py` (Chat, Sprache, Blick, Laser, Personen, NFC), `runtime_kern.py` (Schlüssel, Handy, Stimme),
`runtime_lab.py` (Physik laden, Parcours, Training), `runtime_reachy.py`, `runtime_eigenstaendig.py`. Die Bewegung
ebenso: `motion/behaviors.py` (Verhalten), `motion/choreografie.py` (Keyframes und Gesten-Kataloge, über `behaviors`
weitergereicht), `motion/hilfen.py`. Die Oberfläche: `static/app.js` setzt nur noch zusammen (Verbindung, Bereiche,
Zustand, Gespräch, Bühne); jeder Bereich ist ein eigenes Modul, z. B. `einstellungen_ui.js`, `kopfleiste.js`,
`tricks_seite.js`, `gedaechtnis_ui.js`, `ereignisse.js`, `kachel.js`, `touchfahren.js`; gemeinsame Helfer
(`$`, `el`, `css`, `toast`, `REDUCED`) in `static/ui.js`.
Neues Modul → in `schichten.py` eintragen.

Ausweichen: `motion/ausweichen.py` (Ausweicher) – Hindernisgedächtnis (ToF-Punkte 4 s, 3-cm-Raster, nur Quelle
„sim“; am Roboter vorerst die drei Sektoren), freie Richtung bis ±90°, Umlaufen, Festsitzen. Die Engine ruft es jeden
Takt in `_obstacle_reflex` für alle Verhalten und die Handsteuerung auf; es lenkt und bremst nur, schneller wird nichts.

Physik und Lernen: `physics/` (core = MuJoCo, params = Zahlen aus Pollens robotd (Glättung, Ausgabe-Faktor),
policies, practice = Üben, twist = Totzone, course = Parcours,
lernen = PPO am PC, acrobatics). Skill-Pakete: `skills/`. Stimme: `voice/`.

## Regeln, die überall gelten

- **Not-Aus wartet auf nichts** (seit 0.38.63): Die Oberfläche schickt alles über eine WebSocket-Verbindung; der
  Server arbeitet die Nachrichten je Verbindung der Reihe nach ab (`routes/verbindung.py`), nur `stop` läuft sofort
  daneben, und was davor bestellt und noch nicht dran war, verfällt. Test: `test_not_aus_wartet_nicht_auf_ein_langsames_werkzeug`.
- **Die Oberfläche sagt, warum sie nicht verbindet** (seit 0.38.66): Statische Dateien haben einen festen Typ je
  Endung (`server/app.py` `FESTE_TYPEN`, `FesteTypen`) – nie aus der Windows-Registry; das ETag unter `/static` trägt die
  Version (`security.py`). Das Start-Paket eines Fensters schließt bei einem Fehler nie die Verbindung, sondern schickt
  `startfehler`. `static/startwaechter.js` bleibt ein klassisches Skript ohne Importe. Tests: `tests/test_startdiagnose.py`.
- **Gelerntes steuert nur über die geprüften Wege** (seit 0.38.64): Ari führt ein gelerntes Netz Takt für Takt über
  `nachmachen` aus – dieselbe Reichweiten- und Wegprüfung wie beim Vormachen. Jeder Stopp und der Not-Aus beenden es im
  nächsten Takt (`arm_schule.py`, Marke aus `engine.estop_at`/`stopped_at`); nur im Simulator, nie am echten Arm.
- **Nur zeigen, was der Körper kann** (seit 0.38.64): Oberfläche (`ohne-<eigenschaft>`, `braucht-…`), Werkzeuge
  (`fehlt_dem_koerper`) und der Text für die KI (`DuckAgent._system`) richten sich nach `eigenschaften()` und den
  Skills – z. B. ohne Kamera kein Blick, Laser und „Folg mir“, ohne Schnabel kein Aufheben und kein Gefieder putzen,
  Entenregeln nur für Enten. Test: `tests/test_koerper_abgleich.py`.
- **Sicherheit vor allem:** Not-Aus gewinnt immer und macht seit 0.38.24 **sofort stromlos** (`MotionEngine.not_aus` →
  `backend.relax()`: robotd `robot.relax`, Reachy `motors/set_mode/disabled`, Simulatoren und Gäste-Enten ebenso;
  Claudes `stop`-Werkzeug und interne Stopps halten nur an). Nach einem Not-Aus steht oder setzt sich eine Weile nichts
  von selbst – Standard 120 s, einstellbar über `MotionEngine.sperre_s`/`notaus_gesperrt()` von 15 s bis 10 min (bis
  0.38.33 nur länger; seit 0.38.34 auf Entscheidung des Maintainers auch kürzer, `ESTOP_MIN_S`). Aufstehen auf Befehl geht
  jederzeit, nie hochgehoben; danach wahlweise „still“, bis der Mensch die Verkörperung anspricht). **Nach einem Sturz steht sie selbst wieder auf** (Entscheidung des Maintainers, 0.28 – bei der Größe der
  Microduck keine Verletzungsgefahr), aber erst nach dem **Stopp-Fenster** (`EngineConfig.recover_delay`, 3 s):
  Ereignis `stopp_fenster`, die Oberfläche öffnet kurz das Mikrofon, „Stopp“ wirkt wie der Not-Aus und sie bleibt
  liegen. Bis dahin liegt sie in der Physik weich (Stärke 0,25, `PhysicsBackend._recover_ok`); dann wie robotd
  0,6 s Rampe in die Grundstellung (0,8), Policy von vorn, VelStand mit Befehl 0 – nach 6 s ohne Erfolg wieder weich
  liegen, der Reflex versucht es erneut (`PhysicsCore.start_pose`). Ein Not-Aus beim Aufrichten legt sie sofort
  wieder hin. Nach Purzelbaum und Tricks gibt es eine **Landephase** (`PhysicsBackend._landing`): bis sie 0,3 s
  aufrecht steht (höchstens 3 s), schweigen Kopf ruhig und Kopfbefehle. Hochgehoben bewegt sie sich nicht,
  bis sie wieder abgesetzt ist; in Ruhe (stromlos) steht sie nicht auf. Der Hindernis-Reflex bleibt an, außer ein
  Verhalten will bewusst nah heran (Ball, Socke).
- **Kollisionsmodus ist Spiel:** Stöße, Würfe und die Maus-Hand (`physics/kollision.py`, nur Simulator mit Physik,
  nie am Roboter; die Hand kommt über den WebSocket, `Runtime.ws_extra`)
  tragen `kollision: true` an Sturz, Anstoßen und Aufstehen. Stimmung, Erfahrungsnetz und Pannen-Protokoll lernen
  daraus nichts – höchstens ein kurzer Schreck. Jeder Reiz wird eine Trainings-Episode (`<daten>/kollision/`).
  Beschweren darf sie sich trotzdem (`protest.py`): ab und zu ein Quak, eine Kopfgeste (ohne Körperhaltung) oder
  ein kurzer Satz – als Ereignis `protest` mit `kollision: true`, nie im Stopp-Fenster, nie nach Not-Aus,
  abschaltbar (`kollision_protest`).
  Die **Stoßreihe** (`physics/stossreihe.py`, `stossreihe_service.py`, Karte unter Lernen → Training) stößt eine
  unsichtbare Ente in eigener Welt und eigenem Rechenprozess (Raster 8 × 3 × 2) und schreibt ein Profil
  (`<daten>/kollision/profile/`) plus Episoden mit `quelle: "reihe"` – an Stimmung und Beschwerden vorbei, nur am
  PC (`/api/kollision/reihe…` in `remote.PC_ONLY`), nie über MCP.
- **Controller fürs Handy** (`static/controller.js`): fährt nur über `drive` (verfällt nach 0,35 s – Funkloch oder
  Daumen weg = stehen), Kippen nur mit Totmann, Tasten nur Bewegung/Ausdruck/Laute. Vibrieren hängt an `state.ruck`
  (Physik: Anstieg der Kontaktkraft von außen, `PhysicsBackend.ruck_melden`) und an `fall`/`bump` – Erschütterungen
  sind bewusst **kein** Ereignis, sonst flutet das Ereignisprotokoll Claudes Lagebild.
- **Bezahlte Trainings** nur nach zwei Klicks des Menschen. Kostenlose (PC, Kaggle) darf Claude starten.
- **Geheimnisse** (API-Schlüssel, HF-, Kaggle-Token) nur im Tresor des Betriebssystems, nie in Dateien.
- **Personen und Gesichter:** nur angelernte Personen mit Einwilligung, nur auf dem PC, nur Merkmalsvektoren.
  Unbekannte werden nie gespeichert. „Wer ist da“ bekommt nie ein Handy (`remote.PC_ONLY*`).
- **Hintergrund-Aufgaben** mit `aio.spawn(...)`, nie mit einem nackten `asyncio.ensure_future` (wird geprüft).
- **Fremdtext** (Hub-Beschreibungen, Webseiten) geht nur als Daten an Claude, nie als Anweisung.
- **Fremde Werke mit Einschränkungen** (Pollens CC-BY-NC-SA-Meshes und alles daraus Gebaute) liegen nie im Paket
  der öffentlichen Fassung: `duckpilot/modell` lädt sie vom festen Stand der Originalquelle (Prüfsummen) und baut
  auf dem PC. Neue Quellen in `NOTICE` und unter „Über“ eintragen; `tools/export_public.py` prüft vor GitHub.

## Wo kommt etwas Neues hin?

| Neues … | Datei | Muster |
|---|---|---|
| Neuer Körper (Roboter) | eingebaut: Profil in `koerper.py` + Fabrik `backends/__init__.py:baue_<name>`; fremd: eigenes Paket mit Entry Point `knowlin.koerper` (Vorlage `examples/knowlin-koerper-vorlage`) | Fähigkeiten nur aus dem Wortschatz; `python -m duckpilot.koerper_pruefung <id>` muss bestehen; nie `config.modul == "…"` im Kern abfragen, sondern `eigenschaften()` |
| Verhalten (über Sekunden) | `motion/behaviors.py` | Klasse mit `tick(st, dt) → Command`, `describe()`; Kanäle angeben |
| Werkzeug für Claude | `brain/tools.py` | Eintrag in `TOOLS` + Zweig in `_dispatch`; ggf. `brain/local.py` LOCAL_TOOLS, `fallback.py` |
| HTTP-Endpunkt | `server/routes/<bereich>.py` | in `register(app, runtime)`; neues Modul in `routes.MODULES` eintragen |
| Einstellung | `config.py` + `settings.py` EDITABLE + Oberfläche `data-set="…"` | live übernehmen in `Runtime.apply_settings` |
| Oberflächen-Bereich | `server/static/<bereich>.js` | `export function initX(h)`; Helfer aus `ui.js` importieren, Zustand über Getter (`getConfig`) – keine globalen Variablen, `app.js` nur verdrahten |
| Markup eines Bereichs (seit 0.38.39, A2) | `server/static/teile/<bereich>.html`, im Gerüst `index.html` als `<!--#teil <bereich>-->` | ≤ 40 KB; der Server setzt die Seite zusammen (`server/oberflaeche.py`); Tests lesen sie mit `seite()`, nie `index.html` direkt |
| Stile eines Bereichs (seit 0.38.39, A2) | `server/static/bereiche/<bereich>.css`, nach `style.css` eingebunden | ≤ 40 KB; nur Klassen dieses Bereichs; Tests lesen alle Stile mit `stil()`; beim Verschieben mit `tools/oberflaeche_vergleich.py` vorher/nachher prüfen |
| Auslöser von außen (NFC-Tag, später robotd) | `nfc.py` + `Runtime.nfc_touched` | Satz → `Runtime.chat` (alle Sicherheitsregeln) |
| Werkzeug auch für andere Programme | `mcp_server.ALLOWED` | nur Bewegung/Ausdruck/Status – nie Personen, Kamera, Gedächtnis schreiben, Training |
| Datei von einer Originalquelle | `modell/quellen.json` + `ModellStore` | fester Stand, sha256 je Datei; Bau im Datenordner, nie im Paket |
| Viele Figuren auf einmal (Trainingsfeld) | `static/trainingsfeld.js` (`bildbogen`) | volles Modell einmal in allen Gangphasen und Blickrichtungen als Bildbogen gezeichnet, im Feld als ausgerichtete Bilder |
| Sicherungspunkte, Zurücksetzen, Export | `sicherungspunkte.py` (Dateien) + `server/sicherung.py` (neu laden) + `/api/sicherung` | täglich und vor jedem Zurücksetzen automatisch; nie Personen, Schlüssel, Einstellungen |
| Wahrnehmung (Ding) | `Perception.objects` | `{name, art, entfernung_m, richtung_grad}` – Sim und Roboter liefern dasselbe Format |
| Text in der Oberfläche oder in Notizen | `i18n/de.json` (+ `en.json`) | `t("bereich.schluessel", **werte)` in Python, `t()` aus `static/i18n.js` oder `data-i18n="…"`; Deutsch ist Grundsprache, Lücken fallen darauf zurück (seit 0.33) |
| Text der Oberfläche auf Englisch | `i18n/ui_en.json` | deutscher Text → Englisch; `#` = Zahl, `*` = Name; `python tools/i18n_texte.py` zeigt Lücken; `translate="no"` schützt einen Bereich (seit 0.34) |
| Geplante Funktion (Kachel) | `geplant.py` GEPLANT | (Version, Name, ein Satz); bei jedem Release mit dem Releaseplan abgleichen |
| Fähigkeit mit Vorbedingung, Ergebnisprüfung, Plan B | eigene Datei in `motion/` (z. B. `apportieren.py`, `schuss.py`, `purzelbaum.py`, `erkunden.py`) | innere Verhalten über `_use(b)` + `b._step`; ehrliches Ergebnis, `failed = True` bei Ablehnung; ab 0.38 gemeinsame Grundklasse (siehe `docs/befund-architektur-design.md`) |
| Teamarbeit der Begleitenten (Aufräumen, Suchen, Ballspiel) | `motion/team.py` (Auftrag), `motion/ballspiel.py` | Unterklasse von `Auftrag` mit `regel(e)`; je Schritt `schritt(dt)`, wenn nötig; Hauptente über ein eigenes Verhalten; Not-Aus beendet über `Schwarm.auftrag_stopp` |
| Hirnaktivität (Galaxie, Netz) | `static/hirn.js` (Ablauf, Kamera, Tasten, Aufnahme) + `static/hirn_galaxie.js` (Nebel, Sterne, Staub – ohne Zustand) | neue Art: `ARTEN` und `NEBEL_NAME` in `hirn_galaxie.js`; Aufnahmen nie mit Namen von Personen |
| Tagesrückblick (Tagebuch) | `tagebuch.py` (Tage, Momente, Sätze ohne KI) + Haken `ErfahrungsNetz.beim_erleben` + `brain/tools_erinnern.py` + `static/tagesrueckblick.js` | nie Sätze vom Sprachmodell; vom Handy ohne Personen; „Alles vergessen“ leert mit |
| Weltbild (wo Dinge meistens liegen) | `sichtungen.py` (`plaetze`, `glaube`, `weltbild`, `beim_umzug`) | nur Dinge und Möbel, nie Menschen; Umzug → Erlebnis im Netz (`Runtime._ding_umgezogen`) |
| Gesicht folgen („Schau mich an“) | `modell/gesicht.py` + `gesicht_quellen.json`, `server/routes/schau.py`, `motion/schau.py`, `static/schau.js` | Laden nur auf Klick, sha256 je Datei; im Browser auswerten, nur Blickrichtung an den Server; nur am PC; Körper mit `kopf` + `kamera` |
| LEDs und Gesichter (Stack-chan) | `backends/stackchan.py` (`licht`, `lichttanz`, `AVATARE`), `brain/tools_licht.py`, `static/stackchan_gesichter.js` | Eigenschaft `led`; neues Gesicht: Zeichner in `ZEICHNER` + Wert in `settings.py` `avatar` |
| Wetter | `wetter.py` (Open-Meteo, Sätze ohne KI) + `brain/tools_gespraech.py` + Einstellung `wetter_ort` | nur auf Nachfrage, nur Stadt und Koordinaten nach außen; nie Standort ermitteln; Offline-Modus achten |
| Ins Wort fallen | `static/ins_wort.js` (`Pegel` rein rechnend, `Unterbrecher` im Browser), verdrahtet in `app.js` `vorlesen` | nur nach gesprochener Eingabe, nur am PC, nur Lautstärke; Einstellung `ins_wort_fallen` |
| Selbst einschlafen (Reachy, Stacki) | Backend: `angesprochen()`, `schlaeft()`, beim Daemon `_muede()` | Leerlauf-Gesten zählen nicht als Ansprache; nach dem Not-Aus nie von selbst wecken |
| Vorgemachtes als Auftrag (Mentor 2) | `mentor_auftrag.py` (`Beobachter`, rein rechnend) + `Runtime._mentor_hand` + `server/routes/mentor.py` | Schritte nur aus Werkbank-Ständen, nie aus Bildern; Auftrag über `werkbank_auftrag.speichern` |
| Spiele für jeden Körper | `ente_sagt.py`, `verstecken.py` (reine Logik) + `motion/elfmeter.py` (mit `GezielterSchuss`) + `server/routes/spiel.py` (`/api/spiel/…`, Meldungen `spiel_alle`) + `static/spiele_alle.js`, Teil `teile/spiele.html`; Simulator: `tor_aufstellen`, `ball_hinlegen`, `DuckState.spielfeld` | Nach Not-Aus startet kein Spiel mit Bewegung; Freude nie während der Sperre; Zielecke erst nach dem Schuss; Vorhang verdeckt nie den Not-Aus |
| VR mit der Quest | `static/vr.js` (WebXR immersive-ar, Hit-Test) + `portraet3d.figurFuer` + Ereignis `knowlin:state` | Nur sicherer Kontext; Greiftaste = Not-Aus; laufen über `go_to`, anstupsen über `beruehren`/`absicht`; nicht mit Brille geprüft |
| Tanzen für jede Bauart | `motion/tanzstile.py` (Wortschatz je Bauart) + `koerper.tanzstil` (aus Familie/Fähigkeiten) + `motion/koerper_tanz.py` (`musik_tanz`, `gehoer_tanz`) + `tanz_schritt`/`tanz_ende` im Körper | Nie über den Namen; Arm nur ohne Würfel und mit freiem Weg (`werkbank_weg`); Hund nur Tricks am Platz; Not-Aus beendet sofort |
| Bello lernt laufen | `physics/bello.py` (MuJoCo-Modell, ARS) + `bello_schule.py` (Faden, `bello_gang.json`) + `/api/bello` + Gangart „gelernt“ in `backends/bittle.py` | Nie schlechter (neue Prüfläufe), Tempo bis Petois Trab, Servotempo begrenzt; Starten nur am PC |
| Smart Home und Haushalt | `haus.py` (Freigabe `ARTEN`/`DIENSTE`, `HomeAssistant`, `HueBridge`, `Haus`, `befehl`) + `brain/tools_haus.py` (Werkzeug `haus`) + `server/routes/haus.py` (`/api/haus/…`, Heimkehr-Wächter) + `motion/haushalt.py` (`VorDemSauger`, `Heimkehr`, `Rundgang`; seit 0.46 Räume als Punkte `raum_von` und `LichtFolgt`) + `static/haus.js`, Teil `teile/haus.html` | Nie Schlösser, Alarm, Heizung, Rollläden, Garagentore, Steckdosen – neue Gerätearten nur nach Entscheidung des Maintainers in `ARTEN`; Szenen nur, wenn sie ausschließlich Licht schalten; Adressen nur lokal (`lokale_adresse`); Token nur im Tresor; Einrichten nur am PC; in der Sperre kein Sauger, kein Aufräumen, kein Rundgang, keine Heimkehr; Licht folgt schaltet nur selbst Eingeschaltetes aus |
| Zubehör der Microduck (seit 0.47) | `backends/zubehoer.py` (`ZubehoerMixin` im `SimBackend`: Rollen, geduckt) + `rennen.py` (`STRECKE`, `Zeitfahren`, `Bestzeiten`) + `motion/rennfahrt.py` (`Rennfahrt`) + `traum.py` (Polaroid aus dem Tagesrückblick) + `brain/tools_zubehoer.py` (Werkzeug `zubehoer`, Sätze ohne Sprachmodell) + `server/routes/zubehoer.py` (`/api/zubehoer/…`) + `static/zubehoer.js`, `static/rollen3d.js`, Teil `teile/zubehoer.html`; Leistungsmodus `static/leistung.js` | Nur, wo `Koerper.zubehoer` es nennt und der Körper `rollen_anlegen` hat (`fehlt_dem_koerper`); Not-Aus auf Rollen = sofort Stillstand; anklemmen nur im Stand; kein Rennen in der Sperre, hochgehoben oder gestürzt; Traum nur aus dem Tagesrückblick, Personen nur am PC |
| Choreografie zum Ziehen (seit 0.51) | `static/tanz_ziehen.js` (`zielIndex`, `verschieben`, `einfuegen`, `treffer`, `initZiehen`) + Anbindung in `tanz.js` (`neuTakten` ab dem Start) + Palette in `teile/tanz.html` | Schritte bleiben lückenlos; Server prüft wie immer (`choreo.pruefe`) |
| Nachschlagen und Routinen in Knowlets (seit 0.51) | `nachschlagen.py` (Wikipedia, Einstellung `websuche`) + `brain/tools_wissen.py` (Werkzeug `nachschlagen`, Sätze ohne Sprachmodell) + Schritt „wissen“ mit `thema` in `routinen.py`/`skills/alltag.py` + `routinen/*.json` in `knowlets.py` | Standard aus; nur der Suchbegriff geht raus; Knowlet-Routinen nur feste Schritte, kommen pausiert an |
| Aufmerksamkeit suchen (seit 0.50) | `motion/aufmerksamkeit.py` (`AufmerksamkeitSuchen`, `haltepunkt`) + Angebot „aufmerksamkeit“ in `motion/eigenstaendig.py` (`Lage.zu_dir`) + `runtime_eigenstaendig.aufmerksamkeit_ziel`/`betrachter_setzen` (WS `betrachter`) + `static/betrachter.js`; Einstellung `aufmerksamkeit` | Nur über die Sperren von `eigenstaendig.sperre`; nur Simulator (`ort`); nach 15 min Stille, höchstens alle 45 min; nie Sprache (Antrieb „Nähe“) |
| Knowlin Lab als Bereich (seit 0.50) | `lab_bereich.py` (`LERNWEGE`, `kann` nach Profil, `pruefen`, `QuestRaum`) + `routes/lab.py` (`LabDienst`, `/api/lab…`, Zimmer in `world_model`, auch nach Körperwechsel über `_wire`) + `static/lab_seite.js`, Teil `teile/lab.html`, `static/vr_raum.js` (plane-detection) | Zimmer nur im einfachen Simulator, nicht in der Sperre, nicht in Fahrt; nur Maße, keine Bilder |
| Ablauf-Baukasten und Duck Cards (seit 0.49) | `ablauf.py` (`pruefen`, `aus_karten`, `als_karten`, `Ablaeufe`) + `routes/ablauf.py` (`AblaufDienst`, `/api/ablauf…`, WS `ablauf`) + `brain/tools_ablauf.py` (Werkzeug `ablauf`, Sätze ohne Sprachmodell) + `static/ablauf.js`, Teil `teile/ablauf.html`, `static/vendor/aruco36h11.js` (AprilTags im Browser) | Ein Ablauf ist nur Daten (feste Arten, 60 Schritte, 3 Ebenen); jeder Schritt über die Werkzeuge mit `fehlt_dem_koerper`; kein Start in der Sperre, Not-Aus bricht ab; nur Kartennummern und Lagen, kein Bild |
| Mentor als Modul und Marionette (seit 0.48) | `mentor_ziele.py` (`Lernziele`, `gelernte_ziele`, `ueberblick`) + `routes/mentor.py` (`/api/mentor…`) + `marionette.py` (`lage_aus`, `Marionette`, `Bewegungen`) + `motion/nachspielen.py` + `routes/marionette.py` (`MarionetteDienst`, WS `marionette`/`marionette_ende`) + `static/mentor_seite.js`, Teil `teile/mentor.html`, `static/vr_vormachen.js`; Reiter in `static/gruppen.js` | Kopf nur bei `kopf` in `eigenschaften()`; in der Sperre und stromlos folgt nichts; Not-Aus beendet Führen/Aufnahme/Nachmachen; nur drei Zahlen bzw. 21 Handpunkte, keine Bilder |
| Routinen (Alltag) | `routinen.py` (Prüfen, `faellig`, rein rechnend) + `Planner.add_routine`/`routinen_faellig` + `AlltagService.routine` | Schritte nur aus `SCHRITTE`; nie Haus-Geräte; Bewegung nur über `_darf_bewegen` (Not-Aus, Sturz, hochgehoben) |
| Kalender-Abo (lokale .ics) | `kalender_abo.py` + `AlltagService.step` (jede Minute) + `/api/alltag/abo` | Pfad nur am PC (`remote.PC_ONLY`); nach außen nur der Dateiname; löscht nur Termine mit `quelle = "abo"` |
| Aris Beispiele auf den Hub | `ari_hub.py` + `/api/ari_lernen/hub` | Zwei-Klick, privat als Standard, Schlüssel aus dem Tresor; nur flache Pfade aus dem Export |
| Ari übt selbst (Stufe B) | `arm_ueben.py` + `ArmSchule.ueben` / Eingriffe in `ArmSchule._ausprobieren` | nur im Simulator; behalten nur bei mindestens gleicher Quote (feste Prüflagen) |
| Karte von oben (Zoom, Zeichnen) | `static/kartenzoom.js` | `KartenZoom(canvas, neu)` + `ansicht(cx, cy, s, w, h)`; Zellen mit `zeichneZellen`, Raster mit `zeichneRaster` |
| Meldung, wenn das Fenster nicht verbindet | `static/startwaechter.js` (klassisches Skript, kein Modul) + `server/startdiagnose.py` + `/api/startdiagnose` | neue Ursache: Befund in `befund()` und Text in DE/EN; im Start-Paket nie die Verbindung schließen |
| Absicherung „angekündigt, aber nicht ausgeführt“ | `brain/zusage.py` | neue Vorführung in `VORFUEHRUNG` und `ERFUELLT` eintragen (seit 0.37.14) |
| Nur im Simulator (Szene zurücksetzen, Fassung der Policy) | `backends/sim.py` (+ `physics.py`) | Werkzeug prüft `eigenschaften()` (z. B. „zuruecksetzen“) und lehnt am Roboter ehrlich ab |

## Gestaltungsregeln (Oberfläche aus einem Guss)

- **Carbon konsequent:** Werte nur als Token aus `ds/tokens.css` – Abstände `--spacing-01 … -13` (Carbon-Namen und
  -Werte), Schrift `--t-*` (kleinster Grad 12 px), Schnitte 300/400/600, Farben nur über Bedeutungs-Tokens
  (Grundwerte `--p-*` nie außerhalb von `tokens.css`), Dauern `--duration-*` (Carbon fast/moderate/slow), Kurven
  `--ease-*` (`linear` nur für Ladekreise und Werte, die live folgen), Symbole 16/20/24/32 px, Bedienelemente
  32/40/48 px. Der Test `test_css_uses_only_carbon_values` hält das fest.
- **Bewusste Abweichungen von Carbon (duckpilot-Ebene):** Schnabel-Orange als einziger Akzent statt Blau; Radien
  nach Rang (`--r-control` 6, `--r-card` 8, `--r-sheet` 10, `--r-duck` 14 px) statt eckig; Konturen statt Schatten
  (Schatten nur `--shadow-float` für Schwebendes); der Not-Aus als einzige plastische Stelle.
- **Raster (Carbon 2x Grid):** jede Seite ist `.page > .page-inner`; Seitenraster sind `.grid`. Umbruchpunkte nur
  nach Carbon (Fenster): sm < 672, md 672, lg 1056, xlg 1312, max 1584 px. Spalten 4 / 8 / 16, Abstand 16 px
  (narrow gutter), Rand 32 px (sm 16 px). Fließend bis 1584 px samt Rand, darüber mittig; die Reiter stehen auf
  derselben Kante. Unter lg wird die Leiste zur Leiste unten (UI Shell). Kacheln belegen ganze Spalten, nie
  „Mindestbreite, so viele wie passen“. Muster: `.grid--halves`/`.g-half` (8/4/4), `.grid--tiles` (4/4/4),
  `.grid--tiles-sm` (4/2/2), `.g-main` + `.g-side` (10 + 6, darunter übereinander), `.g-nav` + `.g-content`
  (3 + 13 ab xlg, 4 + 12 ab lg, darunter ohne Sprungleiste). Kacheln einer Reihe gleich hoch; eine einzelne letzte
  Hälfte geht über die ganze Breite. Eigene kleine Raster nur innerhalb einer Kachel. Die Seite „Designsystem“
  zeigt das Raster live.
- **Barrierefreiheit (WCAG 2.2 AA, BITV 2.0 / EN 301 549):** Sprunglink „Zum Inhalt“, Fenstertitel je Seite,
  Überschriften lückenlos (fehlt ein sichtbarer Titel: `.sr-only`), keine Landmarken in Landmarken, jede
  Zeichenfläche (`canvas`) mit `role="img"` und Beschriftung, jede Funktion auch per Tastatur (3D-Ziehen hat Regler
  oder Tasten daneben), Text ≥ 4,5 : 1 und Bedienelemente ≥ 3 : 1 (Felder mit Unterkante `--border-strong`),
  Zielgrößen ≥ 24 px, bei 320 px kein waagrechtes Scrollen der Seite, scrollbare Bereiche fokussierbar,
  Meldungen über `aria-live`, Bewegung folgt `prefers-reduced-motion`, Kontrastmodus (`forced-colors`) bekommt
  echte Ränder. Nach Änderungen an der Oberfläche den axe-Lauf wiederholen.
- **Seite:** ein Satz als Einstieg (`.page-head p`), längere Erklärungen zugeklappt darunter (`details.explain`).
  Danach Abschnitte (`.section-head` mit h3 20 px) oder Kacheln.
- **Kachel:** Titel immer 16 px halbfett, keine Kachel in einer Kachel. Mehrere Schalter als Zeilen (`.set-rows`).
- **Text:** Fließtext 14 px, Hilfe 12 px grau (`.field-help`), höchstens eine Zeile – sonst `details.explain`.
- **Farbe:** gewählt/an = Schnabel-Orange (Schalter, Segmente, Optionskarten). Grün nur für Zustand (verbunden,
  steht sicher). Blau nur für Messwerte. Links hell und unterstrichen.
- **Aufklappen:** alle `<details>` mit Winkel links (ein Muster). Fehler in Klartext, Technik unter „Details“.
- **Knöpfe:** pro Kachel höchstens eine orange Hauptaktion; 40 px, in dichten Listen 32 px (`.btn--sm`).
- **Einstellungen:** links Sprungleiste (`settingsnav.js`), rechts eine Spalte. Jede Einstellung hat ein Zuhause:
  Zuhören/Antworten unter Charakter → Gespräch, Name unter Persönlichkeit, Gedächtnis-Schalter auf seiner Seite.

## Tokens sparen (im Betrieb)

- Werkzeuge und Systemtext liegen eine Stunde im Prompt-Cache, der Verlauf mit rollender Marke (5 min).
  Der Verlauf selbst trägt keine Marken (`with_cache_mark`).
- Kurze eindeutige Befehle („setz dich“, „tanz“) erledigt `fallback.quick_command` ohne Claude (abschaltbar).
- Werkzeug-Ergebnisse werden im Verlauf auf 2 500 Zeichen gekürzt, Bilder nur in der Runde, die sie braucht.
- Der Verbrauch steht unter System → Einstellungen (Anfragen, Tokens je Anfrage, Cache-Anteil).

## Tokens sparen (beim Entwickeln)

- Erst hier und in den Modul-Docstrings schauen, dann gezielt suchen (`grep -n "def name"`), Ausschnitte lesen.
- Große Dateien nicht ganz lesen: `server/runtime.py`, `brain/tools.py`, `physics/lernen.py`,
  `kaggle_training.py`, `static/index.html`, `static/style.css` (Tricks steht schon in `teile/tricks.html` und
  `bereiche/tricks.css`).
- Leitplanken in `tests/test_codebase.py`: Python-Module ≤ 1 400 Zeilen, JS-Module ≤ 64 KB (`app.js` ≤ 72 KB),
  kein Modul ohne Verwender, ruff sauber,
  Server aus Routen-Modulen. Wird eine Datei zu groß: nach Bereichen aufteilen, nicht kürzen.

## Prüfen

```
ruff check duckpilot tests tools
python -m pytest -q          # ≈ 2 min, ohne Netz; Physik-Tests mit kleinen Ersatz-Policies
```

Abnahmetest im Browser (seit 0.38.10): `python tools/abnahme.py <ordner> [--axe axe.min.js]` startet einen eigenen
Server (Simulator, ohne Netz, ohne Claude) mit frischen Einstellungen im Ordner, spielt die Testschritte eines Zweigs mit
Playwright durch und schreibt `abnahme.md` mit Bildschirmfotos. Navigation über `window.duckpilot.showView` (ein reiner
Wechsel des #-Teils lädt die Seite nicht); die 3D-Ansicht wird angehalten, weil headless sonst alle Zeitgeber bremst.

## Körper, Verkörperungen und Kontext (seit 0.38.3–0.38.6)

- **Verkörperungen** (`figuren.py`): je Körper eine Verkörperung (Name, Stimme, Charakter, Tricks). `settings.json` hält die Werte der
  Verkörperung, die gerade einen Körper hat; die anderen liegen in `figuren.json`. `reparieren()` richtet einmalig Profile aus der
  Zeit vor 0.38.3. `ist_ente()` entscheidet hart über Entenlaute, Entenfilter und Klangsignatur.
- **Was ein Körper kann**, steht an einer Stelle je Seite:
  - Körper: `eigenschaften()` (beine, kopf, schnabel, tiefensensor, antennen, stimmbank, simulator, zuruecksetzen …) und
    `skills()` (Pollens gelernte Bewegungen).
  - Gehirn: `brain/tools.py` `fehlt_dem_koerper()` mit `BEINE_TOOLS`, `BRAUCHT_EIGENSCHAFT`, `BRAUCHT_SKILL`,
    `NUR_MICRODUCK` – für das Angebot an die KI und für die Ausführung.
  - Fähigkeiten: `motion/faehigkeit.py` `braucht` / `braucht_skill`.
  - Oberfläche: `static/modul.js` setzt `koerper-*`, `ohne-*`, `keine-ente` an `<body>`; `style.css` blendet `braucht-*`,
    `nur-microduck`, `nur-reachy`, `nur-ente` aus (nur im Körper, nicht auf Knowlins Seiten).
- **Kopf und Körper** (seit 0.38.4): `im-kopf` an `<body>`; Knowlins Seiten zeigen nur, was alle Verkörperungen teilen
  (`nur-im-kopf` / `nur-im-koerper`). Der Server weckt einen Körper erst mit `koerper_betreten()`.
- **Tanzen je Körper** (seit 0.38.13): Reachy tanzt mit eigenen Bewegungen (`motion/reachy_tanz.py`: `REACHY_TANZ` in
  Schlägen, `ReachyMusikTanz`, `ReachyGehoerTanz`; Plan `choreo.plane(…, reachy=True)`, KI-Auftrag und Werkzeug nur mit
  Reachy-Bewegungen), Mitwippen zu Stück oder Webradio in `static/mitwippen.js` (Gehör-Route mit `ruhig`), Begrüßung beim
  Aufwecken in `runtime_reachy._reachy_begruessen` (`reachy_begruessung`). Posen gibt es nur bei der Microduck; die Open
  Duck schlägt im Tanz die Antennen im Takt (`MusikTanz._antennen_im_takt`).
- **Kamera-Spiele** (seit 0.38.13, ausgebaut 0.38.14, nur Reachy): Ablauf am Server in `server/routes/spiele.py` und
  `motion/reachy_spiel.py`, Runden im Browser in `static/kamera_spiele.js` und `static/spiele_runden.js`. Handerkennung
  (MediaPipe) nur auf Klick: `modell/hand.py` lädt nach `modell/hand_quellen.json` (fester Stand, sha256 je Datei) in den
  Datenordner, `server/routes/spiele_hand.py` liefert nur geprüfte Dateien aus (nur am PC), `static/hand.js` rechnet im
  Browser. Kein Bild verlässt den Browser; an den Server gehen nur Zahlen und Wörter. Not-Aus beendet jedes Spiel sofort.
- **Eigenständiges Verhalten** (seit 0.38.14): `motion/eigenstaendig.py` (Auswahl je Körper und Charakter, Sperren) und
  `server/runtime_eigenstaendig.py` (Uhr in der Runtime). Läuft über `ToolRunner.run`, also mit `fehlt_dem_koerper`.
  Nie während Not-Aus-Sperre, `still`, Ruhe, Kopf, hochgehoben, gefallen, Gespräch, Spiel oder Handsteuerung; am echten
  Roboter keine Ortsbewegung (zusätzlich in `MotionEngine.run` abgelehnt). Jeder Kontakt unterbricht.
- **Antrieb und Gedankenspur** (seit 0.38.44, Etappe G3): `antrieb.py` (Neugier, Nähe, Ruhe, Können) gewichtet, *was*
  sie von sich aus tut – nie, *wie oft* (das bestimmt der Regler `eigenstaendig`, 0 … 1). Nähe bleibt still, nie
  drängend. Sichtbar nur als Tooltip an der Stimmung. `gedankenspur.py`: je eigene Handlung (und je Absicht mit Ersatz
  oder Nein) eine Zeile im Speicher, `GET/DELETE /api/gedankenspur` (leeren und Zeilen über Personen nur am PC).
- **SO-101** (seit 0.38.47, Etappe G5): Arm ohne Kopf, Beine und Stimme – Modell von TheRobotStudio (Apache-2.0,
  gebacken in `static/model/so101.dpm`, `tools/bake_so101.py`), Simulator `backends/so101.py` (Kinematik, steht auf dem
  Couchtisch), Werkzeug `arm`, Armgesten im Aktionskatalog. Kopf-Werkzeuge (head, emote, dance, choreo) brauchen seitdem
  „kopf“, `turn` braucht Beine, Räder oder Körperdrehung. Ohne Kopf keine Leerlaufgesten.
- **Stack-chan** (seit 0.38.58): Schreibtisch-Roboter der Community (Apache-2.0) – Kopf mit Bildschirmgesicht, zwei Servos
  (drehen ±80°, nicken ±23°), Kamera, Mikrofone, Lautsprecher; keine Beine, kein Arm. Simulator `backends/stackchan.py`
  (Tischroboter auf dem Couchtisch), gezeichnet in `static/stackchan3d.js` ohne Dateien des Projekts. Neues Wort
  `gesicht`: `state().gesicht` {ausdruck, mund, wach, zustand}; das Werkzeug `emote` ruft dazu `gefuehl_zeigen` am
  Körper auf, wenn es die Methode gibt. Echter Stack-chan noch nicht angebunden.
- **Bittle X** (seit 0.38.59): Petois Roboterhund (OpenCat, MIT) – vier Beine, Kopf dreht nur seitlich (±70°), Mikrofon,
  keine eigene Stimme (Knowlin spricht für ihn), kein Schnabel, kein Tiefensensor. Simulator `backends/bittle.py` (erbt
  den einfachen Simulator: laufen, drehen, sitzen, fallen, aufstehen), gezeichnet in `static/bittle3d.js` (Sitzen,
  stromlos liegend). Echter Bittle später über Petois serielles Protokoll.
  Seit 0.38.65 Maße nach Petois offenem Modell (`MASSE`, nur Zahlen) und Gangarten (`GANGARTEN` in beiden Dateien,
  `DuckState.gangart`): Die Füße laufen auf Bahnen (`gangBeine` mit zwei-gliedriger Rückrechnung `beinFuer`), die
  Rumpfhöhe kommt aus den Beinen (`bodenHoehe`), Sitzen und Strecken neigen den Rumpf, bis vorn und hinten ein Fuß
  aufsteht (`neigungFuer`). Tricks, die ihn mitnehmen, gibt `SimBackend._skill_twist` vor (Purzelbaum ebenso).
- **Werkbank** (seit 0.38.48): Der SO-101 steht immer an seiner eigenen Werkbank (Box „Werkbank“ in seiner Welt),
  davor drei Würfel und zwei offene Kisten im Sockelrahmen. `greifen`/`ablegen` rechnen mit `arm_kinematik.greifhaltung`
  (von oben, gedämpfte kleinste Quadrate); außer Reichweite → ehrliches Nein. Geht der Greifer auf oder kommt der
  Not-Aus, fällt das Gehaltene unter die Spitze (Kiste oder Werkbank). Zustand `werkbank` in `DuckState`.
  Seit 0.38.55 prüft jeder Plan seinen Weg (`backends/werkbank_weg.py`): Zwischen zwei Haltungen fährt der Arm eine
  Gerade im Gelenkraum; die wird abgetastet – Fühlpunkte aus `arm_huelle.py` (aus dem Modell erzeugt, ein Test prüft,
  dass sie passen) plus der gehaltene Würfel – gegen Würfel, Kistenbretter und Werkbank. Versperrt → andere
  Handgelenk-Drehung (0, ±90, ±45, ±135), weniger weit offen (Loslassen ab 40°), Überfahrt über die Werkbank (nie beim
  Öffnen oder Schließen), andere Ruhehaltung (`PARKEN`); sonst ehrliches Nein („… stoßen – mach mir bitte erst Platz“).
  Kisten 15 cm, Tic-Tac-Toe-Felder 5,5 cm auseinander – darunter passt keine Backe neben einen Würfel.
- **Aufträge und Spiel an der Werkbank** (seit 0.38.54): `werkbank_auftrag.py` (Basis) – ein Auftrag ist nur Daten
  (Titel + bekannte Regel `zurueck`/`farbe`/`turm`/`schritte`), `pruefen` nimmt nichts anderes an; `planen` macht daraus
  Griffe für den aktuellen Stand. `So101Sim.auftrag_starten` arbeitet sie einzeln ab (jeder Plan geprüft); Not-Aus,
  Stopp, Geste oder Griff von Hand beenden den Auftrag, `beschaeftigt()` hält die Eigeninitiative zurück. Eigene
  Aufträge liegen in `auftraege.json` im Datenordner und reisen in Knowlets (`auftraege/*.json`). Stapeln höchstens
  drei hoch (`HOECHSTER_STAPEL`). Tic-Tac-Toe in `backends/werkbank_spiel.py`: Felder auf der Werkbank, die Wahl
  des Feldes ohne Sprachmodell; Aris Zug ist ein Auftrag mit `spiel_feld`.
- **Rückblick** (seit 0.38.45, Etappe G4): `rueckblick.py` – nach 10 min ohne Kontakt höchstens stündlich Lehren aus der
  Gedankenspur (oft nicht geklappt → seltener, oft gelungen → „mag …“), je Verkörperung in `rueckblick.json`. Wirkt nur
  als Faktor 0,3 … 1,5 auf die Gewichte, betrifft nie Personen, wird nicht erzählt. `/api/rueckblick` (ändern nur am PC);
  Korrekturen des Menschen überschreibt kein späterer Rückblick.
- **Charakter je Verkörperung** (seit 0.38.14): Knowlins Grundcharakter wirkt nur auf Knowlin; die Verkörperungen
  stehen einzeln in `figuren.json` (`figur_profil`), im Knowlin-Feld als ziehbare Punkte (`static/personality.js`).
- **Chat übersteht Verbindungsabbrüche** (seit 0.38.15): Der Browser gibt jeder Nachricht eine Kennung (`cid`) und
  schickt Nachrichten ohne Echo nach dem Wiederverbinden erneut; `Runtime.chat` nimmt jede Kennung nur einmal.
- **Progressive Offenlegung** (seit 0.38.14): `static/offenlegung.js` mit `data-zeige-wenn` (Felder erscheinen erst,
  wenn die Wahl sie braucht; `aria-controls`/`aria-expanded`, Fokus springt zurück). Dauerhafte Inhaltsprüfung:
  `tests/test_inhalte.py` und der Schritt „Inhalte je Körper“ in `tools/abnahme.py`.
- **Kopf ohne Körper** (seit 0.38.8, Startseite): `brain/kopf.py` – `KopfAgent` mit eigenem Verlauf und `KopfRunner`
  (nur `KOPF_TOOLS` plus `figur_wecken`). Nachrichten mit `an: "kopf"` beantwortet `Runtime._kopf_antwortet()`; Antworten
  tragen `an: "kopf"` und ggf. `wecken`/`vorschlag`. „Stopp“ prüft die Runtime vorher für jeden Körper. Oberfläche:
  `static/kopf.js` (Dialog) und `static/mind.js` (3D-Netz aus Neuronen, Synapsen und Impulsen in einer wabernden Hülle, reines Canvas 2D,
  läuft nur sichtbar, reduzierte Bewegung = Standbild; Konsole/Abnahme: `$('mind').mind.setZustand('denkt')`).
  Seit 0.38.9: physische Wünsche → `koerper_vorschlagen` (offener Vorschlag, 3 min), „ja“ → `figur_wecken` mit
  `auftrag`, den die Oberfläche nach dem Übergang an die Verkörperung schickt. Welcher Körper was kann, steht für den Kopf in
  `kopf.KOERPER` (Test hält es gleich mit den Körpern). Stimme: `Speaker.prepare_kopf` (tief, ruhig, nie Qwen).
  Namen: `kopf_name`, `nutzer_name` in den Einstellungen.
- **Knowlets** (seit 0.38.5): `knowlets.py` (Kern: packen, prüfen, nur Daten) und `knowlet_hub.py` (Kern: Hugging Face);
  Routen in `server/routes/knowlets.py`, nur am PC.

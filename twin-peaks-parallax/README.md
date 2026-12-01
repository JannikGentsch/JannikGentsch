# Twin Peaks – Depth Parallax

Minimalistische Flat-Design-Assets (Vektor, nicht gezeichnet) für eine **Kamerafahrt in die Tiefe**
im Format **16:9**: aus dem nebligen Wald über die Straße nach Twin Peaks, durch das Fenster des
**Roadhouse** in den Saal mit Tischen und Bühne, durch den Lametta-Vorhang und schließlich in die
**Black Lodge**.

* **50 Tiefen-Ebenen** als transparente PNGs (4K, nahe Ebenen in 8K) und SVGs
* **After-Effects-Projekt** per Skript, statisch und animiert (siehe unten)
* **Animierte Fassung**: bewegliche Teile als eigene Ebenen (Ampel, Neon, Eule, Autos, Vorhang …)
* **Variante Dämmerung**: austauschbarer Himmel, Wolken und Berge
* Vorschau-Videos (1080p, 51 s):
  * `preview/twin_peaks_parallax_preview.mp4` – statische Fassung
  * `preview/twin_peaks_parallax_animiert.mp4` – mit allen Animationen

| Wald | Stadt | Roadhouse |
|---|---|---|
| ![](preview/still_00.0s.png) | ![](preview/still_14.0s.png) | ![](preview/still_26.0s.png) |
| **Saal mit Bühne** | **Vorhang** | **Black Lodge** |
| ![](preview/still_34.5s.png) | ![](preview/still_43.0s.png) | ![](preview/still_47.5s.png) |

![Kontaktbogen](preview/contact_sheet.png)

## Ordner

| Ordner | Inhalt |
|---|---|
| `ae/` | After-Effects-Skripte (`.jsx`), die das Projekt aufbauen und als `.aep` speichern |
| `png/` | Ebenen der statischen Fassung (transparent) |
| `png_anim/` | zusätzliche Ebenen der animierten Fassung: bewegliche Teile + Ebenen ohne diese Teile |
| `png_variante/` | Variante Dämmerung: Himmel, Wolken, Berge |
| `svg/`, `svg_anim/`, `svg_variante/` | dieselben Ebenen als Vektor |
| `preview/` | Vorschau-Videos, Standbilder, Kontaktbogen |
| `manifest.json` | Tiefe, Größe, AE-Z-Position, AE-Skalierung und Animationsspuren jeder Ebene |
| `tools/` | Generator (`make_layers.py`), SVG→PNG (`render_png.js`), Vorschau (`preview.py`), AE-Skripte (`make_ae.py`) |

## Aufbau der Szene (von hinten nach vorne)

**Hintergrund:** Himmel mit Mond und warmem Lichtschein der Stadt → die zwei Berggipfel → Wolken →
ferne Waldkante → Klippe mit großem Wasserfall und Hotel „Great Northern“ → Sägewerk mit Rauch

**Black Lodge:** Rückwand aus roten Vorhängen → Zickzack-Boden in 5 Streifen → Venus-Statue →
Stehlampe → zwei Ohrensessel → Lichtkegel von oben → Vorhänge vorne

**Roadhouse innen:** Lametta-Vorhang mit Spalt → farbige Bühnenlichter → Bühnenboden → Mikrofon →
Bühnenwand mit Bühnenöffnung, Lautsprechern und Neon „Bang Bang Bar“ → Holzboden → zwei Reihen
Tische mit Kerzen → Hängelampen

**Stadt:** Roadhouse → Straße mit Gehwegen → Double R Diner mit Kirschkuchen-Leuchtreklame,
Häuser, Wasserturm → Ampel → Zaun, Pick-up, Briefkasten → Auto mit Scheinwerfern (Gegenverkehr) →
Grünstreifen → Telefonmasten, Bank → Holztransporter

**Wald:** Schild „Welcome to Twin Peaks“ → Waldhänge → Nebelbänke → Tannen hinten →
Holzschild „Ghostwood National Forest“ → Tannen Mitte → Tannen halbnah → Tannen nah →
Nebelschleier → Äste & Farne mit Eule vor dem Mond

Straße und Holzdielen laufen auf allen Ebenen exakt durch den Fluchtpunkt in der Bildmitte und
passen deshalb aus jeder Kameraposition zusammen. Jede Waldebene trägt ihren eigenen weichen
Bodennebel, so dass der Nebel nirgends hart abgeschnitten wird.

## After Effects

### Projekt automatisch anlegen (empfohlen)

1. Den ganzen Ordner `twin-peaks-parallax` herunterladen. Das Skript sucht die PNGs relativ zu
   seinem Ort, die Ordnerstruktur muss also erhalten bleiben.
2. After Effects öffnen → **Datei › Skripte › Skriptdatei ausführen …**
3. `ae/twin_peaks_parallax.jsx` (statisch) oder `ae/twin_peaks_parallax_animiert.jsx` wählen.

Das Skript importiert alle Ebenen in sortierte Ordner und legt diese an:
* eine Komposition 1920 × 1080, 25 fps, 51 s
* alle Ebenen als 3D-Ebenen mit Z-Position und Skalierung
* eine Einknoten-Kamera (50 mm) mit der Kamerafahrt
* Tiefenschärfe, deren Schärfe vom Roadhouse zum Schild, zur Bühne und zu den Sesseln wandert

Am Ende speichert es das Projekt als `ae/twin_peaks_parallax.aep` bzw.
`ae/twin_peaks_parallax_animiert.aep`. Die Dämmerungs-Ebenen sind enthalten, aber ausgeblendet. Zum
Wechseln blendet man sie ein und die Nacht-Ebenen 01–03 aus.

Die Skripte verwenden die internen AE-Namen der Eigenschaften und laufen deshalb auch in einem
deutschsprachigen After Effects. Hinweis: Die Skripte wurden ohne After Effects erstellt und nur
gegen eine nachgebaute AE-Schnittstelle getestet. Falls in deiner AE-Version etwas hakt, sag
Bescheid.

### Von Hand einrichten

1. **Komposition** 1920 × 1080, 25 fps, Dauer ≥ 51 s.
2. PNGs aus `png/` importieren, in die Comp ziehen, **3D-Schalter** aktivieren.
3. Jede Ebene: **Position X = 960, Y = 540**, **Z** und **Skalierung** aus der Tabelle.
4. **Kamera**: *Einknoten-Kamera*, Preset **50 mm** (Zoom = 2666,7 px), Z nach der Keyframe-Tabelle.

| Nr | Datei | Ebene | Pixel | Z (AE) | Skalierung |
|---|---|---|---|---|---|
| 01 | `01_sky.png` | Himmel – statischer Horizont | 3840×2160 | 57333.3 | 1125.00 % |
| 02 | `02_mountains.png` | Berge – die zwei Gipfel | 3840×2160 | 37333.3 | 750.00 % |
| 03 | `03_clouds.png` | Wolken | 3840×2160 | 27333.3 | 562.50 % |
| 04 | `04_ridge.png` | Ferne Waldkante | 3840×2160 | 21333.3 | 450.00 % |
| 05 | `05_greatnorthern.png` | Klippe, Wasserfall & Hotel 'Great Northern' | 3840×2160 | 17333.3 | 375.00 % |
| 06 | `06_sawmill.png` | Sägewerk mit Rauch | 3840×2160 | 16333.3 | 356.25 % |
| 07 | `07_lodge_back.png` | Lodge – Rückwand: roter Vorhang | 3840×2160 | 14219.3 | 14.09 % |
| 08 | `08_lodge_floor5.png` | Lodge – Zickzack-Boden 5/5 | 3840×2160 | 14177.3 | 13.31 % |
| 09 | `09_lodge_floor4.png` | Lodge – Zickzack-Boden 4/5 | 3840×2160 | 14135.3 | 12.52 % |
| 10 | `10_lodge_venus.png` | Lodge – Venus-Statue | 3840×2160 | 14134.5 | 12.50 % |
| 11 | `11_lodge_floor3.png` | Lodge – Zickzack-Boden 3/5 | 3840×2160 | 14096.1 | 11.78 % |
| 12 | `12_lodge_lamp.png` | Lodge – Stehlampe | 3840×2160 | 14095.3 | 11.77 % |
| 13 | `13_lodge_floor2.png` | Lodge – Zickzack-Boden 2/5 | 7680×4320 | 14065.3 | 5.60 % |
| 14 | `14_lodge_chairs.png` | Lodge – zwei Sessel | 7680×4320 | 14064.5 | 5.60 % |
| 15 | `15_lodge_beam.png` | Lodge – Lichtkegel von oben | 3840×2160 | 14040.1 | 10.73 % |
| 16 | `16_lodge_floor1.png` | Lodge – Zickzack-Boden 1/5 | 7680×4320 | 14009.3 | 5.08 % |
| 17 | `17_lodge_drapes.png` | Lodge – Vorhänge vorne (Rahmung) | 7680×4320 | 13995.3 | 4.95 % |
| 18 | `18_stage_curtain.png` | Bühne – Lametta-Vorhang mit Spalt (Portal zur Lodge) | 7680×4320 | 13883.3 | 3.90 % |
| 19 | `19_stage_beams.png` | Bühne – farbige Lichtkegel | 3840×2160 | 13873.3 | 7.61 % |
| 20 | `20_stage_deck2.png` | Bühne – Boden hinten | 3840×2160 | 13853.3 | 7.23 % |
| 21 | `21_stage_mic.png` | Bühne – Mikrofon & Lichtkegel | 3840×2160 | 13850.3 | 7.18 % |
| 22 | `22_stage_deck1.png` | Bühne – Boden vorne | 3840×2160 | 13818.3 | 6.58 % |
| 23 | `23_proscenium.png` | Saal – Bühnenwand mit Bühnenöffnung | 7680×4320 | 13813.3 | 7.10 % |
| 24 | `24_room_floor3.png` | Saal – Holzboden hinten | 3840×2160 | 13733.3 | 12.71 % |
| 25 | `25_room_tables_far.png` | Saal – Tische & Stühle hinten | 3840×2160 | 13730.3 | 12.65 % |
| 26 | `26_room_floor2.png` | Saal – Holzboden Mitte | 3840×2160 | 13663.3 | 11.40 % |
| 27 | `27_room_tables_near.png` | Saal – Tische & Stühle vorne | 3840×2160 | 13660.3 | 11.34 % |
| 28 | `28_room_lamps.png` | Saal – Hängelampen | 3840×2160 | 13563.3 | 9.52 % |
| 29 | `29_room_floor1.png` | Saal – Holzboden vorne | 3840×2160 | 13483.3 | 8.02 % |
| 30 | `30_roadhouse.png` | Roadhouse mit Fenster (Portal 1) | 7680×4320 | 13333.3 | 9.49 % |
| 31 | `31_town_ground.png` | Straße vor dem Roadhouse | 3840×2160 | 13323.3 | 299.81 % |
| 32 | `32_street.png` | Straßenzeile: Diner, Häuser, Wasserturm | 7680×4320 | 11833.3 | 135.94 % |
| 33 | `33_trafficlight.png` | Ampel an der Leitung | 7680×4320 | 10333.3 | 121.88 % |
| 34 | `34_verge1.png` | Grünstreifen & Büsche am Straßenrand 1/3 | 3840×2160 | 9633.3 | 230.63 % |
| 35 | `35_roadside_far.png` | Straßenrand: Zaun, Pick-up, Briefkasten | 7680×4320 | 9333.3 | 112.50 % |
| 36 | `36_car.png` | Auto mit Scheinwerfern (Gegenverkehr) | 3840×2160 | 9133.3 | 6.77 % |
| 37 | `37_verge2.png` | Grünstreifen & Büsche am Straßenrand 2/3 | 3840×2160 | 8333.3 | 206.25 % |
| 38 | `38_roadside_near.png` | Straßenrand: Telefonmasten, Bank, Büsche | 7680×4320 | 7833.3 | 98.44 % |
| 39 | `39_logtruck.png` | Holztransporter | 3840×2160 | 7533.3 | 7.29 % |
| 40 | `40_verge3.png` | Grünstreifen & Büsche am Straßenrand 3/3 | 3840×2160 | 7133.3 | 183.75 % |
| 41 | `41_sign.png` | Schild 'Welcome to Twin Peaks' | 7680×4320 | 6333.3 | 84.38 % |
| 42 | `42_forest_band.png` | Waldhänge & Baumreihen vor der Stadt | 3840×2160 | 4333.3 | 131.25 % |
| 43 | `43_fog.png` | Nebelbänke | 3840×2160 | 2833.3 | 103.13 % |
| 44 | `44_firs_back.png` | Tannen hinten (dichte Reihen) | 3840×2160 | 2333.3 | 93.75 % |
| 45 | `45_ghostwood.png` | Holzschild 'Ghostwood National Forest' | 7680×4320 | 1833.3 | 42.19 % |
| 46 | `46_firs_mid.png` | Tannen Mitte | 3840×2160 | 1333.3 | 75.00 % |
| 47 | `47_firs_mid2.png` | Tannen halbnah | 3840×2160 | 533.3 | 60.00 % |
| 48 | `48_firs_near.png` | Tannen nah | 3840×2160 | -166.7 | 46.88 % |
| 49 | `49_fog_front.png` | Nebelschleier vorne | 3840×2160 | -866.7 | 33.75 % |
| 50 | `50_foreground.png` | Vordergrund: Äste & Farne | 3840×2160 | -1466.7 | 22.50 % |

### Kamera-Keyframes (Position Z)

| Zeit | Kamera Z | Moment |
|---|---|---|
| 0 s | -2666.7 | Start im Wald |
| 2 s | -2546.7 | langsames Anfahren |
| 9 s | 933.3 | durch die Tannen, am Ghostwood-Schild vorbei |
| 15 s | 5733.3 | am Schild vorbei, die Stadt taucht auf |
| 21 s | 9833.3 | auf der Straße in die Stadt |
| 26 s | 12133.3 | vor dem Roadhouse |
| 30 s | 12983.3 | Fenster füllt fast das Bild |
| 32.5 s | 13323.3 | durch das Fenster |
| 34.5 s | 13373.3 | im Saal: Blick auf Bühne, Tische, Lampen |
| 38.5 s | 13428.3 | langsam weiter durch den Saal |
| 42.5 s | 13783.3 | vor der Bühne |
| 45 s | 13878.3 | durch den Vorhang |
| 47.5 s | 13894.5 | Ankunft in der Black Lodge |
| 51 s | 13894.5 | Halten |

Im Skript bekommt jeder Keyframe außerdem die passende Geschwindigkeit (Einfluss 33,3 %). Damit
läuft die Fahrt in AE genauso weich wie im Vorschauvideo.

## Animierte Fassung

`ae/twin_peaks_parallax_animiert.jsx` nutzt dieselbe Kamera. Die beweglichen Elemente liegen hier
als eigene Ebenen in `png_anim/`, in exakt gleicher Tiefe und Größe wie ihre Grund-Ebene:

| Element | Animation |
|---|---|
| Augen der Eule | blinzelt zweimal |
| Ampel | rot → grün (12 s) → gelb (19 s) → rot (21 s) |
| Neon „Roadhouse“, „Cherry Pie“, „Bang Bang Bar“ | unregelmäßiges Flackern |
| Kerzen, Hängelampen, Lodge-Lampe, Lichtkegel | Flackern (die Lodge-Lampe besonders stark) |
| Bühnenlichter | zwei Lichtkegel-Gruppen wechseln sich ab |
| Lametta-Vorhang | öffnet sich zwischen 42 und 45 s |
| Auto | kommt mit Scheinwerfern entgegen und fährt an der Kamera vorbei |
| Holztransporter | fährt voraus und wird von der Kamera überholt |
| Wolken, Nebel, Rauch | ziehen langsam |

Bewegliche Teile (`png_anim/`):

| Datei | Teil |
|---|---|
| `06_sawmill__smoke.png` | Rauch aus dem Sägewerk |
| `12_lodge_lamp__glow.png` | Lichtschein der Stehlampe |
| `15_lodge_beam__beam.png` | Lichtkegel in der Lodge |
| `18_stage_curtain__left.png` | Vorhang links |
| `18_stage_curtain__right.png` | Vorhang rechts |
| `19_stage_beams__a.png` | Lichtkegel A |
| `19_stage_beams__b.png` | Lichtkegel B |
| `23_proscenium__neon.png` | Neon 'Bang Bang Bar' |
| `25_room_tables_far__candles.png` | Kerzenschein |
| `27_room_tables_near__candles.png` | Kerzenschein |
| `28_room_lamps__glow.png` | Lichtschein der Hängelampen |
| `30_roadhouse__neon.png` | Neon 'Roadhouse' |
| `32_street__neon_pie.png` | Neon 'Cherry Pie' |
| `33_trafficlight__red.png` | Ampel rot |
| `33_trafficlight__yellow.png` | Ampel gelb |
| `33_trafficlight__green.png` | Ampel grün |
| `50_foreground__owl_eyes.png` | Augen der Eule |

## Die Portale (wichtig!)

Saal und Black Lodge liegen räumlich **hinter der Roadhouse-Fassade**, die Lodge zusätzlich
**hinter der Bühnenwand**. Jede Ebene dahinter ist genau so groß, dass sie durch die Öffnung
lückenlos zu sehen ist und nach dem Durchfliegen das Bild füllt. Die Wand um die Öffnung verdeckt
den Rest. So funktionieren die Übergänge **ohne Schnitt und ohne Überblendung**.

Dafür muss die Kamera **auf der Mittelachse (X = 960, Y = 540) bleiben** und geradeaus schauen.
Leichtes Schwanken (± 10 px) ist unproblematisch.

## Auflösung

Ebenen, an die die Kamera sehr nah heranfährt, liegen in 8K vor (siehe Tabelle). Wer noch mehr
Schärfe will, öffnet die SVGs in Illustrator, speichert sie als `.ai`, importiert sie in AE und
aktiviert dort *Kontinuierlich rastern*.

## Neu erzeugen

```bash
python3 tools/make_layers.py        # SVGs + manifest.json (statisch, animiert, Variante)
node tools/render_png.js            # alle PNGs (Chromium/Playwright)
python3 tools/make_ae.py            # After-Effects-Skripte in ae/
python3 tools/preview.py stills     # Standbilder
python3 tools/preview.py sheet      # Kontaktbogen
python3 tools/preview.py video      # Vorschau statisch
python3 tools/preview.py anim       # Vorschau animiert
```

Farben, Formen, Tiefen und Animationen (`define_anims()`) stehen in `tools/make_layers.py`.

---
Fan-Hommage an *Twin Peaks* für die Übung „Depth Parallax“
(OM Grundlagen der Animation, Hochschule Anhalt).

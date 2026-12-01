# Twin Peaks – Depth Parallax (Teil 1: Assets)

Minimalistische Flat-Design-Assets (Vektor, nicht gezeichnet) für eine **Kamerafahrt in die Tiefe**
im Format **16:9**: aus dem dichten nächtlichen Wald über die Straße nach Twin Peaks, durch das
Fenster des **Roadhouse** in den Saal mit Tischen und Bühne, durch den Spalt im Bühnenvorhang und
schließlich in die **Black Lodge**, das Zimmer mit den roten Vorhängen.

* **45 Tiefen-Ebenen**: statischer Hintergrund, Wolken und 43 weitere Ebenen
* PNG mit Transparenz in **3840 × 2160** (4K). Ebenen, an die die Kamera sehr nah heranfährt,
  liegen in **7680 × 4320** (8K) vor (siehe Tabelle).
* Zusätzlich jede Ebene als **SVG** (Vektor, beliebig skalierbar)
* Vorschau-Video der Fahrt: `preview/twin_peaks_parallax_preview.mp4` (1080p, 51 s)

| Wald | Stadt | Roadhouse |
|---|---|---|
| ![](preview/still_00.0s.png) | ![](preview/still_14.0s.png) | ![](preview/still_26.0s.png) |
| **Saal mit Bühne** | **Vorhangspalt** | **Black Lodge** |
| ![](preview/still_34.5s.png) | ![](preview/still_43.0s.png) | ![](preview/still_47.5s.png) |

![Kontaktbogen](preview/contact_sheet.png)

## Ordner

| Ordner | Inhalt |
|---|---|
| `png/` | fertige Ebenen für After Effects (transparent) |
| `svg/` | dieselben Ebenen als Vektor |
| `preview/` | Vorschau-Video, Standbilder, Kontaktbogen |
| `manifest.json` | Tiefe, Größe, AE-Z-Position und AE-Skalierung jeder Ebene |
| `tools/` | Generator (`make_layers.py`), SVG→PNG (`render_png.js`), Vorschau (`preview.py`) |

## Aufbau der Szene (von hinten nach vorne)

**Hintergrund:** Himmel mit Mond (statischer Horizont) → die zwei Berggipfel → Wolken →
ferne Waldkante → Klippe mit Wasserfall und Hotel „Great Northern“ → Sägewerk mit Rauch

**Black Lodge** (hinter dem Bühnenvorhang): Rückwand aus roten Vorhängen → Zickzack-Boden in
5 Streifen → Venus-Statue → Stehlampe → zwei Sessel → Vorhänge vorne

**Roadhouse innen** (hinter dem Fenster): Lametta-Vorhang mit Spalt → Bühnenboden →
Mikrofon mit Lichtkegel → Bühnenwand mit Bühnenöffnung, Lautsprechern und Neon „Bang Bang Bar“ →
Holzboden in 3 Streifen → zwei Reihen Tische mit Stühlen und Kerzen → Hängelampen

**Stadt:** Roadhouse mit Fenster → Straße mit Gehwegen → Straßenzeile mit Double R Diner und
Wasserturm → Ampel an der Leitung → Zaun, Pick-up und Briefkasten → 3 Grünstreifen mit
Büschen und Tannen → Telefonmasten, Bank und Büsche

**Wald:** Schild „Welcome to Twin Peaks“ → Waldhänge mit Baumreihen → Nebel → Tannen
hinten → Tannen Mitte → Tannen halbnah → Tannen nah → Nebelschleier → Äste & Farne mit
einer Eule, die zu Beginn genau vor dem Mond sitzt

Die Straße ist auf vielen Ebenen eingezeichnet. Ihre Ränder laufen exakt durch den Fluchtpunkt
in der Bildmitte und passen deshalb aus jeder Kameraposition nahtlos zusammen. Dasselbe gilt
für die Holzdielen im Saal.

## After Effects einrichten

1. **Komposition** 1920 × 1080, 25 fps, Dauer ≥ 51 s.
2. Alle PNGs importieren, in die Comp ziehen, bei allen den **3D-Schalter** aktivieren.
3. Jede Ebene: **Position X = 960, Y = 540**, **Z** und **Skalierung** aus der Tabelle.
4. **Kamera** anlegen: Typ *Einknoten-Kamera*, Preset **50 mm** (Zoom = 2666,7 px).
   Position (960, 540, Z) und Z nach der Keyframe-Tabelle animieren.

Ankerpunkt ist immer die Bildmitte (Standard). Die Reihenfolge im Ebenenstapel ist egal,
weil AE 3D-Ebenen nach Tiefe sortiert.

| Nr | Datei | Ebene | Pixel | Z (AE) | Skalierung |
|---|---|---|---|---|---|
| 01 | `01_sky.png` | Himmel – statischer Horizont | 3840×2160 | 57333.3 | 1125.00 % |
| 02 | `02_mountains.png` | Berge – die zwei Gipfel | 3840×2160 | 37333.3 | 750.00 % |
| 03 | `03_clouds.png` | Wolken | 3840×2160 | 27333.3 | 562.50 % |
| 04 | `04_ridge.png` | Ferne Waldkante | 3840×2160 | 21333.3 | 450.00 % |
| 05 | `05_greatnorthern.png` | Klippe, Wasserfall & Hotel 'Great Northern' | 3840×2160 | 17333.3 | 375.00 % |
| 06 | `06_sawmill.png` | Sägewerk mit Rauch | 3840×2160 | 16333.3 | 356.25 % |
| 07 | `07_lodge_back.png` | Lodge – Rückwand: roter Vorhang | 3840×2160 | 14219.3 | 11.39 % |
| 08 | `08_lodge_floor5.png` | Lodge – Zickzack-Boden 5/5 | 3840×2160 | 14177.3 | 10.61 % |
| 09 | `09_lodge_floor4.png` | Lodge – Zickzack-Boden 4/5 | 3840×2160 | 14135.3 | 9.82 % |
| 10 | `10_lodge_venus.png` | Lodge – Venus-Statue | 3840×2160 | 14134.5 | 9.80 % |
| 11 | `11_lodge_floor3.png` | Lodge – Zickzack-Boden 3/5 | 3840×2160 | 14096.1 | 9.08 % |
| 12 | `12_lodge_lamp.png` | Lodge – Stehlampe | 3840×2160 | 14095.3 | 9.07 % |
| 13 | `13_lodge_floor2.png` | Lodge – Zickzack-Boden 2/5 | 7680×4320 | 14065.3 | 4.25 % |
| 14 | `14_lodge_chairs.png` | Lodge – zwei Sessel | 7680×4320 | 14064.5 | 4.24 % |
| 15 | `15_lodge_floor1.png` | Lodge – Zickzack-Boden 1/5 | 7680×4320 | 14009.3 | 3.73 % |
| 16 | `16_lodge_drapes.png` | Lodge – Vorhänge vorne (Rahmung) | 7680×4320 | 13995.3 | 3.60 % |
| 17 | `17_stage_curtain.png` | Bühne – Lametta-Vorhang mit Spalt (Portal zur Lodge) | 7680×4320 | 13883.3 | 3.90 % |
| 18 | `18_stage_deck2.png` | Bühne – Boden hinten | 3840×2160 | 13853.3 | 7.23 % |
| 19 | `19_stage_mic.png` | Bühne – Mikrofon & Lichtkegel | 3840×2160 | 13850.3 | 7.18 % |
| 20 | `20_stage_deck1.png` | Bühne – Boden vorne | 3840×2160 | 13818.3 | 6.58 % |
| 21 | `21_proscenium.png` | Saal – Bühnenwand mit Bühnenöffnung | 7680×4320 | 13813.3 | 7.10 % |
| 22 | `22_room_floor3.png` | Saal – Holzboden hinten | 3840×2160 | 13733.3 | 12.71 % |
| 23 | `23_room_tables_far.png` | Saal – Tische & Stühle hinten | 3840×2160 | 13730.3 | 12.65 % |
| 24 | `24_room_floor2.png` | Saal – Holzboden Mitte | 3840×2160 | 13663.3 | 11.40 % |
| 25 | `25_room_tables_near.png` | Saal – Tische & Stühle vorne | 3840×2160 | 13660.3 | 11.34 % |
| 26 | `26_room_lamps.png` | Saal – Hängelampen | 3840×2160 | 13563.3 | 9.52 % |
| 27 | `27_room_floor1.png` | Saal – Holzboden vorne | 3840×2160 | 13483.3 | 8.02 % |
| 28 | `28_roadhouse.png` | Roadhouse mit Fenster (Portal 1) | 7680×4320 | 13333.3 | 9.49 % |
| 29 | `29_town_ground.png` | Straße vor dem Roadhouse | 3840×2160 | 13323.3 | 299.81 % |
| 30 | `30_street.png` | Straßenzeile: Diner, Häuser, Wasserturm | 7680×4320 | 11833.3 | 135.94 % |
| 31 | `31_trafficlight.png` | Ampel an der Leitung | 7680×4320 | 10333.3 | 121.88 % |
| 32 | `32_verge1.png` | Grünstreifen & Büsche am Straßenrand 1/3 | 3840×2160 | 9633.3 | 230.63 % |
| 33 | `33_roadside_far.png` | Straßenrand: Zaun, Pick-up, Briefkasten | 7680×4320 | 9333.3 | 112.50 % |
| 34 | `34_verge2.png` | Grünstreifen & Büsche am Straßenrand 2/3 | 3840×2160 | 8333.3 | 206.25 % |
| 35 | `35_roadside_near.png` | Straßenrand: Telefonmasten, Bank, Büsche | 7680×4320 | 7833.3 | 98.44 % |
| 36 | `36_verge3.png` | Grünstreifen & Büsche am Straßenrand 3/3 | 3840×2160 | 7133.3 | 183.75 % |
| 37 | `37_sign.png` | Schild 'Welcome to Twin Peaks' | 7680×4320 | 6333.3 | 84.38 % |
| 38 | `38_forest_band.png` | Waldhänge & Baumreihen vor der Stadt | 3840×2160 | 4333.3 | 131.25 % |
| 39 | `39_fog.png` | Nebelbänke | 3840×2160 | 2833.3 | 103.13 % |
| 40 | `40_firs_back.png` | Tannen hinten (dichte Reihen) | 3840×2160 | 2333.3 | 93.75 % |
| 41 | `41_firs_mid.png` | Tannen Mitte | 3840×2160 | 1333.3 | 75.00 % |
| 42 | `42_firs_mid2.png` | Tannen halbnah | 3840×2160 | 533.3 | 60.00 % |
| 43 | `43_firs_near.png` | Tannen nah | 3840×2160 | -166.7 | 46.88 % |
| 44 | `44_fog_front.png` | Nebelschleier vorne | 3840×2160 | -866.7 | 33.75 % |
| 45 | `45_foreground.png` | Vordergrund: Äste & Farne | 3840×2160 | -1466.7 | 22.50 % |

### Kamera-Keyframes (Position Z)

Am besten die Keyframes auf *Easy Ease* bzw. *Auto-Bézier* stellen.

| Zeit | Kamera Z | Moment |
|---|---|---|
| 0 s | -2666.7 | Start im Wald |
| 2 s | -2546.7 | langsames Anfahren |
| 9 s | 933.3 | durch die Tannen |
| 15 s | 5733.3 | am Schild vorbei, die Stadt taucht auf |
| 21 s | 9833.3 | auf der Straße in die Stadt |
| 26 s | 12133.3 | vor dem Roadhouse |
| 30 s | 12983.3 | Fenster füllt fast das Bild |
| 32.5 s | 13323.3 | durch das Fenster |
| 34.5 s | 13373.3 | im Saal: Blick auf Bühne, Tische, Lampen |
| 38.5 s | 13428.3 | langsam weiter durch den Saal |
| 42.5 s | 13783.3 | vor der Bühne |
| 45 s | 13878.3 | durch den Spalt im Lametta-Vorhang |
| 47.5 s | 13894.5 | Ankunft in der Black Lodge |
| 51 s | 13894.5 | Halten |

### Tiefenschärfe (Kamera-Optionen)

*Tiefenschärfe* einschalten und den **Fokusabstand** mitanimieren:
**Fokusabstand = Z der scharfen Ebene − Z der Kamera.** Zum Beispiel scharf auf das Schild,
dann auf das Roadhouse, im Saal auf die Bühnenwand und am Ende auf die Sessel der Lodge. Mit einer
Blende um 50–150 px bekommt man eine Unschärfe wie im Beispiel aus der Vorlesung.

## Die Portale (wichtig!)

Saal und Black Lodge liegen räumlich **hinter der Roadhouse-Fassade**. Die Lodge liegt
zusätzlich **hinter dem Lametta-Vorhang**. Jede Ebene dahinter ist genau so groß, dass sie
durch die Öffnung (Fenster bzw. Vorhangspalt) lückenlos zu sehen ist. Nach dem Durchfliegen
füllt sie das Bild, und die Wand um die Öffnung verdeckt den Rest. So funktionieren beide
Übergänge **ohne Schnitt und ohne Überblendung**.

Dafür muss die Kamera **auf der Mittelachse (X = 960, Y = 540) bleiben** und geradeaus
schauen. Ein leichtes Schwanken (± 10 px) ist unproblematisch. Bei größeren seitlichen
Bewegungen könnten Ebenen hinter den Öffnungen hervorschauen.

## Auflösung

Jede Ebene ist so groß angelegt, dass sie aus jeder Kameraposition das Bild füllt, in der sie
sichtbar ist. Ebenen, an die die Kamera sehr nah heranfährt, liegen in 8K vor: Roadhouse,
Bühnenwand, Vorhang, Lodge-Vorhänge, Sessel und Straßenebenen.
Wer noch mehr Schärfe will, öffnet die SVGs in Illustrator, speichert sie als `.ai`, importiert
sie in AE und aktiviert dort *Kontinuierlich rastern*.

## Neu erzeugen

```bash
python3 tools/make_layers.py        # SVGs + manifest.json
node tools/render_png.js            # PNGs (Chromium/Playwright)
python3 tools/preview.py stills     # Standbilder
python3 tools/preview.py sheet      # Kontaktbogen
python3 tools/preview.py video      # Vorschau-MP4 (ffmpeg)
```

Farben, Formen und Tiefen stehen alle in `tools/make_layers.py`. Wird die Tiefe einer Ebene
geändert, berechnet das Skript Z-Position, Skalierung und die nötige Größe hinter den Portalen
automatisch neu.

---
Fan-Hommage an *Twin Peaks* für die Übung „Depth Parallax“
(OM Grundlagen der Animation, Hochschule Anhalt).

# Twin Peaks – Depth Parallax (Teil 1: Assets)

Minimalistische Flat-Design-Assets (Vektor, nicht gezeichnet) für eine **Kamerafahrt in die Tiefe**
im Format **16:9**: vom nächtlichen Wald über die Straße nach Twin Peaks, durch das rot leuchtende
Fenster des Roadhouse bis in die **Black Lodge**, das Zimmer mit den roten Vorhängen.

* **28 Tiefen-Ebenen**: statischer Hintergrund, Wolken und 26 weitere Ebenen
* PNG mit Transparenz in **3840 × 2160** (4K). Vier „Hero“-Ebenen, an die die Kamera sehr nah
  heranfährt, liegen in **7680 × 4320** (8K) vor: Roadhouse, Straßenzeile, Ampel und Schild.
* Zusätzlich jede Ebene als **SVG** (Vektor, beliebig skalierbar)
* Vorschau-Video der Fahrt: `preview/twin_peaks_parallax_preview.mp4` (1080p, 46 s)

![Kontaktbogen](preview/contact_sheet.png)

| Start (Wald) | Stadt | Ankunft (Black Lodge) |
|---|---|---|
| ![](preview/still_00s.png) | ![](preview/still_12s.png) | ![](preview/still_41s.png) |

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

**Black Lodge** (liegt *hinter* dem roten Fenster, siehe „Der Portal-Trick“): Rückwand aus
roten Vorhängen → Zickzack-Boden in 5 Streifen → Venus-Statue → Stehlampe → zwei Sessel →
Vorhänge vorne → rote Vorhänge im Fenster

**Stadt:** Roadhouse mit rotem Fenster → Straße → Straßenzeile mit Double R Diner und
Wasserturm → Ampel an der Leitung

**Wald:** Schild „Welcome to Twin Peaks“ → Waldhänge → Nebelbänke → Tannen Mitte →
Tannen nah → Nebelschleier → Vordergrund (Äste & Farne)

Die Straße ist auf mehreren Ebenen eingezeichnet. Ihre Ränder laufen exakt durch den
Fluchtpunkt in der Bildmitte und passen deshalb aus jeder Kameraposition nahtlos zusammen.

## After Effects einrichten

1. **Komposition** 1920 × 1080, 25 fps, Dauer ≥ 46 s.
2. Alle PNGs importieren, in die Comp ziehen, bei allen den **3D-Schalter** aktivieren.
3. Jede Ebene: **Position X = 960, Y = 540**, **Z** und **Skalierung** aus der Tabelle.
4. **Kamera** anlegen: Typ *Einknoten-Kamera*, Preset **50 mm** (Zoom = 2666,7 px).
   Position (960, 540, Z) und Z nach der Keyframe-Tabelle animieren.

Ankerpunkt ist immer die Bildmitte (Standard). Die Reihenfolge im Ebenenstapel ist egal,
weil AE 3D-Ebenen nach Tiefe sortiert.

| Nr | Datei | Ebene | Pixel | Z (AE) | Skalierung |
|---|---|---|---|---|---|
| 01 | `01_sky.png` | Himmel – statischer Horizont | 3840×2160 | 57333 | 1125.00 % |
| 02 | `02_mountains.png` | Berge – die zwei Gipfel | 3840×2160 | 37333 | 750.00 % |
| 03 | `03_clouds.png` | Wolken | 3840×2160 | 27333 | 562.50 % |
| 04 | `04_ridge.png` | Ferne Waldkante | 3840×2160 | 21333 | 450.00 % |
| 05 | `05_greatnorthern.png` | Klippe, Wasserfall & Hotel 'Great Northern' | 3840×2160 | 17333 | 375.00 % |
| 06 | `06_sawmill.png` | Sägewerk mit Rauch | 3840×2160 | 16333 | 356.25 % |
| 07 | `07_lodge_back.png` | Lodge – Rückwand: roter Vorhang | 3840×2160 | 14533 | 32.92 % |
| 08 | `08_lodge_floor5.png` | Lodge – Zickzack-Boden 5/5 | 3840×2160 | 14383 | 30.10 % |
| 09 | `09_lodge_floor4.png` | Lodge – Zickzack-Boden 4/5 | 3840×2160 | 14233 | 27.29 % |
| 10 | `10_lodge_venus.png` | Lodge – Venus-Statue | 3840×2160 | 14230 | 27.24 % |
| 11 | `11_lodge_floor3.png` | Lodge – Zickzack-Boden 3/5 | 3840×2160 | 14093 | 24.67 % |
| 12 | `12_lodge_lamp.png` | Lodge – Stehlampe | 3840×2160 | 14090 | 24.61 % |
| 13 | `13_lodge_floor2.png` | Lodge – Zickzack-Boden 2/5 | 3840×2160 | 13983 | 22.60 % |
| 14 | `14_lodge_chairs.png` | Lodge – zwei Sessel | 3840×2160 | 13980 | 22.55 % |
| 15 | `15_lodge_floor1.png` | Lodge – Zickzack-Boden 1/5 | 3840×2160 | 13783 | 18.85 % |
| 16 | `16_lodge_drapes.png` | Lodge – Vorhänge vorne (Rahmung) | 3840×2160 | 13733 | 17.92 % |
| 17 | `17_window_curtains.png` | Rote Vorhänge im Fenster | 3840×2160 | 13348 | 10.70 % |
| 18 | `18_roadhouse.png` | Roadhouse mit rotem Fenster (Portal) | 7680×4320 | 13333 | 26.52 % |
| 19 | `19_town_ground.png` | Straße vor dem Roadhouse | 3840×2160 | 13323 | 299.81 % |
| 20 | `20_street.png` | Straßenzeile: Diner, Häuser, Wasserturm | 7680×4320 | 11833 | 135.94 % |
| 21 | `21_trafficlight.png` | Ampel an der Leitung | 7680×4320 | 10333 | 121.88 % |
| 22 | `22_sign.png` | Schild 'Welcome to Twin Peaks' | 7680×4320 | 6333 | 84.38 % |
| 23 | `23_forest_band.png` | Waldhänge links & rechts | 3840×2160 | 4333 | 131.25 % |
| 24 | `24_fog.png` | Nebelbänke | 3840×2160 | 2833 | 103.13 % |
| 25 | `25_firs_mid.png` | Tannen Mitte | 3840×2160 | 1333 | 75.00 % |
| 26 | `26_firs_near.png` | Tannen nah | 3840×2160 | -167 | 46.88 % |
| 27 | `27_fog_front.png` | Nebelschleier vorne | 3840×2160 | -867 | 33.75 % |
| 28 | `28_foreground.png` | Vordergrund: Äste & Farne | 3840×2160 | -1467 | 22.50 % |

### Kamera-Keyframes (Position Z)

Die Fahrt wird zwischendurch langsamer: Wald, Stadt, Fenster, Ankunft. Am besten die Keyframes
auf *Easy Ease* bzw. *Auto-Bézier* stellen.

| Zeit | Kamera Z | Moment |
|---|---|---|
| 0 s | -2667 | Start im Wald |
| 2 s | -2547 | langsames Anfahren |
| 9 s | 1133 | durch die Tannen |
| 15 s | 5933 | vorbei am Schild |
| 21 s | 9933 | unter der Ampel durch |
| 27 s | 12033 | vor dem Roadhouse |
| 32 s | 12833 | Fenster füllt das Bild |
| 36 s | 13293 | durch den Vorhangspalt |
| 41 s | 13373 | Ankunft in der Black Lodge |
| 46 s | 13373 | Halten |

### Tiefenschärfe (Kamera-Optionen)

*Tiefenschärfe* einschalten und den **Fokusabstand** mitanimieren:
**Fokusabstand = Z der scharfen Ebene − Z der Kamera.** Zum Beispiel scharf auf das Schild
(6333), dann auf das Roadhouse (13333), am Ende auf die Sessel (13980). Mit einer Blende um
50–150 px bekommt man eine Unschärfe wie im Beispiel aus der Vorlesung.

## Der Portal-Trick (wichtig!)

Die Black Lodge liegt räumlich direkt **hinter der Roadhouse-Fassade**. Ihre Ebenen sind so
groß gewählt, dass sie aus jeder Kameraposition *vor* der Fassade vollständig von ihr verdeckt
werden. Sichtbar sind sie nur durch das Fensterloch. Hinter dem Fenster füllen sie dann das
ganze Bild. So funktioniert der Übergang Stadt → Lodge **ohne Schnitt und ohne Überblendung**.

Dafür muss die Kamera **auf der Mittelachse (X = 960, Y = 540) bleiben** und geradeaus
schauen. Ein leichtes Schwanken (± 20 px) ist unproblematisch. Bei größeren seitlichen
Bewegungen könnten die Lodge-Ebenen neben dem Haus hervorschauen.

## Auflösung

Jede Ebene wurde für die Kameraposition gebaut, in der sie am nächsten zu sehen ist:

* Die Wald- und Hintergrund-Ebenen füllen das Bild genau am Start. Bei 4K haben sie
  doppelten Spielraum.
* Die Lodge-Ebenen füllen das Bild genau in dem Moment, in dem das Fenster das Bild füllt.
* Roadhouse, Straßenzeile, Ampel und Schild kommen der Kamera am nächsten. Deshalb liegen
  sie in 8K vor.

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

Farben, Formen und Tiefen stehen alle in `tools/make_layers.py`. Wird die Tiefe `D` einer Ebene
geändert, berechnet das Skript Z-Position und Skalierung automatisch neu.

---
Fan-Hommage an *Twin Peaks* für die Übung „Depth Parallax“
(OM Grundlagen der Animation, Hochschule Anhalt).

# Depth Zoom – 2001: Odyssee im Weltraum (Hommage)

Eine **echte Fahrt in die Tiefe**: Die Kamera startet im weißen Innenraum einer Raumstation
(rote Lounge-Sessel, das rote Auge von HAL), fliegt durch das Fenster hinaus, an Raumstation-Rad
und Raumschiff vorbei, zwischen den Jupitermonden hindurch auf Jupiter zu. Genau in der Bildmitte schwebt
der Monolith vor dem Planeten. Jupiter wächst um ihn herum, dann **fliegt die Kamera in den Monolithen
hinein**, bis seine glänzend schwarze Fläche das ganze Bild füllt. Im Schwarz taucht in der Bildmitte
**HALs rotes Auge** auf, schaltet sich flackernd ein und pulsiert ruhig weiter.

**Realistische Raumtiefe:** Die vier Galileischen Monde (Io, Europa, Ganymed, Kallisto) liegen in
unterschiedlichen Tiefen und an verschiedenen Stellen im Bild. Io und Kallisto liegen vor Jupiter und
ziehen beim Flug nah an der Kamera vorbei, Europa und Ganymed liegen weit dahinter und bewegen sich kaum.
Alle Körper werden von derselben Sonne (oben links) beleuchtet und zeigen dazu passende Phasen.

| Start | Ende |
|---|---|
| ![Start](vorschau_start.jpg) | ![Ende](vorschau_ende.jpg) |

![Ablauf](vorschau_ablauf.jpg)

## Ebenen (von hinten nach vorne) und Werte für After Effects

Komposition 1920 × 1080, 25 fps, 20 s (15 s Fahrt, ab ~13,5 s ist das Bild schwarz, ab 14 s erscheint das HAL-Auge).
Kamera **50 mm** (Zoom 2666,7), Start bei Z = −2666,7. Werte aus `2001_zoom_aufbau.jsx` (Ankerpunkt = Mitte der Ebene):

| Ebene | Datei | Pixel | Position X | Position Y | Position Z | Skalierung |
|---|---|---|---:|---:|---:|---:|
| Sterne | `01_sterne_statisch.png` | 3840×2160 | 960 | 540 | 2D, statisch | 50.0 % |
| Milchstraße + Sonne | `02_milchstrasse_sonne.png` | 3840×2160 | 960 | 540 | 37333 | 750.0 % |
| Ganymed | `03_mond_ganymed.png` | 700×700 | 5820 | -450 | 21333 | 46.3 % |
| Europa | `04_mond_europa.png` | 700×700 | -1380 | -996 | 16833 | 27.2 % |
| Jupiter | `05_jupiter.png` | 4000×4000 | 960 | 540 | 13333 | 36.0 % |
| Monolith | `06_monolith.png` | 2420×5420 | 960 | 540 | 12333 | 11.4 % |
| Kallisto | `07_mond_kallisto.png` | 900×900 | 2265 | 1260 | 9333 | 21.0 % |
| Io | `08_mond_io.png` | 900×900 | 285 | 135 | 6333 | 18.0 % |
| Raumschiff | `09_raumschiff.png` | 7680×4320 | 960 | 540 | 3833 | 60.9 % |
| Raumstation | `10_raumstation_rad.png` | 7680×4320 | 960 | 540 | 1533 | 39.4 % |
| Innenraum + HAL | `11_innenraum_fenster_hal.png` | 5760×3240 | 960 | 540 | 0 | 33.3 % |
| Sessel | `12_sessel_vordergrund.png` | 3840×2160 | 960 | 540 | -667 | 37.5 % |

Dazu zwei **2D-Ebenen** ganz oben, in der Bildmitte (Position 960 / 540, Skalierung 38 %):

| Ebene | Datei | Pixel | Deckkraft-Keyframes | Modus |
|---|---|---|---|---|
| HAL-Auge Linse | `13_hal_auge_linse.png` | 1600×1600 | 14,0 s: 0 % → 14,6 s: 100 % | Normal |
| HAL-Auge Leuchten | `14_hal_auge_leuchten.png` | 1600×1600 | 14,6 s: 0 → 14,9 s: 60 → 15,0 s: 15 → 15,15 s: 80 → 15,3 s: 40 → 16,2 s: 100 % (Einschalt-Flackern), danach Puls-Expression | **Addieren** |

Die Skalierung ist so berechnet, dass jede Ebene beim Start genau an ihrer Stelle im Bild sitzt
(Skalierung = Breite auf dem Screen × (Z + 2666,7) / (2666,7 × Dateibreite)). Weil die Monde weit
hinten liegen, stehen ihre X/Y-Positionen teils weit außerhalb der Komposition. Das ist richtig so:
Durch die Perspektive landen sie trotzdem an der gewünschten Stelle im Bild.

PNGs mit **direktem Alpha**. Beim Import ggf. *Alpha interpretieren → Direkt – nicht maskiert*.

## Automatisch aufbauen (empfohlen)

Alle Dateien in einen Ordner legen, dann in After Effects:
**Datei → Skripts → Skriptdatei ausführen… → `2001_zoom_aufbau.jsx`**.
Das Skript importiert alle PNGs, legt die Komposition an, setzt alle Ebenen mit den Werten oben in 3D,
erstellt die Kamera, legt die HAL-Augen-Ebenen mit Keyframes an und aktiviert Bewegungsunschärfe.

Die Kamerafahrt steckt als **Expression** in der Kamera-Position. Oben in der Expression stehen
`dauer`, `D` und `zoomEnde`, dort kannst du Länge und Stärke des Zooms ändern. Die Fahrt ist so gebaut,
dass der Monolith gleichmäßig (exponentiell) größer wird. So beschleunigt der Zoom am Ende nicht plötzlich.
Wer lieber mit Keyframes arbeitet: Expression löschen und Kamera-Z von −2666,7 auf etwa **+11992**
animieren (am Ende stark ausgebremst).

Ab etwa Sekunde 13,5 füllt der Monolith das Bild, ab 14 s erscheint das HAL-Auge. Das ruhige Pulsieren
danach steckt als Expression in der Deckkraft der Ebene „HAL Auge - Leuchten“ (`start`, `periode` änderbar).
Willst du das Auge früher oder später haben, verschiebe die Deckkraft-Keyframes beider Augen-Ebenen.

## Warum die Ebenen unterschiedlich groß sind

Bei einer starken Fahrt wird jede Ebene unterschiedlich stark vergrößert, solange sie noch im Bild ist.
Deshalb hat jede Ebene genau die Auflösung, die sie bei ihrer **größten sichtbaren Vergrößerung** braucht.
Auflösungs-Check aus der Vorschau-Berechnung (Quellpixel pro Bildschirmpixel, ab 1,0 pixelt nichts):

| Ebene | max. Vergrößerung | Quellpixel / Bildschirmpixel |
|---|---:|---:|
| Milchstraße + Sonne | 1,58× | 1,27 |
| Ganymed | 1,81× | 10,7 |
| Europa | 2,66× | 10,1 |
| Jupiter | 11,9× | 1,40 |
| Monolith | 44,0× | 1,12 |
| Kallisto | 3,42× | 6,3 |
| Io | 4,94× | 3,8 |
| Raumschiff | 4,25× | 0,94 (nur im letzten Moment am Bildrand, mit Bewegungsunschärfe) |
| Raumstation | 2,07× | 1,93 |
| Innenraum + HAL | 1,72× | 1,74 |
| Sessel | 1,38× | 1,45 |

## Dateien

- `01_…` bis `12_…`: die Ebenen (PNG mit Transparenz)
- `13_hal_auge_linse.png`, `14_hal_auge_leuchten.png`: das HAL-Auge für das Ende
- `2001_zoom_aufbau.jsx`: After-Effects-Skript, baut die Szene auf
- `vorschau_zoom_2001.mp4`: Vorschau der kompletten Fahrt (20 s, 1080p, mit Bewegungsunschärfe)
- `vorschau_start.jpg`, `vorschau_ende.jpg`: erster und letzter Frame in 4K
- `vorschau_ablauf.jpg`: 8 Frames der Fahrt
- `aufbau_ebenen.png`: Explosionsansicht des Ebenenaufbaus
- `quellcode/`: Python-Skripte, mit denen alles prozedural erzeugt wurde

## Ideen zum Weiterbauen

- Raumstation-Rad langsam drehen lassen (Ankerpunkt auf die Nabe außerhalb des Bildes legen)
- Monde leicht rotieren oder seitlich driften lassen, das verstärkt die Tiefe noch
- Ton: ein tiefes Brummen, das beim Einschalten des HAL-Auges einsetzt
- Tiefenschärfe: Kamera → Tiefenschärfe an, Fokus auf den Monolithen

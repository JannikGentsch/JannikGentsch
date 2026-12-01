# Depth Zoom – 2001: Odyssee im Weltraum (Hommage)

Eine **echte Fahrt in die Tiefe**: Die Kamera startet im weißen Innenraum einer Raumstation
(rote Lounge-Sessel, das rote Auge von HAL), fliegt durch das Fenster hinaus, an Raumstation-Rad,
Raumschiff und Monolith vorbei, bis Jupiter das Bild ganz füllt. Sonne, Monde und Jupiter stehen
in einer Linie – die typische „Alignment“-Einstellung aus dem Film.

Jupiter wird dabei **9× vergrößert**, die vorderen Ebenen fliegen an der Kamera vorbei aus dem Bild.

| Start | Ende |
|---|---|
| ![Start](vorschau_start.jpg) | ![Ende](vorschau_ende.jpg) |

![Ablauf](vorschau_ablauf.jpg)

## Ebenen (von hinten nach vorne) und Werte für After Effects

Komposition 1920 × 1080, 25 fps, 16 s. Kamera **50 mm** (Zoom 2666,7), Start bei Z = −2666,7.
Werte von `2001_zoom_aufbau.jsx` (Ankerpunkt = Mitte der Ebene):

| Ebene | Datei | Pixel | Position X | Position Y | Position Z | Skalierung |
|---|---|---|---:|---:|---:|---:|
| Sterne | `01_sterne_statisch.png` | 3840×2160 | 960 | 540 | 2D, statisch | 50.0 % |
| Milchstraße + Sonne | `02_milchstrasse_sonne.png` | 3840×2160 | 960 | 540 | 37333 | 750.0 % |
| Ganymed | `03_mond_ganymed.png` | 600×600 | 960 | -2496 | 19333 | 46.7 % |
| Europa | `04_mond_europa.png` | 600×600 | 960 | -1312 | 16333 | 30.9 % |
| Jupiter | `05_jupiter.png` | 4000×4000 | 960 | 540 | 13333 | 36.0 % |
| Io | `06_mond_io.png` | 600×600 | 960 | -326 | 12133 | 27.7 % |
| Monolith | `07_monolith.png` | 1240×2567 | 1674 | 904 | 10833 | 29.6 % |
| Raumschiff | `08_raumschiff.png` | 7680×4320 | 960 | 540 | 3833 | 60.9 % |
| Raumstation | `09_raumstation_rad.png` | 7680×4320 | 960 | 540 | 1533 | 39.4 % |
| Innenraum + HAL | `10_innenraum_fenster_hal.png` | 5760×3240 | 960 | 540 | 0 | 33.3 % |
| Sessel | `11_sessel_vordergrund.png` | 3840×2160 | 960 | 540 | -667 | 37.5 % |

Die Skalierung ist so berechnet, dass jede Ebene beim Start genau an ihrer Stelle im Bild sitzt
(Formel: Skalierung = Bildbreite_auf_dem_Screen × (Z + 2666,7) / (2666,7 × Dateibreite)).

PNGs mit **direktem Alpha** – beim Import ggf. *Alpha interpretieren → Direkt – nicht maskiert*.

## Automatisch aufbauen (empfohlen)

Alle Dateien in einen Ordner legen, dann in After Effects:
**Datei → Skripts → Skriptdatei ausführen… → `2001_zoom_aufbau.jsx`**.
Das Skript importiert alle PNGs, legt die Komposition an, setzt alle Ebenen in 3D mit den Werten oben,
erstellt die Kamera und aktiviert Bewegungsunschärfe.

Die Kamerafahrt steckt als **Expression** in der Kamera-Position. Oben in der Expression stehen
`dauer`, `D` und `zoomEnde` – dort kannst du Länge und Stärke des Zooms ändern.
Die Fahrt ist so gebaut, dass Jupiter gleichmäßig (exponentiell) größer wird. So fühlt sich der Zoom
nicht so an, als würde er am Ende plötzlich beschleunigen. Wer lieber mit Keyframes arbeitet:
Expression löschen und Kamera-Z von −2666,7 auf etwa **+11555** animieren (stark ausgebremst am Ende).

## Warum die Ebenen unterschiedlich groß sind

Bei einer starken Fahrt wird jede Ebene unterschiedlich stark vergrößert, solange sie noch im Bild ist.
Deshalb hat jede Ebene genau die Auflösung, die sie bei ihrer **größten sichtbaren Vergrößerung** braucht:

- Innenraum, Raumstation, Raumschiff: werden bis zu ~2–3× größer, bevor sie aus dem Bild fliegen → 6K bzw. 8K
- Jupiter: wird 9× größer → eigenes 4000-px-Element statt eines ganzen Bildes
- Monolith und Monde: kleine Elemente, die beim Vorbeiflug riesig werden → hochaufgelöste Einzeldateien

Auflösungs-Check aus der Vorschau-Berechnung (Quellpixel pro Bildschirmpixel bei der größten Vergrößerung,
bei der die Ebene noch sichtbar ist – ab 1,0 pixelt nichts):

| Ebene | max. Vergrößerung | Quellpixel / Bildschirmpixel |
|---|---:|---:|
| Milchstraße + Sonne | 1,55× | 1,29 |
| Ganymed | 1,50× | 11,8 |
| Europa | 2,13× | 10,9 |
| Jupiter | 9,00× | 1,85 |
| Io | 3,73× | 5,4 |
| Monolith | 8,93× | 1,92 |
| Raumschiff | 4,13× | 0,97 (nur im letzten Moment am Bildrand, mit Bewegungsunschärfe) |
| Raumstation | 2,14× | 1,87 |
| Innenraum + HAL | 1,74× | 1,72 |
| Sessel | 1,38× | 1,45 |

## Dateien

- `01_…` bis `11_…` – die Ebenen (PNG mit Transparenz)
- `2001_zoom_aufbau.jsx` – After-Effects-Skript, baut die Szene auf
- `vorschau_zoom_2001.mp4` – Vorschau der kompletten Fahrt (16 s, 1080p, mit Bewegungsunschärfe)
- `vorschau_start.jpg`, `vorschau_ende.jpg` – erster und letzter Frame in 4K
- `vorschau_ablauf.jpg` – 8 Frames der Fahrt
- `aufbau_ebenen.png` – Explosionsansicht des Ebenenaufbaus
- `quellcode/` – Python-Skripte, mit denen alles prozedural erzeugt wurde

## Ideen zum Weiterbauen

- Raumstation-Rad langsam drehen lassen (Ebene rotieren, Ankerpunkt auf die Nabe außerhalb des Bildes legen)
- HAL-Auge pulsieren lassen (Glow / Belichtung animieren)
- Musik: der langsame Aufbau passt perfekt zu einem großen Orchester-Crescendo
- Tiefenschärfe: Kamera → Tiefenschärfe an, Fokus auf den Monolithen

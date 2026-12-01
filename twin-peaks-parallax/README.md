# Depth Parallax – Twin Peaks

Assets für die Aufgabe „Depth Parallax“ (OM Grundlagen der Animation): sieben Tiefen-Ebenen im Format 16:9,
jede **3840 × 2160 px** (doppelter Spielraum für eine Full-HD-Komposition mit 1920 × 1080).

![Gesamtbild](vorschau_komplett.jpg)

## Ebenen (von hinten nach vorne)

| # | Datei | Inhalt | Transparent |
|---|-------|--------|-------------|
| 01 | `01_hintergrund_himmel.png` | Statischer Horizont/Hintergrund: Abendhimmel, Sterne, Sonnenglühen | nein (deckend) |
| 02 | `02_wolken.png` | Wolkenbänder, unten warm angestrahlt | ja |
| 03 | `03_berge_twin_peaks.png` | Die zwei schneebedeckten Gipfel + ferne Bergkette, Dunst | ja |
| 04 | `04_nebel.png` | Nebelbänder am Fuß der Berge | ja |
| 05 | `05_wald_hinten_wasserfall_lodge.png` | Ferner Waldhang, Felsklippe mit Wasserfall, Lodge mit erleuchteten Fenstern | ja |
| 06 | `06_wald_mitte.png` | Mittlere Reihe Douglasien | ja |
| 07 | `07_vordergrund_tanne_eule_schild.png` | Tannenstamm + Äste, Eule, Schild „Welcome to Twin Peaks“, Gras/Farne | ja |

Anforderung laut Aufgabe: statischer Horizont ✔ · Wolken ✔ · mindestens 3 weitere Ebenen ✔ (es sind 5).

PNGs mit **direktem (straight) Alpha**. Falls After Effects beim Import fragt: *Alpha interpretieren → Direkt – nicht maskiert*.

## Vorschlag für den Aufbau in After Effects (Kamerafahrt in die Tiefe)

Komposition 1920 × 1080, Kamera-Vorgabe **50 mm** (Zoom 2666,7, Kamera auf Z = −2666,7).
Alle Ebenen als 3D-Ebenen. Skalierung = 50 % × (2666,7 + Z) / 2666,7 – so füllt jede Ebene zu Beginn genau das Bild:

| Ebene | Position Z | Skalierung |
|-------|-----------:|-----------:|
| 01 Himmel | – (2D-Ebene, statisch) | 50 % |
| 02 Wolken | 11000 | 256 % |
| 03 Berge | 8000 | 200 % |
| 04 Nebel | 5000 | 144 % |
| 05 Wald hinten / Wasserfall / Lodge | 3500 | 116 % |
| 06 Wald Mitte | 1500 | 78 % |
| 07 Vordergrund | 0 | 50 % |

Kamerafahrt: Kamera-Z von −2666,7 auf etwa **−1350** animieren. Der Vordergrund wird dabei höchstens ca. 2× vergrößert –
das ist genau der Spielraum der 4K-Auflösung, es pixelt also nichts. Zielpunkt ungefähr Lodge und Wasserfall.

Optionale Extras:
- **Tiefenschärfe**: Kamera → Tiefenschärfe an, Fokusentfernung auf den mittleren Wald (~4100), Blende eher weit offen.
- **Leben im Bild**: Wolken (02) und Nebel (04) langsam in X driften lassen; *Turbulentes Versetzen* auf den Wasserfall;
  die Augen der Eule mit einer Maske auf Ebene 07 glühen oder blinzeln lassen; Fenster der Lodge flackern lassen.
- **Side Scroller**: gleicher Aufbau, Kamera in X statt in Z bewegen (oder die Ebenen in 2D lassen und von vorne nach
  hinten mit Geschwindigkeiten von etwa 1 : 0,64 : 0,43 : 0,35 : 0,25 : 0,2 verschieben).

## Vorschauen

- `vorschau_kamerafahrt_tiefe.mp4` – Test-Kamerafahrt in die Tiefe mit den Werten oben (8 s, 1080p)
- `vorschau_side_scroller.mp4` – seitliche Parallax-Bewegung (7 s, 1080p)
- `aufbau_ebenen.png` – Explosionsansicht des Ebenenaufbaus
- `vorschau_komplett.jpg` – alle Ebenen übereinander, 3840 × 2160

## Quellcode

Alles ist prozedural erzeugt (Python, NumPy, OpenCV, Pillow), siehe `quellcode/`.
Reihenfolge: `back.py` → `forest.py` → `fore.py` → `comp.py` / `anim.py` / `diagram.py`.
Der Ausgabepfad steht als `OUT` in `common.py`.

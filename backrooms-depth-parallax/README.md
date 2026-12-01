# Depth Parallax – Backrooms

Assets für die Aufgabe *Depth Parallax, Teil 1: Vorbereitung der Assets/Footages*
(OM Grundlagen der Animation, Hochschule Anhalt).

- **Thema:** Backrooms (endlose, gelb tapezierte Büroflure, Neonröhren, feuchter Teppich)
- **Art der Tiefendarstellung:** Kamerafahrt in die Tiefe
- **Format:** 16:9, alle Ebenen **3840 × 2160 px** (doppelte Full-HD-Auflösung, damit bei der Fahrt nichts pixelt)
- **Dateiformat:** PNG mit Alphakanal (straight alpha)

![Composite](vorschau/composite_start_1080p.jpg)

## Ebenen

| Nr. | Datei | Rolle in der Aufgabe | Inhalt |
|---|---|---|---|
| 00 | `ebenen/00_hintergrund.png` | **Statischer Horizont / Hintergrund** | endloser Gang, der im Dunst verschwindet (deckend) |
| 01 | `ebenen/01_wolken_dunst_fern.png` | **Wolken** (fern) | Dunstschwaden, halbtransparent |
| 02 | `ebenen/02_durchgang.png` | Ebene 1 | Querwand mit Tür, Durchgang in der rechten Wand |
| 03 | `ebenen/03_wolken_dunst_nah.png` | **Wolken** (nah) | Bodennebel und Dunst unter der Decke |
| 04 | `ebenen/04_saeulengang.png` | Ebene 2 | Säule rechts, dunkler Nebenraum links |
| 05 | `ebenen/05_vordergrund.png` | Ebene 3 (Vordergrund) | große Säule links, erste Leuchte |
| 06 | `ebenen/06_staub.png` | Extra | Staubpartikel direkt vor der Kamera |

In den Backrooms gibt es keinen Himmel. Deshalb übernehmen **Dunstschwaden** die Rolle der
Wolken-Ebenen: Sie liegen wie Wolken als halbtransparente Schicht zwischen den Raum-Ebenen
und verstärken die Tiefenwirkung (Luftperspektive).

Zusätzlich liegt in `licht/` zu jeder Raum-Ebene ein **Glow-Layer** (`*_glow.png`, schwarzer
Hintergrund). Er wird mit der Füllmethode **Addieren** direkt über die passende Ebene gelegt.
Über die Deckkraft lassen sich so flackernde Neonröhren animieren.

![Explosionsansicht](vorschau/explosionsansicht.png)

## Aufbau in After Effects

Komposition **1920 × 1080**, 25 fps. Alle Ebenen als 3D-Ebenen, Kamera mit Preset **50 mm**
(Zoom 2666,7 px, Startposition Z = −2666,7).

Die Werte sind so berechnet, dass in der Startposition **alle Ebenen exakt bildfüllend**
übereinanderliegen und die Kanten pixelgenau anschließen.
(Formeln: `Z = 2666,7 · (Tiefe / 4,5 − 1)`, `Skalierung = 50 % · Tiefe / 4,5`; 1 m entspricht 592,6 px.)

| Ebene | Tiefe | Position Z | Skalierung |
|---|---|---|---|
| 06_staub | 3 m | −888,9 | 33,3 % |
| 05_vordergrund (+ Glow) | 4,5 m | 0 | 50,0 % |
| 04_saeulengang (+ Glow) | 9 m | 2666,7 | 100,0 % |
| 03_wolken_dunst_nah | 11,5 m | 4148,1 | 127,8 % |
| 02_durchgang (+ Glow) | 14 m | 5629,6 | 155,6 % |
| 01_wolken_dunst_fern | 22 m | 10370,4 | 244,4 % |
| 00_hintergrund (+ Glow) | 35 m | 18074,1 | 388,9 % |

X/Y bleiben bei allen Ebenen auf 960 / 540. Glow-Layer bekommen dieselben Werte wie ihre
Ebene und liegen in der Ebenenreihenfolge direkt darüber.

**Kamerafahrt (wie im Vorschauvideo):** Kamera-Z von **−2666,7** auf **7407,4** (17 m nach vorn,
durch die Tür hindurch), mit Easy Ease. Die Kamera nur entlang Z bewegen. Kleine seitliche
Bewegungen gehen auch, größere Schwenks zeigen die Ränder der Ebenen.

**Tipps**
- Dunst- und Staub-Ebenen kurz bevor die Kamera sie erreicht über die Deckkraft ausblenden
  (03 etwa ab Kamera-Z ≈ 2500), sonst werden sie riesig und unscharf.
- Kamera-Tiefenschärfe einschalten: Fokus erst auf die Tür (Ebene 02), beim Durchfahren
  auf den Gang dahinter ziehen. Das kaschiert auch die starke Vergrößerung der Vordergrund-Ebenen.
- Ein leichtes Filmkorn und eine Vignette auf einer Einstellungsebene runden den Look ab.

## Vorschau

- `vorschau/composite_start.png`: alle Ebenen übereinander in 4K
- `vorschau/explosionsansicht.png`: schematischer Ebenenaufbau
- `vorschau/kamerafahrt_vorschau.mp4`: simulierte 10-s-Kamerafahrt mit genau den Werten oben,
  inklusive Tiefenschärfe und flackerndem Licht (dient als Test, dass beim Fahren keine Lücken entstehen)

## Neu erzeugen

Die Bilder werden prozedural erzeugt: Ein einfacher Raycaster rendert einen durchgehenden
Gang und schneidet ihn in Tiefenbänder. Alles hinter dem Schnitt einer Ebene ist transparent.
Säulen, Durchgänge und Leuchten erscheinen nur in der Ebene, zu deren Tiefenband sie gehören.

```bash
pip install numpy pillow scipy
python3 tools/render_layers.py          # Ebenen + Glow  (~4 min)
python3 tools/make_preview.py           # Composite, Explosionsansicht, Video (braucht ffmpeg)
```

Szene anpassen (Säulen, Durchgänge, Türposition, kaputte Leuchten, Ebenen-Tiefen):
Konstanten oben in `tools/render_layers.py`.

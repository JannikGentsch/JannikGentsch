#!/usr/bin/env python3
"""
Erzeugt zwei After-Effects-Skripte (ExtendScript), die das komplette AE-Projekt aufbauen:

  ae/twin_peaks_parallax.jsx            statische Fassung (Kamerafahrt + Tiefenschärfe)
  ae/twin_peaks_parallax_animiert.jsx   zusätzlich alle Animationen (Ampel, Neon, Eule, Autos, …)

In After Effects: Datei > Skripte > Skriptdatei ausführen … und die .jsx wählen. Das Skript
importiert alle PNGs, legt Komposition, 3D-Ebenen, Kamera und Keyframes an und speichert das
Projekt als .aep im Ordner ae/.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import preview as P  # noqa: E402

ROOT = P.ROOT
MAN = P.MAN
F = MAN["F"]
CAM = MAN["camera"]
DURATION = P.DURATION
FPS = 25

GROUPS = {"Hintergrund": "01 Hintergrund", "Black Lodge": "02 Black Lodge",
          "Roadhouse innen": "03 Roadhouse innen", "Stadt": "04 Stadt", "Wald": "05 Wald",
          "Animierte Teile": "06 Animierte Teile", "Variante": "07 Variante Dämmerung (ausgeblendet)"}

# Schärfe-Ziel (Tiefe D) über die Zeit: Roadhouse -> Schild -> Roadhouse -> Bühne -> Vorhang -> Sessel
FOCUS = [(0, 16000), (6, 16000), (10, 9000), (13, 9000), (16, 16000), (31, 16000), (33, CAM["window_plane"] + 480),
         (41, CAM["window_plane"] + 480), (43, CAM["curtain_plane"]), (45, 16732), (DURATION, 16732)]


def lin(keys, t):
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t0 <= t <= t1:
            return v0 + (v1 - v0) * (t - t0) / (t1 - t0)
    return keys[-1][1]


def camera_data():
    m = P.tangents(P.KEYS)
    keys = [dict(t=t, z=round(D - F, 3), speed=round(abs(mi), 3)) for (t, D), mi in zip(P.KEYS, m)]
    focus = []
    t = 0.0
    while t <= DURATION + 1e-6:
        fd = max(30.0, lin(FOCUS, t) - P.CAMF(t))
        focus.append([round(t, 2), round(fd, 1)])
        t += 0.5
    return dict(zoom=round(F, 2), keys=keys, focus=focus, aperture=25, blur=100)


def layer_data(L, enabled=True, group=None):
    d = dict(path=f"{L['dir']}/{L['file']}.png", name=f"{L['file']} – {L['title']}",
             group=GROUPS[group or L["group"]], z=round(L["D"] - F, 3), scale=round(L["ae_scale"], 4),
             enabled=enabled)
    tracks = L.get("tracks", [])
    pos_tracks = [tr for tr in tracks if tr["prop"] in ("x", "y", "z")]
    if pos_tracks:
        times = sorted({k[0] for tr in pos_tracks for k in tr["keys"]})
        keys = []
        for t in times:
            st = P.layer_state(dict(L, tracks=pos_tracks), t)
            keys.append([t, [round(960 + st["x"], 3), round(540 + st["y"], 3), round(st["D"] - F, 3)]])
        d["pos"] = keys
        d["posHold"] = any(tr["interp"] == "hold" for tr in pos_tracks)
    op = [tr for tr in tracks if tr["prop"] == "opacity"]
    if op:
        d["op"] = op[0]["keys"]
        d["opHold"] = op[0]["interp"] == "hold"
    return d


JSX = r'''// Twin Peaks – Depth Parallax · After-Effects-Projekt (%(variant)s)
// Erzeugt von tools/make_ae.py – nicht von Hand bearbeiten, sondern neu erzeugen.
//
// Benutzung: After Effects öffnen > Datei > Skripte > Skriptdatei ausführen … > diese Datei wählen.
// Das Skript muss im Ordner "ae" neben den Ordnern "png", "png_anim" und "png_variante" liegen.
// Es importiert alle Ebenen, baut Komposition, 3D-Ebenen und Kamera auf und speichert das Projekt
// als "%(save)s" in diesem Ordner.
(function () {
    var DATA = %(data)s;

    var here = new File($.fileName).parent;
    var root = here.parent;
    app.beginUndoGroup("Twin Peaks – Depth Parallax");
    if (!app.project) { app.newProject(); }
    var proj = app.project;

    var comp = proj.items.addComp(DATA.comp, 1920, 1080, 1, DATA.duration, DATA.fps);
    comp.bgColor = [0, 0, 0];

    var folders = {};
    function folder(name) {
        if (!folders[name]) { folders[name] = proj.items.addFolder(name); }
        return folders[name];
    }

    var missing = [];
    for (var i = 0; i < DATA.layers.length; i++) {
        var d = DATA.layers[i];
        var f = new File(root.fsName + "/" + d.path);
        if (!f.exists) { missing.push(d.path); continue; }
        var item = proj.importFile(new ImportOptions(f));
        item.parentFolder = folder(d.group);
        var L = comp.layers.add(item);
        L.name = d.name;
        L.threeDLayer = true;
        var tr = L.property("ADBE Transform Group");
        tr.property("ADBE Scale").setValue([d.scale, d.scale, d.scale]);
        var pos = tr.property("ADBE Position");
        if (d.pos) {
            for (var k = 0; k < d.pos.length; k++) { pos.setValueAtTime(d.pos[k][0], d.pos[k][1]); }
            for (var k2 = 1; k2 <= pos.numKeys; k2++) {
                pos.setSpatialTangentsAtKey(k2, [0, 0, 0], [0, 0, 0]);
                var pt = d.posHold ? KeyframeInterpolationType.HOLD : KeyframeInterpolationType.LINEAR;
                pos.setInterpolationTypeAtKey(k2, pt, pt);
            }
        } else {
            pos.setValue([960, 540, d.z]);
        }
        if (d.op) {
            var op = tr.property("ADBE Opacity");
            for (var j = 0; j < d.op.length; j++) { op.setValueAtTime(d.op[j][0], d.op[j][1]); }
            var it = d.opHold ? KeyframeInterpolationType.HOLD : KeyframeInterpolationType.LINEAR;
            for (var j2 = 1; j2 <= op.numKeys; j2++) { op.setInterpolationTypeAtKey(j2, it, it); }
        }
        if (d.enabled === false) { L.enabled = false; }
    }

    // ---------------------------------------------------------------- Kamera (Einknoten, 50 mm)
    var cam = comp.layers.addCamera("Kamera 50 mm", [960, 540]);
    cam.autoOrient = AutoOrientType.NO_AUTO_ORIENT;
    var opts = cam.property("ADBE Camera Options Group");
    opts.property("ADBE Camera Zoom").setValue(DATA.camera.zoom);
    var cpos = cam.property("ADBE Transform Group").property("ADBE Position");
    var ck = DATA.camera.keys;
    for (var c = 0; c < ck.length; c++) { cpos.setValueAtTime(ck[c].t, [960, 540, ck[c].z]); }
    for (var c2 = 1; c2 <= cpos.numKeys; c2++) {
        // gerade Bahn entlang Z; Tempo exakt wie in der Vorschau (monotone kubische Kurve)
        cpos.setSpatialTangentsAtKey(c2, [0, 0, 0], [0, 0, 0]);
        cpos.setInterpolationTypeAtKey(c2, KeyframeInterpolationType.BEZIER, KeyframeInterpolationType.BEZIER);
        var sp = ck[c2 - 1].speed;
        cpos.setTemporalEaseAtKey(c2, [new KeyframeEase(sp, 33.333)], [new KeyframeEase(sp, 33.333)]);
    }
    // Tiefenschärfe
    opts.property("ADBE Camera Depth of Field").setValue(1);
    opts.property("ADBE Camera Aperture").setValue(DATA.camera.aperture);
    opts.property("ADBE Camera Blur Level").setValue(DATA.camera.blur);
    var fd = opts.property("ADBE Camera Focus Distance");
    var fk = DATA.camera.focus;
    for (var q = 0; q < fk.length; q++) { fd.setValueAtTime(fk[q][0], fk[q][1]); }

    comp.openInViewer();
    var saved = "";
    try {
        var target = new File(here.fsName + "/" + DATA.save);
        proj.save(target);
        saved = "\nGespeichert als: " + target.fsName;
    } catch (e) { saved = "\nBitte das Projekt selbst speichern (Datei > Speichern unter)."; }
    app.endUndoGroup();
    var msg = "Twin Peaks – Depth Parallax: " + (DATA.layers.length - missing.length) + " Ebenen + Kamera angelegt." + saved;
    if (missing.length) { msg += "\n\nFehlende Dateien (" + missing.length + "):\n" + missing.join("\n"); }
    alert(msg);
})();
'''


def build(animated):
    layers = []
    entries = MAN["anim_layers"] if animated else MAN["layers"]
    for L in sorted(entries, key=lambda L: -(L.get("tracks") and next(
            (tr["keys"][0][1] for tr in L["tracks"] if tr["prop"] == "z"), None) or L["D"])):
        layers.append(layer_data(L))
    for V in MAN["variants"]:
        layers.append(layer_data(V, enabled=False, group="Variante"))
    name = "twin_peaks_parallax_animiert" if animated else "twin_peaks_parallax"
    data = dict(comp="Twin Peaks – Depth Parallax" + (" (animiert)" if animated else ""),
                duration=DURATION, fps=FPS, layers=layers, camera=camera_data(), save=name + ".aep")
    js = JSX % dict(variant="animiert" if animated else "statisch", save=name + ".aep",
                    data=json.dumps(data, ensure_ascii=False, indent=1))
    path = os.path.join(ROOT, "ae", name + ".jsx")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("﻿" + js)   # BOM: AE liest Umlaute dann sicher als UTF-8
    print(path, len(layers), "Ebenen")


if __name__ == "__main__":
    build(False)
    build(True)

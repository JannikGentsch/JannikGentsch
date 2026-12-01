// 2001 – Depth Zoom: baut die komplette Szene in After Effects auf.
// Benutzung: Datei > Skripts > Skriptdatei ausfuehren... und diese Datei waehlen.
// Die PNGs muessen im selben Ordner liegen wie dieses Skript.
(function () {
    app.beginUndoGroup("2001 Depth Zoom");
    var folder = File($.fileName).parent;
    var proj = app.project || app.newProject();
    var comp = proj.items.addComp("2001_Depth_Zoom", 1920, 1080, 1, 16, 25);
    // Name, Datei, statisch (2D), Position X, Y, Z, Skalierung %  – von hinten nach vorne
    var L = [
        ["Sterne", "01_sterne_statisch.png", true, 960.0, 540.0, 0.0, 50.000],
        ["Milchstrasse + Sonne", "02_milchstrasse_sonne.png", false, 960.0, 540.0, 37333.3, 749.991],
        ["Ganymed", "03_mond_ganymed.png", false, 960.0, -2496.0, 19333.3, 46.749],
        ["Europa", "04_mond_europa.png", false, 960.0, -1312.5, 16333.3, 30.875],
        ["Jupiter", "05_jupiter.png", false, 960.0, 540.0, 13333.3, 36.000],
        ["Io", "06_mond_io.png", false, 960.0, -325.8, 12133.3, 27.750],
        ["Monolith", "07_monolith.png", false, 1673.8, 904.5, 10833.3, 29.582],
        ["Raumschiff", "08_raumschiff.png", false, 960.0, 540.0, 3833.3, 60.937],
        ["Raumstation", "09_raumstation_rad.png", false, 960.0, 540.0, 1533.3, 39.375],
        ["Innenraum + HAL", "10_innenraum_fenster_hal.png", false, 960.0, 540.0, 0.0, 33.333],
        ["Sessel", "11_sessel_vordergrund.png", false, 960.0, 540.0, -666.7, 37.500]
    ];
    for (var i = 0; i < L.length; i++) {
        var f = new File(folder.fsName + "/" + L[i][1]);
        if (!f.exists) { alert("Datei nicht gefunden: " + L[i][1]); return; }
        var item = proj.importFile(new ImportOptions(f));
        try { item.mainSource.alphaMode = AlphaMode.STRAIGHT; } catch (e) {}
        var lay = comp.layers.add(item);
        lay.name = L[i][0];
        var tr = lay.property("ADBE Transform Group");
        if (L[i][2]) {
            tr.property("ADBE Position").setValue([L[i][3], L[i][4]]);
            tr.property("ADBE Scale").setValue([L[i][6], L[i][6]]);
        } else {
            lay.threeDLayer = true;
            lay.motionBlur = true;
            tr.property("ADBE Position").setValue([L[i][3], L[i][4], L[i][5]]);
            tr.property("ADBE Scale").setValue([L[i][6], L[i][6], L[i][6]]);
        }
    }
    var cam = comp.layers.addCamera("Kamera 50mm", [960, 540]);
    cam.autoOrient = AutoOrientType.NO_AUTO_ORIENT;
    cam.property("ADBE Camera Options Group").property("ADBE Camera Zoom").setValue(2666.7);
    var pos = cam.property("ADBE Transform Group").property("ADBE Position");
    pos.setValue([960, 540, -2666.7]);
    pos.expression = "// Kamerafahrt in die Tiefe – Jupiter wird gleichmaessig (exponentiell) groesser\nvar dauer = 16;      // Sekunden\nvar D = 16000;     // Abstand Kamera -> Jupiter\nvar zoomEnde = 9;    // Endvergroesserung von Jupiter\nvar t = clamp(time / dauer, 0, 1);\nvar e = t * t * (3 - 2 * t);   // ease in / ease out\nvar c = D * (1 - Math.pow(zoomEnde, -e));\n[960, 540, -2666.7 + c]";
    comp.motionBlur = true;
    comp.openInViewer();
    app.endUndoGroup();
})();

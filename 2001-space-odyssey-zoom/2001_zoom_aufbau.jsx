// 2001 - Depth Zoom: baut die komplette Szene in After Effects auf.
// Benutzung: Datei > Skripts > Skriptdatei ausfuehren... und diese Datei waehlen.
// Die PNGs muessen im selben Ordner liegen wie dieses Skript.
(function () {
    app.beginUndoGroup("2001 Depth Zoom");
    var folder = File($.fileName).parent;
    var proj = app.project || app.newProject();
    var comp = proj.items.addComp("2001_Depth_Zoom", 1920, 1080, 1, 20, 25);
    // Name, Datei, statisch (2D), Position X, Y, Z, Skalierung %  - von hinten nach vorne
    var L = [
        ["Sterne", "01_sterne_statisch.png", true, 960.0, 540.0, 0.0, 50.000],
        ["Milchstrasse + Sonne", "02_milchstrasse_sonne.png", false, 960.0, 540.0, 37333.3, 749.991],
        ["Ganymed", "03_mond_ganymed.png", false, 5819.9, -450.0, 21333.3, 46.285],
        ["Europa", "04_mond_europa.png", false, -1380.0, -995.6, 16833.3, 27.160],
        ["Jupiter", "05_jupiter.png", false, 960.0, 540.0, 13333.3, 36.000],
        ["Monolith", "06_monolith.png", false, 960.0, 540.0, 12333.3, 11.416],
        ["Kallisto", "07_mond_kallisto.png", false, 2265.0, 1260.0, 9333.3, 21.000],
        ["Io", "08_mond_io.png", false, 285.0, 135.0, 6333.3, 18.000],
        ["Raumschiff", "09_raumschiff.png", false, 960.0, 540.0, 3833.3, 60.937],
        ["Raumstation", "10_raumstation_rad.png", false, 960.0, 540.0, 1533.3, 39.375],
        ["Innenraum + HAL", "11_innenraum_fenster_hal.png", false, 960.0, 540.0, 0.0, 33.333],
        ["Sessel", "12_sessel_vordergrund.png", false, 960.0, 540.0, -666.7, 37.500]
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
    pos.expression = "// Kamerafahrt in den Monolithen - er wird gleichmaessig (exponentiell) groesser\nvar dauer = 15;      // Sekunden Fahrt\nvar D = 15000;     // Abstand Kamera -> Monolith\nvar zoomEnde = 44;    // Endvergroesserung des Monolithen\nvar t = clamp(time / dauer, 0, 1);\nvar e = t * t * (3 - 2 * t);   // ease in / ease out\nvar c = D * (1 - Math.pow(zoomEnde, -e));\n[960, 540, -2666.7 + c]";
    // HAL-Auge: 2D-Ebenen in der Bildmitte, sobald der Monolith das Bild fuellt
    var O = [
        ["HAL Auge - Linse", "13_hal_auge_linse.png", false, [[14, 0], [14.6, 100]]],
        ["HAL Auge - Leuchten", "14_hal_auge_leuchten.png", true, [[14.6, 0], [14.9, 60], [15, 15], [15.15, 80], [15.3, 40], [16.2, 100]]]
    ];
    for (var j = 0; j < O.length; j++) {
        var fo = new File(folder.fsName + "/" + O[j][1]);
        if (!fo.exists) { alert("Datei nicht gefunden: " + O[j][1]); return; }
        var it = proj.importFile(new ImportOptions(fo));
        try { it.mainSource.alphaMode = AlphaMode.STRAIGHT; } catch (e) {}
        var ol = comp.layers.add(it);
        ol.name = O[j][0];
        var otr = ol.property("ADBE Transform Group");
        otr.property("ADBE Position").setValue([960, 540]);
        otr.property("ADBE Scale").setValue([38.0, 38.0]);
        var op = otr.property("ADBE Opacity");
        var ks = O[j][3];
        for (var k = 0; k < ks.length; k++) op.setValueAtTime(ks[k][0], ks[k][1]);
        if (O[j][2]) {
            ol.blendingMode = BlendingMode.ADD;
            op.expression = "// ruhiges Pulsieren nach dem Einschalten\nvar start = 16.2; var periode = 2.4;\ntime > start ? 88 + 12 * Math.cos(2 * Math.PI * (time - start) / periode) : value";
        }
    }
    comp.motionBlur = true;
    comp.openInViewer();
    app.endUndoGroup();
})();

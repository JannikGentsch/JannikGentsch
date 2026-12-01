// Twin Peaks – Depth Parallax · After-Effects-Projekt (statisch)
// Erzeugt von tools/make_ae.py – nicht von Hand bearbeiten, sondern neu erzeugen.
//
// Benutzung: After Effects öffnen > Datei > Skripte > Skriptdatei ausführen … > diese Datei wählen.
// Das Skript muss im Ordner "ae" neben den Ordnern "png", "png_anim" und "png_variante" liegen.
// Es importiert alle Ebenen, baut Komposition, 3D-Ebenen und Kamera auf und speichert das Projekt
// als "twin_peaks_parallax.aep" in diesem Ordner.
(function () {
    var DATA = {
 "comp": "Twin Peaks – Depth Parallax",
 "duration": 51,
 "fps": 25,
 "layers": [
  {
   "path": "png/01_sky.png",
   "name": "01_sky – Himmel – statischer Horizont",
   "group": "01 Hintergrund",
   "z": 57333.333,
   "scale": 1125.0,
   "enabled": true
  },
  {
   "path": "png/02_mountains.png",
   "name": "02_mountains – Berge – die zwei Gipfel",
   "group": "01 Hintergrund",
   "z": 37333.333,
   "scale": 750.0,
   "enabled": true
  },
  {
   "path": "png/03_clouds.png",
   "name": "03_clouds – Wolken",
   "group": "01 Hintergrund",
   "z": 27333.333,
   "scale": 562.5,
   "enabled": true
  },
  {
   "path": "png/04_ridge.png",
   "name": "04_ridge – Ferne Waldkante",
   "group": "01 Hintergrund",
   "z": 21333.333,
   "scale": 450.0,
   "enabled": true
  },
  {
   "path": "png/05_greatnorthern.png",
   "name": "05_greatnorthern – Klippe, Wasserfall & Hotel 'Great Northern'",
   "group": "01 Hintergrund",
   "z": 17333.333,
   "scale": 375.0,
   "enabled": true
  },
  {
   "path": "png/06_sawmill.png",
   "name": "06_sawmill – Sägewerk mit Rauch",
   "group": "01 Hintergrund",
   "z": 16333.333,
   "scale": 356.25,
   "enabled": true
  },
  {
   "path": "png/07_lodge_back.png",
   "name": "07_lodge_back – Lodge – Rückwand: roter Vorhang",
   "group": "02 Black Lodge",
   "z": 14219.333,
   "scale": 14.094,
   "enabled": true
  },
  {
   "path": "png/08_lodge_floor5.png",
   "name": "08_lodge_floor5 – Lodge – Zickzack-Boden 5/5",
   "group": "02 Black Lodge",
   "z": 14177.333,
   "scale": 13.3065,
   "enabled": true
  },
  {
   "path": "png/09_lodge_floor4.png",
   "name": "09_lodge_floor4 – Lodge – Zickzack-Boden 4/5",
   "group": "02 Black Lodge",
   "z": 14135.333,
   "scale": 12.519,
   "enabled": true
  },
  {
   "path": "png/10_lodge_venus.png",
   "name": "10_lodge_venus – Lodge – Venus-Statue",
   "group": "02 Black Lodge",
   "z": 14134.493,
   "scale": 12.5032,
   "enabled": true
  },
  {
   "path": "png/11_lodge_floor3.png",
   "name": "11_lodge_floor3 – Lodge – Zickzack-Boden 3/5",
   "group": "02 Black Lodge",
   "z": 14096.133,
   "scale": 11.784,
   "enabled": true
  },
  {
   "path": "png/12_lodge_lamp.png",
   "name": "12_lodge_lamp – Lodge – Stehlampe",
   "group": "02 Black Lodge",
   "z": 14095.293,
   "scale": 11.7682,
   "enabled": true
  },
  {
   "path": "png/13_lodge_floor2.png",
   "name": "13_lodge_floor2 – Lodge – Zickzack-Boden 2/5",
   "group": "02 Black Lodge",
   "z": 14065.333,
   "scale": 5.6032,
   "enabled": true
  },
  {
   "path": "png/14_lodge_chairs.png",
   "name": "14_lodge_chairs – Lodge – zwei Sessel",
   "group": "02 Black Lodge",
   "z": 14064.493,
   "scale": 5.5954,
   "enabled": true
  },
  {
   "path": "png/15_lodge_beam.png",
   "name": "15_lodge_beam – Lodge – Lichtkegel von oben",
   "group": "02 Black Lodge",
   "z": 14040.133,
   "scale": 10.734,
   "enabled": true
  },
  {
   "path": "png/16_lodge_floor1.png",
   "name": "16_lodge_floor1 – Lodge – Zickzack-Boden 1/5",
   "group": "02 Black Lodge",
   "z": 14009.333,
   "scale": 5.0782,
   "enabled": true
  },
  {
   "path": "png/17_lodge_drapes.png",
   "name": "17_lodge_drapes – Lodge – Vorhänge vorne (Rahmung)",
   "group": "02 Black Lodge",
   "z": 13995.333,
   "scale": 4.947,
   "enabled": true
  },
  {
   "path": "png/18_stage_curtain.png",
   "name": "18_stage_curtain – Bühne – Lametta-Vorhang mit Spalt (Portal zur Lodge)",
   "group": "03 Roadhouse innen",
   "z": 13883.333,
   "scale": 3.897,
   "enabled": true
  },
  {
   "path": "png/19_stage_beams.png",
   "name": "19_stage_beams – Bühne – farbige Lichtkegel",
   "group": "03 Roadhouse innen",
   "z": 13873.333,
   "scale": 7.6065,
   "enabled": true
  },
  {
   "path": "png/20_stage_deck2.png",
   "name": "20_stage_deck2 – Bühne – Boden hinten",
   "group": "03 Roadhouse innen",
   "z": 13853.333,
   "scale": 7.2315,
   "enabled": true
  },
  {
   "path": "png/21_stage_mic.png",
   "name": "21_stage_mic – Bühne – Mikrofon & Lichtkegel",
   "group": "03 Roadhouse innen",
   "z": 13850.333,
   "scale": 7.1752,
   "enabled": true
  },
  {
   "path": "png/22_stage_deck1.png",
   "name": "22_stage_deck1 – Bühne – Boden vorne",
   "group": "03 Roadhouse innen",
   "z": 13818.333,
   "scale": 6.5752,
   "enabled": true
  },
  {
   "path": "png/23_proscenium.png",
   "name": "23_proscenium – Saal – Bühnenwand mit Bühnenöffnung",
   "group": "03 Roadhouse innen",
   "z": 13813.333,
   "scale": 7.1042,
   "enabled": true
  },
  {
   "path": "png/24_room_floor3.png",
   "name": "24_room_floor3 – Saal – Holzboden hinten",
   "group": "03 Roadhouse innen",
   "z": 13733.333,
   "scale": 12.7083,
   "enabled": true
  },
  {
   "path": "png/25_room_tables_far.png",
   "name": "25_room_tables_far – Saal – Tische & Stühle hinten",
   "group": "03 Roadhouse innen",
   "z": 13730.333,
   "scale": 12.6521,
   "enabled": true
  },
  {
   "path": "png/26_room_floor2.png",
   "name": "26_room_floor2 – Saal – Holzboden Mitte",
   "group": "03 Roadhouse innen",
   "z": 13663.333,
   "scale": 11.3958,
   "enabled": true
  },
  {
   "path": "png/27_room_tables_near.png",
   "name": "27_room_tables_near – Saal – Tische & Stühle vorne",
   "group": "03 Roadhouse innen",
   "z": 13660.333,
   "scale": 11.3396,
   "enabled": true
  },
  {
   "path": "png/28_room_lamps.png",
   "name": "28_room_lamps – Saal – Hängelampen",
   "group": "03 Roadhouse innen",
   "z": 13563.333,
   "scale": 9.5208,
   "enabled": true
  },
  {
   "path": "png/29_room_floor1.png",
   "name": "29_room_floor1 – Saal – Holzboden vorne",
   "group": "03 Roadhouse innen",
   "z": 13483.333,
   "scale": 8.0208,
   "enabled": true
  },
  {
   "path": "png/30_roadhouse.png",
   "name": "30_roadhouse – Roadhouse mit Fenster (Portal 1)",
   "group": "04 Stadt",
   "z": 13333.333,
   "scale": 9.4896,
   "enabled": true
  },
  {
   "path": "png/31_town_ground.png",
   "name": "31_town_ground – Straße vor dem Roadhouse",
   "group": "04 Stadt",
   "z": 13323.333,
   "scale": 299.8125,
   "enabled": true
  },
  {
   "path": "png/32_street.png",
   "name": "32_street – Straßenzeile: Diner, Häuser, Wasserturm",
   "group": "04 Stadt",
   "z": 11833.333,
   "scale": 135.9375,
   "enabled": true
  },
  {
   "path": "png/33_trafficlight.png",
   "name": "33_trafficlight – Ampel an der Leitung",
   "group": "04 Stadt",
   "z": 10333.333,
   "scale": 121.875,
   "enabled": true
  },
  {
   "path": "png/34_verge1.png",
   "name": "34_verge1 – Grünstreifen & Büsche am Straßenrand 1/3",
   "group": "04 Stadt",
   "z": 9633.333,
   "scale": 230.625,
   "enabled": true
  },
  {
   "path": "png/35_roadside_far.png",
   "name": "35_roadside_far – Straßenrand: Zaun, Pick-up, Briefkasten",
   "group": "04 Stadt",
   "z": 9333.333,
   "scale": 112.5,
   "enabled": true
  },
  {
   "path": "png/36_car.png",
   "name": "36_car – Auto mit Scheinwerfern (Gegenverkehr)",
   "group": "04 Stadt",
   "z": 9133.333,
   "scale": 6.7708,
   "enabled": true
  },
  {
   "path": "png/37_verge2.png",
   "name": "37_verge2 – Grünstreifen & Büsche am Straßenrand 2/3",
   "group": "04 Stadt",
   "z": 8333.333,
   "scale": 206.25,
   "enabled": true
  },
  {
   "path": "png/38_roadside_near.png",
   "name": "38_roadside_near – Straßenrand: Telefonmasten, Bank, Büsche",
   "group": "04 Stadt",
   "z": 7833.333,
   "scale": 98.4375,
   "enabled": true
  },
  {
   "path": "png/39_logtruck.png",
   "name": "39_logtruck – Holztransporter",
   "group": "04 Stadt",
   "z": 7533.333,
   "scale": 7.2917,
   "enabled": true
  },
  {
   "path": "png/40_verge3.png",
   "name": "40_verge3 – Grünstreifen & Büsche am Straßenrand 3/3",
   "group": "04 Stadt",
   "z": 7133.333,
   "scale": 183.75,
   "enabled": true
  },
  {
   "path": "png/41_sign.png",
   "name": "41_sign – Schild 'Welcome to Twin Peaks'",
   "group": "05 Wald",
   "z": 6333.333,
   "scale": 84.375,
   "enabled": true
  },
  {
   "path": "png/42_forest_band.png",
   "name": "42_forest_band – Waldhänge & Baumreihen vor der Stadt",
   "group": "05 Wald",
   "z": 4333.333,
   "scale": 131.25,
   "enabled": true
  },
  {
   "path": "png/43_fog.png",
   "name": "43_fog – Nebelbänke",
   "group": "05 Wald",
   "z": 2833.333,
   "scale": 103.125,
   "enabled": true
  },
  {
   "path": "png/44_firs_back.png",
   "name": "44_firs_back – Tannen hinten (dichte Reihen)",
   "group": "05 Wald",
   "z": 2333.333,
   "scale": 93.75,
   "enabled": true
  },
  {
   "path": "png/45_ghostwood.png",
   "name": "45_ghostwood – Holzschild 'Ghostwood National Forest'",
   "group": "05 Wald",
   "z": 1833.333,
   "scale": 42.1875,
   "enabled": true
  },
  {
   "path": "png/46_firs_mid.png",
   "name": "46_firs_mid – Tannen Mitte",
   "group": "05 Wald",
   "z": 1333.333,
   "scale": 75.0,
   "enabled": true
  },
  {
   "path": "png/47_firs_mid2.png",
   "name": "47_firs_mid2 – Tannen halbnah",
   "group": "05 Wald",
   "z": 533.333,
   "scale": 60.0,
   "enabled": true
  },
  {
   "path": "png/48_firs_near.png",
   "name": "48_firs_near – Tannen nah",
   "group": "05 Wald",
   "z": -166.667,
   "scale": 46.875,
   "enabled": true
  },
  {
   "path": "png/49_fog_front.png",
   "name": "49_fog_front – Nebelschleier vorne",
   "group": "05 Wald",
   "z": -866.667,
   "scale": 33.75,
   "enabled": true
  },
  {
   "path": "png/50_foreground.png",
   "name": "50_foreground – Vordergrund: Äste & Farne",
   "group": "05 Wald",
   "z": -1466.667,
   "scale": 22.5,
   "enabled": true
  },
  {
   "path": "png_variante/01_sky_daemmerung.png",
   "name": "01_sky_daemmerung – Himmel – Dämmerung",
   "group": "07 Variante Dämmerung (ausgeblendet)",
   "z": 57333.333,
   "scale": 1125.0,
   "enabled": false
  },
  {
   "path": "png_variante/02_mountains_daemmerung.png",
   "name": "02_mountains_daemmerung – Berge – Dämmerung",
   "group": "07 Variante Dämmerung (ausgeblendet)",
   "z": 37333.333,
   "scale": 750.0,
   "enabled": false
  },
  {
   "path": "png_variante/03_clouds_daemmerung.png",
   "name": "03_clouds_daemmerung – Wolken – Dämmerung",
   "group": "07 Variante Dämmerung (ausgeblendet)",
   "z": 27333.333,
   "scale": 562.5,
   "enabled": false
  }
 ],
 "camera": {
  "zoom": 2666.67,
  "keys": [
   {
    "t": 0,
    "z": -2666.667,
    "speed": 0.0
   },
   {
    "t": 2,
    "z": -2546.667,
    "speed": 180.0
   },
   {
    "t": 9,
    "z": 933.333,
    "speed": 648.571
   },
   {
    "t": 15,
    "z": 5733.333,
    "speed": 741.667
   },
   {
    "t": 21,
    "z": 9833.333,
    "speed": 571.667
   },
   {
    "t": 26,
    "z": 12133.333,
    "speed": 336.25
   },
   {
    "t": 30,
    "z": 12983.333,
    "speed": 174.25
   },
   {
    "t": 32.5,
    "z": 13323.333,
    "speed": 72.918
   },
   {
    "t": 34.5,
    "z": 13373.333,
    "speed": 13.364
   },
   {
    "t": 38.5,
    "z": 13428.333,
    "speed": 39.025
   },
   {
    "t": 42.5,
    "z": 13783.333,
    "speed": 63.375
   },
   {
    "t": 45,
    "z": 13878.333,
    "speed": 19.44
   },
   {
    "t": 47.5,
    "z": 13894.533,
    "speed": 0.0
   },
   {
    "t": 51,
    "z": 13894.533,
    "speed": 0.0
   }
  ],
  "focus": [
   [
    0.0,
    16000
   ],
   [
    0.5,
    15998.1
   ],
   [
    1.0,
    15985.0
   ],
   [
    1.5,
    15949.4
   ],
   [
    2.0,
    15880.0
   ],
   [
    2.5,
    15773.2
   ],
   [
    3.0,
    15634.4
   ],
   [
    3.5,
    15466.2
   ],
   [
    4.0,
    15271.1
   ],
   [
    4.5,
    15051.7
   ],
   [
    5.0,
    14810.5
   ],
   [
    5.5,
    14550.0
   ],
   [
    6.0,
    14272.8
   ],
   [
    6.5,
    13106.3
   ],
   [
    7.0,
    11928.3
   ],
   [
    7.5,
    10741.0
   ],
   [
    8.0,
    9547.2
   ],
   [
    8.5,
    8349.4
   ],
   [
    9.0,
    7150.0
   ],
   [
    9.5,
    5936.4
   ],
   [
    10.0,
    4697.1
   ],
   [
    10.5,
    4311.4
   ],
   [
    11.0,
    3908.7
   ],
   [
    11.5,
    3493.4
   ],
   [
    12.0,
    3069.8
   ],
   [
    12.5,
    2642.4
   ],
   [
    13.0,
    2215.4
   ],
   [
    13.5,
    2960.0
   ],
   [
    14.0,
    3713.9
   ],
   [
    14.5,
    4481.3
   ],
   [
    15.0,
    5266.7
   ],
   [
    15.5,
    6062.9
   ],
   [
    16.0,
    6860.6
   ],
   [
    16.5,
    6494.4
   ],
   [
    17.0,
    6131.9
   ],
   [
    17.5,
    5774.2
   ],
   [
    18.0,
    5422.5
   ],
   [
    18.5,
    5077.9
   ],
   [
    19.0,
    4741.5
   ],
   [
    19.5,
    4414.4
   ],
   [
    20.0,
    4097.7
   ],
   [
    20.5,
    3792.5
   ],
   [
    21.0,
    3500.0
   ],
   [
    21.5,
    3219.2
   ],
   [
    22.0,
    2948.7
   ],
   [
    22.5,
    2688.9
   ],
   [
    23.0,
    2440.2
   ],
   [
    23.5,
    2202.9
   ],
   [
    24.0,
    1977.3
   ],
   [
    24.5,
    1763.9
   ],
   [
    25.0,
    1562.9
   ],
   [
    25.5,
    1374.9
   ],
   [
    26.0,
    1200.0
   ],
   [
    26.5,
    1044.3
   ],
   [
    27.0,
    910.7
   ],
   [
    27.5,
    795.3
   ],
   [
    28.0,
    694.0
   ],
   [
    28.5,
    602.8
   ],
   [
    29.0,
    517.8
   ],
   [
    29.5,
    434.8
   ],
   [
    30.0,
    350.0
   ],
   [
    30.5,
    264.7
   ],
   [
    31.0,
    185.1
   ],
   [
    31.5,
    234.1
   ],
   [
    32.0,
    294.8
   ],
   [
    32.5,
    370.0
   ],
   [
    33.0,
    462.9
   ],
   [
    33.5,
    450.1
   ],
   [
    34.0,
    444.7
   ],
   [
    34.5,
    440.0
   ],
   [
    35.0,
    434.7
   ],
   [
    35.5,
    431.2
   ],
   [
    36.0,
    428.5
   ],
   [
    36.5,
    425.3
   ],
   [
    37.0,
    420.6
   ],
   [
    37.5,
    413.0
   ],
   [
    38.0,
    401.6
   ],
   [
    38.5,
    385.0
   ],
   [
    39.0,
    358.3
   ],
   [
    39.5,
    319.5
   ],
   [
    40.0,
    272.1
   ],
   [
    40.5,
    219.7
   ],
   [
    41.0,
    165.7
   ],
   [
    41.5,
    131.3
   ],
   [
    42.0,
    102.4
   ],
   [
    42.5,
    82.5
   ],
   [
    43.0,
    71.4
   ],
   [
    43.5,
    93.9
   ],
   [
    44.0,
    121.2
   ],
   [
    44.5,
    152.5
   ],
   [
    45.0,
    187.0
   ],
   [
    45.5,
    179.1
   ],
   [
    46.0,
    174.3
   ],
   [
    46.5,
    171.8
   ],
   [
    47.0,
    170.9
   ],
   [
    47.5,
    170.8
   ],
   [
    48.0,
    170.8
   ],
   [
    48.5,
    170.8
   ],
   [
    49.0,
    170.8
   ],
   [
    49.5,
    170.8
   ],
   [
    50.0,
    170.8
   ],
   [
    50.5,
    170.8
   ],
   [
    51.0,
    170.8
   ]
  ],
  "aperture": 25,
  "blur": 100
 },
 "save": "twin_peaks_parallax.aep"
};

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

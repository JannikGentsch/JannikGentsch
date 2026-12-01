// Twin Peaks – Depth Parallax · After-Effects-Projekt (animiert)
// Erzeugt von tools/make_ae.py – nicht von Hand bearbeiten, sondern neu erzeugen.
//
// Benutzung: After Effects öffnen > Datei > Skripte > Skriptdatei ausführen … > diese Datei wählen.
// Das Skript muss im Ordner "ae" neben den Ordnern "png", "png_anim" und "png_variante" liegen.
// Es importiert alle Ebenen, baut Komposition, 3D-Ebenen und Kamera auf und speichert das Projekt
// als "twin_peaks_parallax_animiert.aep" in diesem Ordner.
(function () {
    var DATA = {
 "comp": "Twin Peaks – Depth Parallax (animiert)",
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
   "enabled": true,
   "pos": [
    [
     0,
     [
      960,
      540.0,
      27333.333
     ]
    ],
    [
     51.0,
     [
      1410,
      540.0,
      27333.333
     ]
    ]
   ],
   "posHold": false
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
   "path": "png_anim/06_sawmill.png",
   "name": "06_sawmill – Sägewerk mit Rauch",
   "group": "01 Hintergrund",
   "z": 16333.333,
   "scale": 356.25,
   "enabled": true
  },
  {
   "path": "png_anim/06_sawmill__smoke.png",
   "name": "06_sawmill__smoke – Rauch aus dem Sägewerk",
   "group": "06 Animierte Teile",
   "z": 16333.333,
   "scale": 356.25,
   "enabled": true,
   "pos": [
    [
     0,
     [
      960,
      540,
      16333.333
     ]
    ],
    [
     51.0,
     [
      1174,
      455,
      16333.333
     ]
    ]
   ],
   "posHold": false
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
   "path": "png_anim/12_lodge_lamp.png",
   "name": "12_lodge_lamp – Lodge – Stehlampe",
   "group": "02 Black Lodge",
   "z": 14095.293,
   "scale": 11.7682,
   "enabled": true
  },
  {
   "path": "png_anim/12_lodge_lamp__glow.png",
   "name": "12_lodge_lamp__glow – Lichtschein der Stehlampe",
   "group": "06 Animierte Teile",
   "z": 14095.293,
   "scale": 11.7682,
   "enabled": true,
   "op": [
    [
     0.0,
     100
    ],
    [
     30.34,
     21
    ],
    [
     30.39,
     100
    ],
    [
     30.45,
     21
    ],
    [
     30.51,
     100
    ],
    [
     33.63,
     36
    ],
    [
     33.78,
     100
    ],
    [
     33.87,
     16
    ],
    [
     33.93,
     100
    ],
    [
     34.17,
     14
    ],
    [
     34.22,
     100
    ],
    [
     36.43,
     37
    ],
    [
     36.58,
     100
    ],
    [
     36.65,
     30
    ],
    [
     36.71,
     100
    ],
    [
     38.36,
     40
    ],
    [
     38.52,
     100
    ],
    [
     38.61,
     32
    ],
    [
     38.67,
     100
    ],
    [
     39.55,
     24
    ],
    [
     39.62,
     100
    ],
    [
     39.73,
     40
    ],
    [
     39.79,
     100
    ],
    [
     40.79,
     41
    ],
    [
     40.87,
     100
    ],
    [
     43.54,
     25
    ],
    [
     43.7,
     100
    ],
    [
     44.84,
     11
    ],
    [
     44.94,
     100
    ],
    [
     45.05,
     7
    ],
    [
     45.11,
     100
    ],
    [
     45.17,
     16
    ],
    [
     45.3,
     100
    ],
    [
     46.09,
     45
    ],
    [
     46.18,
     100
    ],
    [
     46.26,
     13
    ],
    [
     46.32,
     100
    ],
    [
     47.57,
     19
    ],
    [
     47.65,
     100
    ],
    [
     48.13,
     41
    ],
    [
     48.25,
     100
    ],
    [
     48.31,
     14
    ],
    [
     48.37,
     100
    ],
    [
     50.18,
     14
    ],
    [
     50.3,
     100
    ],
    [
     50.37,
     23
    ],
    [
     50.43,
     100
    ],
    [
     50.48,
     41
    ],
    [
     50.62,
     100
    ]
   ],
   "opHold": true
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
   "path": "png_anim/15_lodge_beam__beam.png",
   "name": "15_lodge_beam__beam – Lichtkegel in der Lodge",
   "group": "06 Animierte Teile",
   "z": 14040.133,
   "scale": 10.734,
   "enabled": true,
   "op": [
    [
     0.0,
     100
    ],
    [
     0.51,
     49
    ],
    [
     0.9,
     100
    ],
    [
     1.08,
     75
    ],
    [
     1.26,
     100
    ],
    [
     1.35,
     59
    ],
    [
     1.41,
     100
    ],
    [
     2.62,
     51
    ],
    [
     2.87,
     100
    ],
    [
     3.05,
     46
    ],
    [
     3.22,
     100
    ],
    [
     3.3,
     72
    ],
    [
     3.36,
     100
    ],
    [
     4.32,
     53
    ],
    [
     4.45,
     100
    ],
    [
     4.58,
     56
    ],
    [
     4.87,
     100
    ],
    [
     5.69,
     60
    ],
    [
     6.0,
     100
    ],
    [
     10.63,
     49
    ],
    [
     10.91,
     100
    ],
    [
     11.02,
     60
    ],
    [
     11.08,
     100
    ],
    [
     11.51,
     62
    ],
    [
     11.9,
     100
    ],
    [
     16.15,
     56
    ],
    [
     16.34,
     100
    ],
    [
     16.63,
     48
    ],
    [
     16.96,
     100
    ],
    [
     19.38,
     70
    ],
    [
     19.77,
     100
    ],
    [
     20.21,
     61
    ],
    [
     20.35,
     100
    ],
    [
     20.5,
     60
    ],
    [
     20.87,
     100
    ],
    [
     21.37,
     45
    ],
    [
     21.54,
     100
    ],
    [
     21.61,
     58
    ],
    [
     21.67,
     100
    ],
    [
     22.62,
     72
    ],
    [
     22.97,
     100
    ],
    [
     23.04,
     50
    ],
    [
     23.1,
     100
    ],
    [
     25.28,
     51
    ],
    [
     25.67,
     100
    ],
    [
     26.39,
     68
    ],
    [
     26.49,
     100
    ],
    [
     26.55,
     58
    ],
    [
     26.61,
     100
    ],
    [
     27.14,
     58
    ],
    [
     27.36,
     100
    ],
    [
     29.14,
     48
    ],
    [
     29.33,
     100
    ],
    [
     29.38,
     61
    ],
    [
     29.44,
     100
    ],
    [
     30.34,
     60
    ],
    [
     30.68,
     100
    ],
    [
     38.51,
     46
    ],
    [
     38.63,
     100
    ],
    [
     38.71,
     62
    ],
    [
     38.77,
     100
    ],
    [
     41.49,
     74
    ],
    [
     41.69,
     100
    ],
    [
     41.8,
     51
    ],
    [
     41.86,
     100
    ],
    [
     46.02,
     74
    ],
    [
     46.13,
     100
    ]
   ],
   "opHold": true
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
   "path": "png_anim/18_stage_curtain__left.png",
   "name": "18_stage_curtain__left – Vorhang links",
   "group": "06 Animierte Teile",
   "z": 13883.333,
   "scale": 3.897,
   "enabled": true,
   "pos": [
    [
     0,
     [
      960,
      540.0,
      13883.333
     ]
    ],
    [
     42,
     [
      960.0,
      540.0,
      13883.333
     ]
    ],
    [
     45,
     [
      865,
      540.0,
      13883.333
     ]
    ]
   ],
   "posHold": false
  },
  {
   "path": "png_anim/18_stage_curtain__right.png",
   "name": "18_stage_curtain__right – Vorhang rechts",
   "group": "06 Animierte Teile",
   "z": 13883.333,
   "scale": 3.897,
   "enabled": true,
   "pos": [
    [
     0,
     [
      960,
      540.0,
      13883.333
     ]
    ],
    [
     42,
     [
      960.0,
      540.0,
      13883.333
     ]
    ],
    [
     45,
     [
      1055,
      540.0,
      13883.333
     ]
    ]
   ],
   "posHold": false
  },
  {
   "path": "png_anim/19_stage_beams__a.png",
   "name": "19_stage_beams__a – Lichtkegel A",
   "group": "06 Animierte Teile",
   "z": 13873.333,
   "scale": 7.6065,
   "enabled": true,
   "op": [
    [
     0,
     100
    ],
    [
     2,
     15
    ],
    [
     4,
     100
    ],
    [
     6,
     15
    ],
    [
     8,
     100
    ],
    [
     10,
     15
    ],
    [
     12,
     100
    ],
    [
     14,
     15
    ],
    [
     16,
     100
    ],
    [
     18,
     15
    ],
    [
     20,
     100
    ],
    [
     22,
     15
    ],
    [
     24,
     100
    ],
    [
     26,
     15
    ],
    [
     28,
     100
    ],
    [
     30,
     15
    ],
    [
     32,
     100
    ],
    [
     34,
     15
    ],
    [
     36,
     100
    ],
    [
     38,
     15
    ],
    [
     40,
     100
    ],
    [
     42,
     15
    ],
    [
     44,
     100
    ],
    [
     46,
     15
    ],
    [
     48,
     100
    ],
    [
     50,
     15
    ]
   ],
   "opHold": false
  },
  {
   "path": "png_anim/19_stage_beams__b.png",
   "name": "19_stage_beams__b – Lichtkegel B",
   "group": "06 Animierte Teile",
   "z": 13873.333,
   "scale": 7.6065,
   "enabled": true,
   "op": [
    [
     0,
     15
    ],
    [
     2,
     100
    ],
    [
     4,
     15
    ],
    [
     6,
     100
    ],
    [
     8,
     15
    ],
    [
     10,
     100
    ],
    [
     12,
     15
    ],
    [
     14,
     100
    ],
    [
     16,
     15
    ],
    [
     18,
     100
    ],
    [
     20,
     15
    ],
    [
     22,
     100
    ],
    [
     24,
     15
    ],
    [
     26,
     100
    ],
    [
     28,
     15
    ],
    [
     30,
     100
    ],
    [
     32,
     15
    ],
    [
     34,
     100
    ],
    [
     36,
     15
    ],
    [
     38,
     100
    ],
    [
     40,
     15
    ],
    [
     42,
     100
    ],
    [
     44,
     15
    ],
    [
     46,
     100
    ],
    [
     48,
     15
    ],
    [
     50,
     100
    ]
   ],
   "opHold": false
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
   "path": "png_anim/23_proscenium.png",
   "name": "23_proscenium – Saal – Bühnenwand mit Bühnenöffnung",
   "group": "03 Roadhouse innen",
   "z": 13813.333,
   "scale": 7.1042,
   "enabled": true
  },
  {
   "path": "png_anim/23_proscenium__neon.png",
   "name": "23_proscenium__neon – Neon 'Bang Bang Bar'",
   "group": "06 Animierte Teile",
   "z": 13813.333,
   "scale": 7.1042,
   "enabled": true,
   "op": [
    [
     0.0,
     100
    ],
    [
     0.91,
     32
    ],
    [
     1.02,
     100
    ],
    [
     4.3,
     16
    ],
    [
     4.35,
     100
    ],
    [
     5.35,
     60
    ],
    [
     5.42,
     100
    ],
    [
     11.46,
     44
    ],
    [
     11.56,
     100
    ],
    [
     11.66,
     54
    ],
    [
     11.72,
     100
    ],
    [
     14.19,
     45
    ],
    [
     14.33,
     100
    ],
    [
     14.43,
     42
    ],
    [
     14.49,
     100
    ],
    [
     15.69,
     54
    ],
    [
     15.73,
     100
    ],
    [
     19.96,
     47
    ],
    [
     20.12,
     100
    ],
    [
     21.8,
     35
    ],
    [
     21.95,
     100
    ],
    [
     28.99,
     21
    ],
    [
     29.04,
     100
    ],
    [
     29.16,
     35
    ],
    [
     29.22,
     100
    ],
    [
     32.5,
     38
    ],
    [
     32.59,
     100
    ],
    [
     34.03,
     41
    ],
    [
     34.15,
     100
    ],
    [
     37.97,
     54
    ],
    [
     38.14,
     100
    ],
    [
     41.85,
     54
    ],
    [
     41.91,
     100
    ],
    [
     49.74,
     47
    ],
    [
     49.86,
     100
    ],
    [
     49.97,
     41
    ],
    [
     50.03,
     100
    ]
   ],
   "opHold": true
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
   "path": "png_anim/25_room_tables_far.png",
   "name": "25_room_tables_far – Saal – Tische & Stühle hinten",
   "group": "03 Roadhouse innen",
   "z": 13730.333,
   "scale": 12.6521,
   "enabled": true
  },
  {
   "path": "png_anim/25_room_tables_far__candles.png",
   "name": "25_room_tables_far__candles – Kerzenschein",
   "group": "06 Animierte Teile",
   "z": 13730.333,
   "scale": 12.6521,
   "enabled": true,
   "op": [
    [
     0.0,
     100
    ],
    [
     0.65,
     79
    ],
    [
     0.86,
     100
    ],
    [
     1.75,
     56
    ],
    [
     1.99,
     100
    ],
    [
     3.9,
     82
    ],
    [
     4.1,
     100
    ],
    [
     4.18,
     62
    ],
    [
     4.24,
     100
    ],
    [
     4.76,
     55
    ],
    [
     4.94,
     100
    ],
    [
     5.01,
     82
    ],
    [
     5.07,
     100
    ],
    [
     6.04,
     79
    ],
    [
     6.14,
     100
    ],
    [
     6.24,
     59
    ],
    [
     6.3,
     100
    ],
    [
     6.3,
     61
    ],
    [
     6.53,
     100
    ],
    [
     6.64,
     81
    ],
    [
     6.7,
     100
    ],
    [
     6.93,
     71
    ],
    [
     7.18,
     100
    ],
    [
     7.33,
     76
    ],
    [
     7.57,
     100
    ],
    [
     9.06,
     66
    ],
    [
     9.19,
     100
    ],
    [
     9.25,
     57
    ],
    [
     9.31,
     100
    ],
    [
     9.55,
     55
    ],
    [
     9.74,
     100
    ],
    [
     10.01,
     80
    ],
    [
     10.14,
     100
    ],
    [
     10.4,
     76
    ],
    [
     10.56,
     100
    ],
    [
     10.68,
     56
    ],
    [
     10.74,
     100
    ],
    [
     11.66,
     56
    ],
    [
     11.88,
     100
    ],
    [
     12.19,
     55
    ],
    [
     12.37,
     100
    ],
    [
     12.43,
     84
    ],
    [
     12.49,
     100
    ],
    [
     12.63,
     83
    ],
    [
     12.84,
     100
    ],
    [
     13.12,
     71
    ],
    [
     13.26,
     100
    ],
    [
     13.34,
     79
    ],
    [
     13.55,
     100
    ],
    [
     13.57,
     58
    ],
    [
     13.81,
     100
    ],
    [
     13.91,
     83
    ],
    [
     13.97,
     100
    ],
    [
     14.24,
     71
    ],
    [
     14.48,
     100
    ],
    [
     14.55,
     60
    ],
    [
     14.61,
     100
    ],
    [
     14.67,
     76
    ],
    [
     14.77,
     100
    ],
    [
     14.89,
     85
    ],
    [
     14.98,
     100
    ],
    [
     15.32,
     73
    ],
    [
     15.45,
     100
    ],
    [
     15.85,
     57
    ],
    [
     16.0,
     100
    ],
    [
     16.02,
     80
    ],
    [
     16.19,
     100
    ],
    [
     16.29,
     83
    ],
    [
     16.35,
     100
    ],
    [
     17.01,
     58
    ],
    [
     17.23,
     100
    ],
    [
     17.33,
     64
    ],
    [
     17.56,
     100
    ],
    [
     22.4,
     84
    ],
    [
     22.63,
     100
    ],
    [
     23.07,
     69
    ],
    [
     23.28,
     100
    ],
    [
     23.36,
     59
    ],
    [
     23.42,
     100
    ],
    [
     23.73,
     84
    ],
    [
     23.98,
     100
    ],
    [
     24.44,
     58
    ],
    [
     24.58,
     100
    ],
    [
     24.68,
     81
    ],
    [
     24.74,
     100
    ],
    [
     25.04,
     78
    ],
    [
     25.25,
     100
    ],
    [
     25.98,
     66
    ],
    [
     26.19,
     100
    ],
    [
     26.41,
     78
    ],
    [
     26.57,
     100
    ],
    [
     26.81,
     74
    ],
    [
     27.05,
     100
    ],
    [
     27.05,
     63
    ],
    [
     27.23,
     100
    ],
    [
     27.64,
     74
    ],
    [
     27.86,
     100
    ],
    [
     28.15,
     77
    ],
    [
     28.33,
     100
    ],
    [
     28.62,
     81
    ],
    [
     28.85,
     100
    ],
    [
     31.33,
     71
    ],
    [
     31.58,
     100
    ],
    [
     31.7,
     83
    ],
    [
     31.92,
     100
    ],
    [
     32.7,
     77
    ],
    [
     32.91,
     100
    ],
    [
     33.01,
     72
    ],
    [
     33.07,
     100
    ],
    [
     33.8,
     74
    ],
    [
     33.95,
     100
    ],
    [
     34.63,
     56
    ],
    [
     34.83,
     100
    ],
    [
     34.91,
     75
    ],
    [
     34.97,
     100
    ],
    [
     35.14,
     74
    ],
    [
     35.33,
     100
    ],
    [
     35.42,
     62
    ],
    [
     35.48,
     100
    ],
    [
     35.51,
     65
    ],
    [
     35.62,
     100
    ],
    [
     35.68,
     56
    ],
    [
     35.74,
     100
    ],
    [
     36.16,
     73
    ],
    [
     36.3,
     100
    ],
    [
     36.48,
     55
    ],
    [
     36.72,
     100
    ],
    [
     36.93,
     58
    ],
    [
     37.08,
     100
    ],
    [
     37.4,
     73
    ],
    [
     37.48,
     100
    ],
    [
     37.57,
     65
    ],
    [
     37.63,
     100
    ],
    [
     38.21,
     80
    ],
    [
     38.45,
     100
    ],
    [
     39.57,
     66
    ],
    [
     39.76,
     100
    ],
    [
     39.85,
     72
    ],
    [
     39.91,
     100
    ],
    [
     42.01,
     73
    ],
    [
     42.26,
     100
    ],
    [
     43.75,
     58
    ],
    [
     43.83,
     100
    ],
    [
     44.47,
     74
    ],
    [
     44.57,
     100
    ],
    [
     44.89,
     62
    ],
    [
     45.04,
     100
    ],
    [
     45.16,
     66
    ],
    [
     45.22,
     100
    ],
    [
     47.38,
     73
    ],
    [
     47.62,
     100
    ],
    [
     47.74,
     70
    ],
    [
     47.8,
     100
    ],
    [
     48.15,
     85
    ],
    [
     48.29,
     100
    ],
    [
     48.51,
     59
    ],
    [
     48.67,
     100
    ],
    [
     49.06,
     78
    ],
    [
     49.19,
     100
    ],
    [
     49.2,
     63
    ],
    [
     49.37,
     100
    ],
    [
     50.39,
     63
    ],
    [
     50.51,
     100
    ],
    [
     50.63,
     64
    ],
    [
     50.69,
     100
    ]
   ],
   "opHold": true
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
   "path": "png_anim/27_room_tables_near.png",
   "name": "27_room_tables_near – Saal – Tische & Stühle vorne",
   "group": "03 Roadhouse innen",
   "z": 13660.333,
   "scale": 11.3396,
   "enabled": true
  },
  {
   "path": "png_anim/27_room_tables_near__candles.png",
   "name": "27_room_tables_near__candles – Kerzenschein",
   "group": "06 Animierte Teile",
   "z": 13660.333,
   "scale": 11.3396,
   "enabled": true,
   "op": [
    [
     0.0,
     100
    ],
    [
     1.05,
     70
    ],
    [
     1.27,
     100
    ],
    [
     1.32,
     75
    ],
    [
     1.38,
     100
    ],
    [
     1.8,
     66
    ],
    [
     2.01,
     100
    ],
    [
     2.23,
     77
    ],
    [
     2.44,
     100
    ],
    [
     2.96,
     61
    ],
    [
     3.15,
     100
    ],
    [
     4.24,
     79
    ],
    [
     4.37,
     100
    ],
    [
     5.61,
     58
    ],
    [
     5.75,
     100
    ],
    [
     6.83,
     58
    ],
    [
     6.99,
     100
    ],
    [
     7.08,
     64
    ],
    [
     7.14,
     100
    ],
    [
     9.16,
     61
    ],
    [
     9.34,
     100
    ],
    [
     9.64,
     82
    ],
    [
     9.88,
     100
    ],
    [
     10.57,
     79
    ],
    [
     10.77,
     100
    ],
    [
     10.78,
     73
    ],
    [
     10.93,
     100
    ],
    [
     11.02,
     58
    ],
    [
     11.08,
     100
    ],
    [
     12.49,
     59
    ],
    [
     12.66,
     100
    ],
    [
     12.91,
     70
    ],
    [
     13.02,
     100
    ],
    [
     13.09,
     81
    ],
    [
     13.15,
     100
    ],
    [
     13.95,
     78
    ],
    [
     14.03,
     100
    ],
    [
     14.1,
     82
    ],
    [
     14.16,
     100
    ],
    [
     14.81,
     66
    ],
    [
     14.94,
     100
    ],
    [
     15.03,
     57
    ],
    [
     15.28,
     100
    ],
    [
     16.19,
     84
    ],
    [
     16.34,
     100
    ],
    [
     16.46,
     82
    ],
    [
     16.52,
     100
    ],
    [
     17.26,
     68
    ],
    [
     17.49,
     100
    ],
    [
     18.55,
     69
    ],
    [
     18.72,
     100
    ],
    [
     19.07,
     77
    ],
    [
     19.16,
     100
    ],
    [
     19.25,
     79
    ],
    [
     19.31,
     100
    ],
    [
     19.43,
     59
    ],
    [
     19.52,
     100
    ],
    [
     19.82,
     69
    ],
    [
     19.94,
     100
    ],
    [
     20.14,
     81
    ],
    [
     20.29,
     100
    ],
    [
     20.49,
     69
    ],
    [
     20.66,
     100
    ],
    [
     20.73,
     64
    ],
    [
     20.79,
     100
    ],
    [
     21.88,
     75
    ],
    [
     22.02,
     100
    ],
    [
     23.73,
     73
    ],
    [
     23.87,
     100
    ],
    [
     23.95,
     70
    ],
    [
     24.01,
     100
    ],
    [
     25.06,
     64
    ],
    [
     25.3,
     100
    ],
    [
     25.38,
     57
    ],
    [
     25.44,
     100
    ],
    [
     25.46,
     58
    ],
    [
     25.67,
     100
    ],
    [
     25.97,
     81
    ],
    [
     26.21,
     100
    ],
    [
     26.27,
     83
    ],
    [
     26.33,
     100
    ],
    [
     26.97,
     78
    ],
    [
     27.12,
     100
    ],
    [
     27.57,
     58
    ],
    [
     27.73,
     100
    ],
    [
     27.83,
     73
    ],
    [
     28.02,
     100
    ],
    [
     28.12,
     58
    ],
    [
     28.18,
     100
    ],
    [
     28.25,
     69
    ],
    [
     28.44,
     100
    ],
    [
     29.1,
     59
    ],
    [
     29.3,
     100
    ],
    [
     29.36,
     82
    ],
    [
     29.54,
     100
    ],
    [
     31.03,
     76
    ],
    [
     31.19,
     100
    ],
    [
     31.29,
     82
    ],
    [
     31.53,
     100
    ],
    [
     32.54,
     63
    ],
    [
     32.69,
     100
    ],
    [
     32.73,
     84
    ],
    [
     32.95,
     100
    ],
    [
     33.07,
     58
    ],
    [
     33.13,
     100
    ],
    [
     34.43,
     84
    ],
    [
     34.56,
     100
    ],
    [
     36.26,
     58
    ],
    [
     36.34,
     100
    ],
    [
     37.02,
     56
    ],
    [
     37.19,
     100
    ],
    [
     37.27,
     57
    ],
    [
     37.33,
     100
    ],
    [
     40.64,
     83
    ],
    [
     40.85,
     100
    ],
    [
     41.13,
     77
    ],
    [
     41.22,
     100
    ],
    [
     41.31,
     69
    ],
    [
     41.37,
     100
    ],
    [
     41.83,
     57
    ],
    [
     41.92,
     100
    ],
    [
     41.94,
     60
    ],
    [
     42.11,
     100
    ],
    [
     42.17,
     72
    ],
    [
     42.23,
     100
    ],
    [
     42.56,
     62
    ],
    [
     42.68,
     100
    ],
    [
     44.29,
     60
    ],
    [
     44.44,
     100
    ],
    [
     44.5,
     72
    ],
    [
     44.56,
     100
    ],
    [
     45.59,
     61
    ],
    [
     45.77,
     100
    ],
    [
     45.85,
     68
    ],
    [
     45.91,
     100
    ],
    [
     46.24,
     72
    ],
    [
     46.49,
     100
    ],
    [
     47.33,
     79
    ],
    [
     47.52,
     100
    ],
    [
     48.26,
     60
    ],
    [
     48.5,
     100
    ],
    [
     48.83,
     56
    ],
    [
     48.92,
     100
    ],
    [
     49.0,
     58
    ],
    [
     49.2,
     100
    ],
    [
     49.22,
     79
    ],
    [
     49.39,
     100
    ],
    [
     49.48,
     83
    ],
    [
     49.54,
     100
    ],
    [
     49.77,
     77
    ],
    [
     49.93,
     100
    ],
    [
     50.06,
     59
    ],
    [
     50.25,
     100
    ],
    [
     50.37,
     57
    ],
    [
     50.43,
     100
    ]
   ],
   "opHold": true
  },
  {
   "path": "png_anim/28_room_lamps.png",
   "name": "28_room_lamps – Saal – Hängelampen",
   "group": "03 Roadhouse innen",
   "z": 13563.333,
   "scale": 9.5208,
   "enabled": true
  },
  {
   "path": "png_anim/28_room_lamps__glow.png",
   "name": "28_room_lamps__glow – Lichtschein der Hängelampen",
   "group": "06 Animierte Teile",
   "z": 13563.333,
   "scale": 9.5208,
   "enabled": true,
   "op": [
    [
     0.0,
     100
    ],
    [
     0.98,
     63
    ],
    [
     1.04,
     100
    ],
    [
     1.13,
     53
    ],
    [
     1.19,
     100
    ],
    [
     1.34,
     41
    ],
    [
     1.45,
     100
    ],
    [
     1.63,
     55
    ],
    [
     1.68,
     100
    ],
    [
     2.01,
     62
    ],
    [
     2.08,
     100
    ],
    [
     4.23,
     74
    ],
    [
     4.33,
     100
    ],
    [
     4.44,
     50
    ],
    [
     4.5,
     100
    ],
    [
     4.89,
     51
    ],
    [
     4.95,
     100
    ],
    [
     5.44,
     62
    ],
    [
     5.57,
     100
    ],
    [
     7.55,
     42
    ],
    [
     7.6,
     100
    ],
    [
     7.7,
     55
    ],
    [
     7.76,
     100
    ],
    [
     8.7,
     56
    ],
    [
     8.82,
     100
    ],
    [
     8.93,
     64
    ],
    [
     8.99,
     100
    ],
    [
     9.69,
     58
    ],
    [
     9.81,
     100
    ],
    [
     13.07,
     74
    ],
    [
     13.15,
     100
    ],
    [
     13.23,
     66
    ],
    [
     13.29,
     100
    ],
    [
     13.71,
     41
    ],
    [
     13.81,
     100
    ],
    [
     17.43,
     71
    ],
    [
     17.55,
     100
    ],
    [
     17.65,
     61
    ],
    [
     17.71,
     100
    ],
    [
     19.88,
     69
    ],
    [
     19.98,
     100
    ],
    [
     21.59,
     42
    ],
    [
     21.72,
     100
    ],
    [
     24.33,
     69
    ],
    [
     24.5,
     100
    ],
    [
     24.58,
     63
    ],
    [
     24.64,
     100
    ],
    [
     24.7,
     46
    ],
    [
     24.8,
     100
    ],
    [
     24.86,
     67
    ],
    [
     24.92,
     100
    ],
    [
     25.26,
     54
    ],
    [
     25.34,
     100
    ],
    [
     25.55,
     59
    ],
    [
     25.65,
     100
    ],
    [
     29.93,
     50
    ],
    [
     30.09,
     100
    ],
    [
     31.2,
     74
    ],
    [
     31.36,
     100
    ],
    [
     31.43,
     48
    ],
    [
     31.49,
     100
    ],
    [
     32.15,
     61
    ],
    [
     32.26,
     100
    ],
    [
     32.31,
     55
    ],
    [
     32.37,
     100
    ],
    [
     33.52,
     73
    ],
    [
     33.64,
     100
    ],
    [
     35.45,
     64
    ],
    [
     35.58,
     100
    ],
    [
     35.69,
     67
    ],
    [
     35.75,
     100
    ],
    [
     40.94,
     54
    ],
    [
     41.09,
     100
    ],
    [
     41.36,
     42
    ],
    [
     41.49,
     100
    ],
    [
     41.56,
     46
    ],
    [
     41.62,
     100
    ],
    [
     42.66,
     40
    ],
    [
     42.7,
     100
    ],
    [
     42.76,
     53
    ],
    [
     42.82,
     100
    ],
    [
     42.89,
     61
    ],
    [
     43.05,
     100
    ],
    [
     43.12,
     52
    ],
    [
     43.18,
     100
    ],
    [
     44.31,
     70
    ],
    [
     44.37,
     100
    ],
    [
     45.93,
     43
    ],
    [
     46.04,
     100
    ],
    [
     46.12,
     49
    ],
    [
     46.18,
     100
    ],
    [
     50.59,
     41
    ],
    [
     50.65,
     100
    ]
   ],
   "opHold": true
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
   "path": "png_anim/30_roadhouse.png",
   "name": "30_roadhouse – Roadhouse mit Fenster (Portal 1)",
   "group": "04 Stadt",
   "z": 13333.333,
   "scale": 9.4896,
   "enabled": true
  },
  {
   "path": "png_anim/30_roadhouse__neon.png",
   "name": "30_roadhouse__neon – Neon 'Roadhouse'",
   "group": "06 Animierte Teile",
   "z": 13333.333,
   "scale": 9.4896,
   "enabled": true,
   "op": [
    [
     0.0,
     100
    ],
    [
     0.41,
     49
    ],
    [
     0.57,
     100
    ],
    [
     0.66,
     35
    ],
    [
     0.72,
     100
    ],
    [
     3.73,
     19
    ],
    [
     3.88,
     100
    ],
    [
     3.99,
     34
    ],
    [
     4.05,
     100
    ],
    [
     8.15,
     35
    ],
    [
     8.19,
     100
    ],
    [
     8.93,
     56
    ],
    [
     9.11,
     100
    ],
    [
     9.16,
     39
    ],
    [
     9.22,
     100
    ],
    [
     17.22,
     25
    ],
    [
     17.31,
     100
    ],
    [
     17.39,
     35
    ],
    [
     17.47,
     100
    ],
    [
     18.22,
     25
    ],
    [
     18.3,
     100
    ],
    [
     19.27,
     53
    ],
    [
     19.32,
     100
    ],
    [
     22.25,
     60
    ],
    [
     22.32,
     100
    ],
    [
     22.69,
     47
    ],
    [
     22.77,
     100
    ],
    [
     30.65,
     52
    ],
    [
     30.75,
     100
    ],
    [
     31.78,
     55
    ],
    [
     31.9,
     100
    ],
    [
     33.91,
     17
    ],
    [
     34.04,
     100
    ],
    [
     34.14,
     34
    ],
    [
     34.2,
     100
    ],
    [
     34.74,
     47
    ],
    [
     34.86,
     100
    ],
    [
     36.2,
     38
    ],
    [
     36.3,
     100
    ],
    [
     38.41,
     37
    ],
    [
     38.5,
     100
    ],
    [
     38.55,
     47
    ],
    [
     38.61,
     100
    ],
    [
     50.29,
     33
    ],
    [
     50.41,
     100
    ],
    [
     50.5,
     59
    ],
    [
     50.56,
     100
    ]
   ],
   "opHold": true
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
   "path": "png_anim/32_street.png",
   "name": "32_street – Straßenzeile: Diner, Häuser, Wasserturm",
   "group": "04 Stadt",
   "z": 11833.333,
   "scale": 135.9375,
   "enabled": true
  },
  {
   "path": "png_anim/32_street__neon_pie.png",
   "name": "32_street__neon_pie – Neon 'Cherry Pie'",
   "group": "06 Animierte Teile",
   "z": 11833.333,
   "scale": 135.9375,
   "enabled": true,
   "op": [
    [
     0.0,
     100
    ],
    [
     6.94,
     18
    ],
    [
     7.12,
     100
    ],
    [
     7.22,
     48
    ],
    [
     7.28,
     100
    ],
    [
     9.75,
     42
    ],
    [
     9.83,
     100
    ],
    [
     11.76,
     34
    ],
    [
     11.83,
     100
    ],
    [
     14.68,
     58
    ],
    [
     14.86,
     100
    ],
    [
     16.17,
     17
    ],
    [
     16.24,
     100
    ],
    [
     16.33,
     29
    ],
    [
     16.39,
     100
    ],
    [
     17.45,
     39
    ],
    [
     17.61,
     100
    ],
    [
     18.21,
     30
    ],
    [
     18.25,
     100
    ],
    [
     18.34,
     60
    ],
    [
     18.4,
     100
    ],
    [
     20.89,
     55
    ],
    [
     20.96,
     100
    ],
    [
     23.91,
     49
    ],
    [
     24.07,
     100
    ],
    [
     25.04,
     58
    ],
    [
     25.22,
     100
    ],
    [
     25.32,
     47
    ],
    [
     25.38,
     100
    ],
    [
     26.76,
     37
    ],
    [
     26.87,
     100
    ],
    [
     28.42,
     31
    ],
    [
     28.57,
     100
    ],
    [
     33.68,
     41
    ],
    [
     33.79,
     100
    ],
    [
     36.65,
     25
    ],
    [
     36.76,
     100
    ],
    [
     36.85,
     22
    ],
    [
     36.91,
     100
    ],
    [
     42.21,
     56
    ],
    [
     42.29,
     100
    ],
    [
     42.41,
     47
    ],
    [
     42.47,
     100
    ],
    [
     44.03,
     44
    ],
    [
     44.14,
     100
    ],
    [
     44.97,
     38
    ],
    [
     45.04,
     100
    ],
    [
     47.21,
     52
    ],
    [
     47.26,
     100
    ]
   ],
   "opHold": true
  },
  {
   "path": "png/36_car.png",
   "name": "36_car – Auto mit Scheinwerfern (Gegenverkehr)",
   "group": "04 Stadt",
   "z": 9133.333,
   "scale": 6.7708,
   "enabled": true,
   "pos": [
    [
     0,
     [
      960.0,
      540.0,
      10933.333
     ]
    ],
    [
     51.0,
     [
      960.0,
      540.0,
      1753.333
     ]
    ]
   ],
   "posHold": false
  },
  {
   "path": "png_anim/33_trafficlight.png",
   "name": "33_trafficlight – Ampel an der Leitung",
   "group": "04 Stadt",
   "z": 10333.333,
   "scale": 121.875,
   "enabled": true
  },
  {
   "path": "png_anim/33_trafficlight__red.png",
   "name": "33_trafficlight__red – Ampel rot",
   "group": "06 Animierte Teile",
   "z": 10333.333,
   "scale": 121.875,
   "enabled": true,
   "op": [
    [
     0,
     100
    ],
    [
     12,
     0
    ],
    [
     21,
     100
    ]
   ],
   "opHold": true
  },
  {
   "path": "png_anim/33_trafficlight__yellow.png",
   "name": "33_trafficlight__yellow – Ampel gelb",
   "group": "06 Animierte Teile",
   "z": 10333.333,
   "scale": 121.875,
   "enabled": true,
   "op": [
    [
     0,
     0
    ],
    [
     19,
     100
    ],
    [
     21,
     0
    ]
   ],
   "opHold": true
  },
  {
   "path": "png_anim/33_trafficlight__green.png",
   "name": "33_trafficlight__green – Ampel grün",
   "group": "06 Animierte Teile",
   "z": 10333.333,
   "scale": 121.875,
   "enabled": true,
   "op": [
    [
     0,
     0
    ],
    [
     12,
     100
    ],
    [
     19,
     0
    ]
   ],
   "opHold": true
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
   "path": "png/40_verge3.png",
   "name": "40_verge3 – Grünstreifen & Büsche am Straßenrand 3/3",
   "group": "04 Stadt",
   "z": 7133.333,
   "scale": 183.75,
   "enabled": true
  },
  {
   "path": "png/39_logtruck.png",
   "name": "39_logtruck – Holztransporter",
   "group": "04 Stadt",
   "z": 7533.333,
   "scale": 7.2917,
   "enabled": true,
   "pos": [
    [
     0,
     [
      960.0,
      540.0,
      6333.333
     ]
    ],
    [
     51.0,
     [
      960.0,
      540.0,
      12453.333
     ]
    ]
   ],
   "posHold": false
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
   "enabled": true,
   "pos": [
    [
     0,
     [
      960,
      540.0,
      2833.333
     ]
    ],
    [
     51.0,
     [
      890,
      540.0,
      2833.333
     ]
    ]
   ],
   "posHold": false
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
   "enabled": true,
   "pos": [
    [
     0,
     [
      960,
      540.0,
      -866.667
     ]
    ],
    [
     51.0,
     [
      985,
      540.0,
      -866.667
     ]
    ]
   ],
   "posHold": false
  },
  {
   "path": "png_anim/50_foreground.png",
   "name": "50_foreground – Vordergrund: Äste & Farne",
   "group": "05 Wald",
   "z": -1466.667,
   "scale": 22.5,
   "enabled": true
  },
  {
   "path": "png_anim/50_foreground__owl_eyes.png",
   "name": "50_foreground__owl_eyes – Augen der Eule",
   "group": "06 Animierte Teile",
   "z": -1466.667,
   "scale": 22.5,
   "enabled": true,
   "op": [
    [
     0,
     100
    ],
    [
     1.1,
     0
    ],
    [
     1.25,
     100
    ],
    [
     2.7,
     0
    ],
    [
     2.85,
     100
    ]
   ],
   "opHold": true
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
 "save": "twin_peaks_parallax_animiert.aep"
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

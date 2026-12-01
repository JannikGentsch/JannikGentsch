"""Generates the After Effects script, the layer table (markdown) and the layer diagram from scene.py."""
import os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
import scene as S

OUT = "/home/user/JannikGentsch/2001-space-odyssey-zoom"


def ae_values():
    rows = []
    for name, fn, D, (cx, cy, sw) in S.LAYERS:
        fw, fh = Image.open(os.path.join(OUT, fn)).size
        if sw is None:
            sw = S.MONOLITH_SCREEN_H * fw / fh
        if D is None:
            rows.append(dict(name=name, fn=fn, D=None, x=960, y=540, z=0, s=100 * 1920 / fw, fw=fw, fh=fh))
            continue
        k = D / S.ZM
        rows.append(dict(name=name, fn=fn, D=D, x=960 + (cx - 960) * k, y=540 + (cy - 540) * k, z=D - S.ZM,
                         s=100 * sw * k / fw, fw=fw, fh=fh))
    return rows


def jsx(rows):
    arr = ',\n'.join(
        f'        ["{r["name"]}", "{r["fn"]}", {"true" if r["D"] is None else "false"}, {r["x"]:.1f}, {r["y"]:.1f}, {r["z"]:.1f}, {r["s"]:.3f}]'
        for r in rows)
    expr = (f'// Kamerafahrt in den Monolithen – er wird gleichmaessig (exponentiell) groesser\\n'
            f'var dauer = {S.T_MOVE:g};      // Sekunden Fahrt\\n'
            f'var D = {S.D_TARGET:g};     // Abstand Kamera -> Monolith\\n'
            f'var zoomEnde = {S.ZOOM_END:g};    // Endvergroesserung des Monolithen\\n'
            f'var t = clamp(time / dauer, 0, 1);\\n'
            f'var e = t * t * (3 - 2 * t);   // ease in / ease out\\n'
            f'var c = D * (1 - Math.pow(zoomEnde, -e));\\n'
            f'[960, 540, -{S.ZM} + c]')
    return f'''// 2001 – Depth Zoom: baut die komplette Szene in After Effects auf.
// Benutzung: Datei > Skripts > Skriptdatei ausfuehren... und diese Datei waehlen.
// Die PNGs muessen im selben Ordner liegen wie dieses Skript.
(function () {{
    app.beginUndoGroup("2001 Depth Zoom");
    var folder = File($.fileName).parent;
    var proj = app.project || app.newProject();
    var comp = proj.items.addComp("2001_Depth_Zoom", 1920, 1080, 1, {S.DUR:g}, 25);
    // Name, Datei, statisch (2D), Position X, Y, Z, Skalierung %  – von hinten nach vorne
    var L = [
{arr}
    ];
    for (var i = 0; i < L.length; i++) {{
        var f = new File(folder.fsName + "/" + L[i][1]);
        if (!f.exists) {{ alert("Datei nicht gefunden: " + L[i][1]); return; }}
        var item = proj.importFile(new ImportOptions(f));
        try {{ item.mainSource.alphaMode = AlphaMode.STRAIGHT; }} catch (e) {{}}
        var lay = comp.layers.add(item);
        lay.name = L[i][0];
        var tr = lay.property("ADBE Transform Group");
        if (L[i][2]) {{
            tr.property("ADBE Position").setValue([L[i][3], L[i][4]]);
            tr.property("ADBE Scale").setValue([L[i][6], L[i][6]]);
        }} else {{
            lay.threeDLayer = true;
            lay.motionBlur = true;
            tr.property("ADBE Position").setValue([L[i][3], L[i][4], L[i][5]]);
            tr.property("ADBE Scale").setValue([L[i][6], L[i][6], L[i][6]]);
        }}
    }}
    var cam = comp.layers.addCamera("Kamera 50mm", [960, 540]);
    cam.autoOrient = AutoOrientType.NO_AUTO_ORIENT;
    cam.property("ADBE Camera Options Group").property("ADBE Camera Zoom").setValue({S.ZM});
    var pos = cam.property("ADBE Transform Group").property("ADBE Position");
    pos.setValue([960, 540, -{S.ZM}]);
    pos.expression = "{expr}";
'''+_ovs_block()+'''
    app.endUndoGroup();
})();
'''


def _ovs_block():
    ovs = ',\n'.join('        ["%s", "%s", %s, [%s]]' % (n.replace('–', '-'), f, 'true' if bl == 'add' else 'false',
                       ', '.join('[%g, %g]' % kv for kv in keys)) for n, f, bl, keys, p in S.OVERLAYS)
    return OVS_TEMPLATE.format(ovs=ovs, sc=S.EYE_SCALE, ps=S.PULSE_START, pp=S.PULSE_PERIOD)


OVS_TEMPLATE = r'''    // HAL-Auge: 2D-Ebenen in der Bildmitte, sobald der Monolith das Bild fuellt
    var O = [
{ovs}
    ];
    for (var j = 0; j < O.length; j++) {{
        var fo = new File(folder.fsName + "/" + O[j][1]);
        if (!fo.exists) {{ alert("Datei nicht gefunden: " + O[j][1]); return; }}
        var it = proj.importFile(new ImportOptions(fo));
        try {{ it.mainSource.alphaMode = AlphaMode.STRAIGHT; }} catch (e) {{}}
        var ol = comp.layers.add(it);
        ol.name = O[j][0];
        var otr = ol.property("ADBE Transform Group");
        otr.property("ADBE Position").setValue([960, 540]);
        otr.property("ADBE Scale").setValue([{sc:.1f}, {sc:.1f}]);
        var op = otr.property("ADBE Opacity");
        var ks = O[j][3];
        for (var k = 0; k < ks.length; k++) op.setValueAtTime(ks[k][0], ks[k][1]);
        if (O[j][2]) {{
            ol.blendingMode = BlendingMode.ADD;
            op.expression = "// ruhiges Pulsieren nach dem Einschalten\nvar start = {ps:g}; var periode = {pp:g};\ntime > start ? 88 + 12 * Math.cos(2 * Math.PI * (time - start) / periode) : value";
        }}
    }}
    comp.motionBlur = true;
    comp.openInViewer();'''


def table(rows):
    lines = ['| Ebene | Datei | Pixel | Position X | Position Y | Position Z | Skalierung |',
             '|---|---|---|---:|---:|---:|---:|']
    for r in rows:
        z = '2D, statisch' if r['D'] is None else f"{r['z']:.0f}"
        x = '960' if r['D'] is None else f"{r['x']:.0f}"
        y = '540' if r['D'] is None else f"{r['y']:.0f}"
        lines.append(f"| {r['name']} | `{r['fn']}` | {r['fw']}×{r['fh']} | {x} | {y} | {z} | {r['s']:.1f} % |")
    return '\n'.join(lines)


def diagram(rows):
    import render as R
    layers = R.load()
    CW, CH = 1920, 1080
    canvas = np.zeros((CH, CW, 3), np.float32) + np.array([0.93, 0.92, 0.90])
    tw, th = 640, 360
    quad = np.float32([[0, 0], [430, 60], [430, 60 + 250], [0, th]])
    n = len(layers)
    x0, y0, dx, dy = 30, 40, 92, 56
    pos = []
    for i, L in enumerate(layers):
        img = R.frame([L], 0.0, scale=1 / 3)
        a = np.clip(img.max(-1, keepdims=True) * 4, 0, 1) if i else np.ones_like(img[..., :1])
        # render alpha separately
        al = np.zeros(img.shape[:2], np.float32)
        tmp = dict(L)
        tmp['pyr'] = [np.dstack([np.ones_like(p[..., :3]) * p[..., 3:4], p[..., 3:4]]) for p in L['pyr']]
        al = R.frame([tmp], 0.0, scale=1 / 3)[..., 0]
        plane = img + np.array([0.18, 0.18, 0.22]) * (1 - al[..., None]) if i else img
        pa = np.clip(al + 0.5, 0, 1) if i else np.ones_like(al)
        src = np.float32([[0, 0], [tw, 0], [tw, th], [0, th]])
        dst = quad + np.float32([x0 + i * dx, y0 + i * dy])
        M = cv2.getPerspectiveTransform(src, dst)
        wp = cv2.warpPerspective(plane.astype(np.float32), M, (CW, CH), flags=cv2.INTER_AREA)
        wa = cv2.warpPerspective(pa.astype(np.float32), M, (CW, CH))[..., None]
        canvas = wp * wa + canvas * (1 - wa)
        pos.append(dst)
    im = Image.fromarray((np.clip(canvas, 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    font = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-SemiBold.otf', 19)
    fs = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Regular.otf', 16)
    fb = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Bold.otf', 30)
    for dst in pos:
        d.line([tuple(p) for p in dst] + [tuple(dst[0])], fill=(25, 25, 25), width=2)
    for i, (dst, r) in enumerate(zip(pos, rows)):
        tx, ty = dst[1]
        lx, ly = 1510, 110 + i * 78
        d.line([(tx, ty), (lx - 10, ly + 10)], fill=(200, 30, 30), width=2)
        d.ellipse([tx - 4, ty - 4, tx + 4, ty + 4], fill=(200, 30, 30))
        d.text((lx, ly), f"{i + 1:02d} {r['name']}", font=font, fill=(20, 20, 20))
        sub = '2D, statisch' if r['D'] is None else f"Z {r['z']:.0f} · {r['fw']}×{r['fh']} px"
        d.text((lx, ly + 24), sub, font=fs, fill=(110, 110, 110))
    d.text((1510, 40), '2001 – Ebenenaufbau', font=fb, fill=(200, 30, 30))
    cx, cy = x0 + (n - 1) * dx + 470, y0 + (n - 1) * dy + 200
    d.line([(x0 + 215, y0 + 180), (cx, cy)], fill=(200, 30, 30), width=3)
    d.polygon([(cx, cy), (cx + 60, cy - 22), (cx + 60, cy + 34)], outline=(20, 20, 20), width=3)
    d.text((cx - 10, cy + 42), 'Kamera', font=fs, fill=(20, 20, 20))
    im.save(os.path.join(OUT, 'aufbau_ebenen.png'))


if __name__ == '__main__':
    rows = ae_values()
    open(os.path.join(OUT, '2001_zoom_aufbau.jsx'), 'w').write(jsx(rows).replace('–', '-'))
    open('table.md', 'w').write(table(rows))
    print(table(rows))
    diagram(rows)
    print('ok')

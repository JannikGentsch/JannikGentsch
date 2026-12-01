// Rendert svg/*.svg -> png/*.png (transparent) mit Chromium.
// Aufruf: node tools/render_png.js [filter]
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const root = path.dirname(__dirname);
const manifest = JSON.parse(fs.readFileSync(path.join(root, 'manifest.json'), 'utf8'));
const filter = process.argv[2] || '';

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  for (const L of manifest.layers) {
    if (filter && !L.file.includes(filter)) continue;
    const svg = fs.readFileSync(path.join(root, 'svg', L.file + '.svg'), 'utf8');
    await page.setViewportSize({ width: L.px_w, height: L.px_h });
    await page.setContent(
      `<html><body style="margin:0;background:transparent;overflow:hidden">${svg}</body></html>`);
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: path.join(root, 'png', L.file + '.png'), omitBackground: true });
    console.log('ok', L.file, L.px_w + 'x' + L.px_h);
  }
  await browser.close();
})();

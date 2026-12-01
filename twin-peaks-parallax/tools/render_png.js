// Rendert alle SVGs aus manifest.json ("render"-Liste) als transparente PNGs mit Chromium.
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
  for (const R of manifest.render) {
    if (filter && !R.png.includes(filter)) continue;
    const svg = fs.readFileSync(path.join(root, R.svg), 'utf8');
    await page.setViewportSize({ width: R.px_w, height: R.px_h });
    await page.setContent(
      `<html><body style="margin:0;background:transparent;overflow:hidden">${svg}</body></html>`);
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: path.join(root, R.png), omitBackground: true });
    console.log('ok', R.png);
  }
  await browser.close();
})();

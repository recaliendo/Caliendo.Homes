const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const dir = path.resolve(__dirname, '..');
  const b = await chromium.launch();
  const p = await b.newPage();
  await p.goto('file://' + dir + '/St_Joseph_LLJ_OnePager_for_Tina_2026-12-05.html', { waitUntil: 'networkidle' });
  await p.pdf({ path: dir + '/St_Joseph_LLJ_OnePager_for_Tina_2026-12-05.pdf', format: 'Letter', printBackground: true, preferCSSPageSize: true });
  await b.close();
})();

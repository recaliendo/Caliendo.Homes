const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const dir = path.resolve(__dirname, '..');
  const b = await chromium.launch();
  const p = await b.newPage();
  await p.goto('file://' + dir + '/St_Joseph_LLJ_Closeout_Report_2026-12-05.html', { waitUntil: 'networkidle' });
  await p.pdf({ path: dir + '/St_Joseph_LLJ_Closeout_Report_2026-12-05.pdf', format: 'Letter', printBackground: true,
    displayHeaderFooter: true, headerTemplate: '<div></div>',
    footerTemplate: '<div style="font-family:Inter,Arial;font-size:7px;color:#5a6574;width:100%;padding:0 0.55in;display:flex;justify-content:space-between"><span>PRIVATE · St. Joseph / LLJ Home Services · Closeout & reconciliation · Snapshot Dec 5, 2026 (ET)</span><span>Page <span class="pageNumber"></span> of <span class="totalPages"></span></span></div>',
    margin: { top: '0.5in', bottom: '0.6in', left: '0.55in', right: '0.55in' }, preferCSSPageSize: false });
  await b.close();
})();

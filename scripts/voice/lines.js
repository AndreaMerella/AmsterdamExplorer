// Prints every line the app reads aloud, exactly as the page shows it: {en: {id: [line, ...]}, nl: ...}
// Used by make.py. Needs playwright.
const path = require('path');
const { chromium } = require('playwright');
(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.goto('file://' + path.join(__dirname, '../../index.html'));
  const lines = await page.evaluate(() => {
    const out = { en: {}, nl: {} };
    for (const lang of ['en', 'nl']) {
      if (LANG !== lang) toggleLang();
      for (const mode of ['young', 'teen']) {
        S.mode = mode;
        for (const m of modeMissions()) {
          openMission(m.id);
          out[lang][voiceKey(m.id)] = [...document.querySelectorAll('#mBody [data-say]')].map((e) => e.textContent);
        }
      }
    }
    return out;
  });
  await browser.close();
  console.log(JSON.stringify(lines));
})();

// Misst die Kopfhöhen in den Kästen von index.html und schreibt masse.json; macht dabei Aufnahmen je Kasten.
//   node messen.cjs [<ordner für Aufnahmen>]
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
(async () => {
  const aus = process.argv[2];
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: aus ? 2 : 1 });
  await p.goto('file://' + path.join(__dirname, process.argv[3] || 'index.html'));
  await p.evaluate(() => document.fonts.ready);
  await p.waitForTimeout(300);
  const m = await p.evaluate(() => {
    const m = {};
    for (const k of document.querySelectorAll('[data-kopf]')) {
      const d = k.closest('.geraet').classList.contains('geraet--desktop');
      m[k.dataset.kopf + (d ? '_d' : '_h')] = Math.round(k.getBoundingClientRect().height);
    }
    return m;
  });
  fs.writeFileSync(path.join(__dirname, 'masse.json'), JSON.stringify(m, null, 1) + '\n');
  console.log(m);
  if (aus) {
    fs.mkdirSync(aus, { recursive: true });
    const g = p.locator('.geraet');
    const anzahl = await g.count();
    for (let i = 0; i < anzahl; i++) {
      const e = g.nth(i);
      const n = await e.evaluate(x => x.querySelector('[data-kopf]').dataset.kopf + (x.classList.contains('geraet--desktop') ? '-desktop' : '-handy'));
      await e.screenshot({ path: path.join(aus, n + '.png') });
      if (n === 'a-desktop' || n === 'a-steht-desktop') {
        await e.locator('.rub a', { hasText: 'Community' }).hover(); await p.waitForTimeout(250);
        await e.screenshot({ path: path.join(aus, n + '-hover-mitte.png') });
        await p.waitForTimeout(700);
        await e.screenshot({ path: path.join(aus, n + '-hover.png') });
        await p.mouse.move(0, 0);
      }
      if (n === 'a-handy' || n === 'a-desktop') {
        await e.locator('.mehr summary').click(); await p.waitForTimeout(700);
        await e.screenshot({ path: path.join(aus, n + '-mehr.png') });
        await e.locator('.mehr summary').click(); await p.mouse.move(0, 0);
      }
    }
  }
  await b.close();
})();

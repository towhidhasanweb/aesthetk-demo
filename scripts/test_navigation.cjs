/* Serve on 127.0.0.1:8765; external requests are blocked during this test. */
const assert = require('node:assert/strict');
const {chromium} = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const fs = require('node:fs');

(async () => {
  const browser = await chromium.launch({headless: true, ...(process.env.CHROME_PATH ? {executablePath: process.env.CHROME_PATH} : {})});
  try {
    const context = await browser.newContext({viewport: {width: 1920, height: 1080}});
    await context.route('**/*', r => r.request().url().startsWith('http://127.0.0.1:8765') ? r.continue() : r.abort());
    await context.addInitScript(() => localStorage.setItem('spgp-cookie-choice-v1', JSON.stringify({analytics: false, at: Date.now()})));
    const page = await context.newPage(), errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.goto('http://127.0.0.1:8765/');
    assert.equal(await page.locator('#menu [data-service-group]').count(), 4);
    for (const key of ['gp', 'womens', 'mental', 'skin']) {
      const group = page.locator('[data-service-group="' + key + '"]');
      await group.locator('.nav-service-row>a').hover();
      assert(await group.locator('.service-submenu').isVisible());
      assert.equal(await group.locator('button').getAttribute('aria-expanded'), 'true');
      await page.mouse.move(10, 600);
      assert(await group.locator('.service-submenu').isHidden());
    }
    const womens = page.locator('[data-service-group="womens"]');
    await womens.locator('.nav-service-row>a').focus();
    await page.keyboard.press('ArrowDown');
    assert.equal(await page.evaluate(() => document.activeElement.textContent), 'Menopause');
    await page.keyboard.press('Escape'); assert(await womens.locator('.service-submenu').isHidden());
    await womens.locator('.nav-service-row>a').click();
    await page.waitForURL('**/womens-health-essex/');
    await womens.locator('.nav-service-row>a').hover();
    if (process.env.NAV_SCREENSHOT_DIR) await page.screenshot({path: process.env.NAV_SCREENSHOT_DIR + '/service-dropdown-desktop.png'});
    await womens.locator('a[href="/menopause-clinic-brentwood/"]').click();
    await page.waitForURL('**/menopause-clinic-brentwood/');
    assert(await page.locator('[data-service-group="womens"] .nav-service-row>a').evaluate(n => n.classList.contains('active')));
    await page.setViewportSize({width: 390, height: 844});
    await page.locator('#hamburger').click();
    await womens.locator('button').click(); assert(await womens.locator('.service-submenu').isVisible());
    await womens.locator('button').click(); assert(await womens.locator('.service-submenu').isHidden());
    await womens.locator('button').click();
    if (process.env.NAV_SCREENSHOT_DIR) await page.screenshot({path: process.env.NAV_SCREENSHOT_DIR + '/service-dropdown-mobile.png'});
    await womens.locator('a[href="/recurrent-miscarriage-essex/"]').click();
    await page.waitForURL('**/recurrent-miscarriage-essex/');
    assert((await page.locator('main').innerText()).includes('Coming soon'));
    assert((await page.locator('main').innerText()).includes('£2,200'));
    await page.goto('http://127.0.0.1:8765/fertility-clinic-essex/'); await page.reload();
    assert((await page.locator('main').innerText()).includes('£300'));
    await page.goto('http://127.0.0.1:8765/privacy-policy.html');
    await page.locator('#hamburger').click();await womens.locator('button').click();
    assert(await womens.locator('.service-submenu').isVisible());
    await page.goto('http://127.0.0.1:8765/blog/welcome-to-our-clinic-blog/');
    const links = await page.locator('.blog-prose a').evaluateAll(nodes => nodes.map(n => new URL(n.href).pathname));
    const routes = JSON.parse(fs.readFileSync('service-pages/routes.json', 'utf8'));
    for (const [key, meta] of Object.entries(routes)) {
      if (['home', 'team', 'pricing', 'careers', 'contact'].includes(key) || meta.location_page) continue;
      assert(links.includes(meta.path), 'Missing blog service link: ' + meta.path);
    }
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth), false);
    assert.deepEqual(errors, []);
    console.log('PASS: desktop hover, keyboard/Escape, parent navigation, mobile tap, child pages/status/prices, legal menu, complete blog directory and mobile width.');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exit(1); });

/* Browser integration test. GitHub is fully mocked: no live repository writes. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const {chromium} = require(process.env.PLAYWRIGHT_MODULE || 'playwright');

(async () => {
  const browser = await chromium.launch({headless: true, ...(process.env.CHROME_PATH ? {executablePath: process.env.CHROME_PATH} : {})});
  try {
    const context = await browser.newContext({viewport: {width: 1440, height: 1000}});
    const initial = JSON.parse(fs.readFileSync('content/blog/posts.json', 'utf8'));
    const initialFiles = new Map([
      ['content/blog/posts.json', Buffer.from(JSON.stringify(initial))],
      ['content/blog/' + initial[0].slug + '.html', fs.readFileSync('content/blog/' + initial[0].slug + '.html')],
      [initial[0].image, fs.readFileSync(initial[0].image)]
    ]);
    for (const post of initial) {
      initialFiles.set('content/blog/' + post.slug + '.html', fs.readFileSync('content/blog/' + post.slug + '.html'));
      initialFiles.set(post.image, fs.readFileSync(post.image));
    }
    const versions = new Map([['head0', initialFiles]]), blobs = new Map(), trees = new Map(), commits = new Map();
    let head = 'head0', sequence = 0, writes = 0, rejectPatch = false;
    const hash = data => require('node:crypto').createHash('sha1').update(data).digest('hex');
    await context.route('https://api.github.com/**', async route => {
      const request = route.request();
      const url = new URL(request.url());
      const path = decodeURIComponent(url.pathname.replace('/repos/towhidhasanweb/aesthetk-demo', ''));
      const data = request.postDataJSON();
      const respond = (value, status = 200) => route.fulfill({status, contentType: 'application/json', headers: {'Access-Control-Allow-Origin': '*'}, body: JSON.stringify(value)});
      if (request.headers().authorization !== 'Bearer test-only-token') return respond({message: 'Bad credentials'}, 401);
      if (path === '/git/ref/heads/main') return respond({object: {sha: head}});
      if (path.startsWith('/git/commits/') && request.method() === 'GET') return respond({tree: {sha: path.split('/').pop()}});
      if (path.startsWith('/contents/')) {
        const files = versions.get(url.searchParams.get('ref'));
        const content = files?.get(path.slice('/contents/'.length));
        return content ? respond({sha: hash(content), encoding: 'base64', content: content.toString('base64')}) : respond({message: 'Not found'}, 404);
      }
      if (path === '/git/blobs') {
        const sha = 'blob' + (++sequence); blobs.set(sha, Buffer.from(data.content, data.encoding === 'base64' ? 'base64' : 'utf8')); return respond({sha}, 201);
      }
      if (path === '/git/trees') {
        const files = new Map(versions.get(data.base_tree));
        for (const item of data.tree) item.sha === null ? files.delete(item.path) : files.set(item.path, blobs.get(item.sha));
        const sha = 'tree' + (++sequence); trees.set(sha, files); return respond({sha}, 201);
      }
      if (path === '/git/commits' && request.method() === 'POST') {
        const sha = 'commit' + (++sequence); commits.set(sha, {parent: data.parents[0], files: trees.get(data.tree)}); return respond({sha}, 201);
      }
      if (path === '/git/refs/heads/main') {
        assert.equal(data.force, false);
        const commit = commits.get(data.sha);
        if (rejectPatch || commit.parent !== head) return respond({message: 'Not fast forward'}, 422);
        head = data.sha; versions.set(head, commit.files); writes++; return respond({object: {sha: head}});
      }
      throw Error('Unhandled mock request ' + request.method() + ' ' + path);
    });
    const page = await context.newPage(), errors = [];
    page.on('pageerror', error => errors.push(error.message));
    page.on('dialog', dialog => dialog.accept());
    await page.goto('http://127.0.0.1:8765/admin/');
    assert(await page.locator('#new-post').isDisabled());
    await page.locator('#github-token').fill('invalid'); await page.locator('#connect').click();
    await page.waitForFunction(() => document.querySelector('#notice').textContent.includes('could not authenticate'));
    await page.locator('#github-token').fill('test-only-token'); await page.locator('#connect').click();
    await page.waitForFunction(() => document.querySelector('#login-panel').hidden);
    assert.equal(await page.locator('#github-token').inputValue(), '');
    const holiday = initial.find(post => post.slug === 'christmas-new-year-opening-hours-2026-2027');
    if (holiday) {
      await page.locator('.post-item').filter({hasText: holiday.title}).click();
      await page.locator('#body .holiday-hours tbody tr').first().waitFor();
      assert.equal(await page.locator('#body .holiday-hours tbody tr').count(), 12);
      assert.equal(await page.locator('#body time').first().getAttribute('datetime'), '2026-12-24');
      assert.equal(await page.locator('#body thead th').first().getAttribute('scope'), 'col');
    }
    if (process.env.ADMIN_SCREENSHOT_DIR) {
      await page.locator('.post-item').first().click();
      await page.waitForFunction(() => !document.querySelector('#new-post').disabled);
      await page.screenshot({path: process.env.ADMIN_SCREENSHOT_DIR + '/blog-admin-desktop.png', fullPage: true});
      await page.setViewportSize({width: 390, height: 844});
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth), false);
      await page.screenshot({path: process.env.ADMIN_SCREENSHOT_DIR + '/blog-admin-mobile.png', fullPage: true});
      await page.setViewportSize({width: 1440, height: 1000});
    }
    await page.locator('#new-post').click();
    await page.locator('#title').fill('Test article');
    await page.locator('#description').fill('A test summary with Unicode: café.');
    await page.locator('#upload').setInputFiles({name: 'invalid.png', mimeType: 'image/png', buffer: Buffer.from('not an image')});
    await page.waitForFunction(() => document.querySelector('#notice').textContent.includes('valid JPG'));
    await page.locator('#upload').setInputFiles({name: 'cover.webp', mimeType: 'image/webp', buffer: fs.readFileSync(initial[0].image)});
    await page.waitForFunction(() => document.querySelector('#notice').textContent.includes('Cover image ready'));
    await page.locator('#toggle-source').click();
    await page.locator('#html-source').fill('<h1>Test article</h1><p onclick="alert(1)">Safe café text.<script>alert(2)</script><a href="javascript:alert(3)">link</a><img src=x onerror=alert(4)></p>');
    await page.locator('#publish').click();
    await page.waitForFunction(() => document.querySelector('#notice').textContent.includes('Saved to GitHub'));
    assert.equal(writes, 1);
    let files = versions.get(head), posts = JSON.parse(files.get('content/blog/posts.json'));
    let saved = posts.find(post => post.slug === 'test-article');
    assert.equal(saved.status, 'published'); assert.match(saved.image, /^assets\/img\/blog\/test-article-/);
    assert.deepEqual(files.get(saved.image), fs.readFileSync(initial[0].image));
    const article = files.get('content/blog/test-article.html').toString();
    assert(!/<(?:h1|script|img)\b|onclick|onerror|javascript:/i.test(article)); assert(article.includes('café'));
    await page.locator('#save-draft').click();
    await page.waitForFunction(() => document.querySelector('#notice').textContent.includes('Draft saved'));
    assert.equal(JSON.parse(versions.get(head).get('content/blog/posts.json')).find(p => p.slug === 'test-article').status, 'draft');
    // A rejected fast-forward must preserve editor text and existing branch state.
    const before = head; rejectPatch = true;
    await page.locator('#title').fill('Unsaved conflict text'); await page.locator('#publish').click();
    await page.waitForFunction(() => document.querySelector('#notice').textContent.includes('could not apply'));
    assert.equal(head, before); assert.equal(await page.locator('#title').inputValue(), 'Unsaved conflict text');
    rejectPatch = false;
    await page.locator('#delete-post').click();
    await page.waitForFunction(() => document.querySelector('#notice').textContent.includes('Article deleted'));
    assert(!versions.get(head).has('content/blog/test-article.html'));
    assert.equal(JSON.parse(versions.get(head).get('content/blog/posts.json')).length, initial.length);
    assert.deepEqual(await page.evaluate(() => [Object.keys(localStorage), Object.keys(sessionStorage)]), [[], []]);
    await page.setViewportSize({width: 390, height: 844});
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth), false);
    await page.locator('#sign-out').click(); assert(await page.locator('#new-post').isDisabled());
    assert(await page.locator('#login-panel').isVisible());
    await page.reload(); assert(await page.locator('#login-panel').isVisible());
    assert.deepEqual(errors, []);
    console.log('PASS: login failures, token clearing, create/upload/publish, sanitisation, draft/unpublish, atomic conflict, delete, disconnect, mobile layout; no real GitHub writes.');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exit(1); });

/* GitHub-backed editor: no server, third-party scripts or persisted credentials. */
(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const fields = ['title', 'slug', 'description', 'category', 'author', 'date', 'image', 'image_alt'];
  let token = '', repository = '', branch = '', snapshot = null, selected = null;
  let pendingImage = null, imageURL = null, dirty = false, sourceMode = false, busy = false;

  function message(text, error = false) {
    $('notice').textContent = text;
    $('notice').classList.toggle('error', error);
  }
  function setBusy(value) {
    busy = value;
    document.body.classList.toggle('busy', value);
    ['publish', 'save-draft', 'delete-post', 'new-post', 'sign-out', 'connect'].forEach(id => { $(id).disabled = value || (id === 'new-post' && !token); });
  }
  const decode = value => new TextDecoder().decode(Uint8Array.from(atob(value.replace(/\s/g, '')), c => c.charCodeAt(0)));
  function base64(bytes) {
    let text = '';
    for (let i = 0; i < bytes.length; i += 8192) text += String.fromCharCode(...bytes.subarray(i, i + 8192));
    return btoa(text);
  }
  const filePath = path => path.split('/').map(encodeURIComponent).join('/');
  const prefix = () => '/repos/' + repository.split('/').map(encodeURIComponent).join('/');

  async function api(path, method = 'GET', data, optional = false) {
    const response = await fetch('https://api.github.com' + prefix() + path, {
      method, credentials: 'omit', cache: 'no-store',
      headers: {Accept: 'application/vnd.github+json', Authorization: 'Bearer ' + token, 'X-GitHub-Api-Version': '2022-11-28', ...(data ? {'Content-Type': 'application/json'} : {})},
      body: data ? JSON.stringify(data) : undefined
    });
    if (optional && response.status === 404) return null;
    if (!response.ok) {
      if (response.status === 401) throw Error('GitHub could not authenticate this token. Disconnect and try a valid token.');
      if (response.status === 403) throw Error('GitHub denied access. Check the token has Contents: Read and write for this repository, or try again after the rate limit resets.');
      if (response.status === 404) throw Error('The repository, branch or blog files could not be found. Check the connection details and upload the blog code first.');
      if (response.status === 409 || response.status === 422) throw Error('GitHub could not apply this change. The branch may have changed or may require a pull request. Reconnect and reload the article before saving again.');
      throw Error('GitHub request failed (' + response.status + '). Your changes have not been confirmed as saved.');
    }
    return response.status === 204 ? null : response.json();
  }
  async function readFile(path, ref, optional = false) {
    const result = await api('/contents/' + filePath(path) + '?ref=' + encodeURIComponent(ref), 'GET', undefined, optional);
    if (!result) return null;
    const blob = result.encoding === 'base64' ? result : await api('/git/blobs/' + result.sha);
    if (blob.encoding !== 'base64' || typeof blob.content !== 'string') throw Error('This file is too large for the editor.');
    return {sha: result.sha, content: blob.content, text: () => decode(blob.content)};
  }
  async function state() {
    const ref = await api('/git/ref/heads/' + filePath(branch));
    const commit = await api('/git/commits/' + ref.object.sha);
    const index = await readFile('content/blog/posts.json', ref.object.sha);
    const posts = JSON.parse(index.text());
    if (!Array.isArray(posts)) throw Error('The blog index is not a list of articles.');
    return {head: ref.object.sha, tree: commit.tree.sha, posts};
  }
  async function commitFiles(parent, changes, description) {
    const tree = [];
    for (const change of changes) {
      if (change.remove) { tree.push({path: change.path, mode: '100644', type: 'blob', sha: null}); continue; }
      const blob = await api('/git/blobs', 'POST', {content: change.content, encoding: change.encoding || 'utf-8'});
      tree.push({path: change.path, mode: '100644', type: 'blob', sha: blob.sha});
    }
    const createdTree = await api('/git/trees', 'POST', {base_tree: parent.tree, tree});
    const commit = await api('/git/commits', 'POST', {message: description, tree: createdTree.sha, parents: [parent.head]});
    await api('/git/refs/heads/' + filePath(branch), 'PATCH', {sha: commit.sha, force: false});
    return commit.sha;
  }
  const same = (a, b) => JSON.stringify(a, Object.keys(a || {}).sort()) === JSON.stringify(b, Object.keys(b || {}).sort());

  // Pasted or repository HTML is treated as content, never as executable markup.
  function cleanHTML(input) {
    const parsed = new DOMParser().parseFromString(input, 'text/html');
    const allowed = new Set(['P', 'DIV', 'SPAN', 'H2', 'H3', 'H4', 'STRONG', 'B', 'EM', 'I', 'U', 'S', 'A', 'UL', 'OL', 'LI', 'BLOCKQUOTE', 'BR', 'HR', 'PRE', 'CODE', 'TABLE', 'CAPTION', 'THEAD', 'TBODY', 'TFOOT', 'TR', 'TH', 'TD', 'TIME']);
    parsed.querySelectorAll('script,style,iframe,object,embed,svg,math,form,input,button,textarea,select,link,meta,base').forEach(node => node.remove());
    function visit(parent) {
      for (const node of [...parent.children]) {
        visit(node);
        if (!allowed.has(node.tagName)) { node.replaceWith(...node.childNodes); continue; }
        const href = node.getAttribute('href');
        const scope = node.getAttribute('scope');
        const datetime = node.getAttribute('datetime');
        const layout = (node.getAttribute('class') || '').split(/\s+/).filter(name => ['holiday-hours', 'holiday-notice'].includes(name));
        [...node.attributes].forEach(attr => node.removeAttribute(attr.name));
        if (layout.length && node.tagName === 'DIV') node.setAttribute('class', layout.join(' '));
        if (node.tagName === 'TH' && ['row', 'col', 'rowgroup', 'colgroup'].includes(scope)) node.setAttribute('scope', scope);
        if (node.tagName === 'TIME' && /^\d{4}-\d{2}-\d{2}$/.test(datetime || '')) node.setAttribute('datetime', datetime);
        if (node.tagName === 'A' && href && /^(https?:\/\/|mailto:|tel:|\/(?!\/)|#)/i.test(href.trim())) {
          node.setAttribute('href', href.trim()); node.setAttribute('rel', 'noopener noreferrer');
        }
      }
    }
    visit(parsed.body);
    return parsed.body.innerHTML.trim();
  }
  function discardOK() { return !dirty || confirm('Discard your unsaved changes?'); }
  function editorContent() { return cleanHTML(sourceMode ? $('html-source').value : $('body').innerHTML); }
  function showCover(url) {
    if (imageURL) { URL.revokeObjectURL(imageURL); imageURL = null; }
    $('cover-preview').hidden = !url;
    if (url) $('cover-preview').src = url; else $('cover-preview').removeAttribute('src');
  }
  function list() {
    const posts = snapshot ? snapshot.posts : [];
    $('summary').textContent = posts.filter(p => p.status === 'published').length + ' published · ' + posts.filter(p => p.status === 'draft').length + ' drafts';
    const query = $('post-search').value.toLowerCase().trim();
    $('post-list').replaceChildren();
    for (const post of posts.filter(p => p.title.toLowerCase().includes(query)).sort((a, b) => b.date.localeCompare(a.date))) {
      const button = document.createElement('button'); button.type = 'button'; button.className = 'post-item';
      button.classList.toggle('selected', selected?.meta.slug === post.slug);
      const title = document.createElement('strong'); title.textContent = post.title;
      const detail = document.createElement('small'); detail.textContent = (post.status === 'published' ? 'Published' : 'Draft') + ' · ' + post.date;
      button.append(title, detail); button.addEventListener('click', () => { if (!busy && discardOK()) open(post).catch(e => message(e.message, true)); });
      $('post-list').append(button);
    }
    if (!$('post-list').children.length) { const empty = document.createElement('p'); empty.className = 'library-empty'; empty.textContent = token ? 'No matching articles.' : 'Connect to load your articles.'; $('post-list').append(empty); }
    $('categories').replaceChildren();
    [...new Set(posts.map(p => p.category))].forEach(category => { const option = document.createElement('option'); option.value = category; $('categories').append(option); });
  }
  async function open(meta) {
    setBusy(true);
    try {
      const file = meta ? await readFile('content/blog/' + meta.slug + '.html', snapshot.head) : null;
      selected = {meta: meta ? {...meta} : {}, bodySha: file?.sha || null, existing: !!meta};
      const defaults = meta || {title: '', slug: '', description: '', category: 'Clinic news', author: 'Shenfield Private GP', date: new Date().toLocaleDateString('en-CA'), image: 'assets/img/choose-care.webp', image_alt: ''};
      for (const name of fields) document.querySelector('[name="' + name + '"]').value = defaults[name] || '';
      // en-CA is not guaranteed to be ISO on every browser.
      if (!meta) { const d = new Date(); $('date').value = [d.getFullYear(), String(d.getMonth() + 1).padStart(2, '0'), String(d.getDate()).padStart(2, '0')].join('-'); }
      $('slug').disabled = !!meta;
      $('body').innerHTML = file ? cleanHTML(file.text()) : '<p><br></p>';
      $('html-source').value = $('body').innerHTML; sourceMode = false;
      $('html-source').hidden = true; $('body').hidden = false; $('toolbar').hidden = false; $('toggle-source').textContent = 'Edit HTML';
      $('welcome').hidden = true; $('editor').hidden = false; $('delete-post').hidden = !meta;
      $('editor-state').textContent = meta ? (meta.status === 'published' ? 'Published article' : 'Draft') : 'New draft';
      $('editor-state').classList.toggle('draft', !meta || meta.status === 'draft');
      $('publish').textContent = meta?.status === 'published' ? 'Update article' : 'Publish article';
      $('view-post').hidden = !meta || meta.status !== 'published';
      if (meta) $('view-post').href = '/blog/' + meta.slug + '/';
      $('upload').value = ''; pendingImage = null; dirty = false; showCover(null); list();
      if (defaults.image) {
        const image = await readFile(defaults.image, snapshot.head, true);
        if (image && /\.(jpe?g|png|webp)$/i.test(defaults.image)) {
          const type = /\.png$/i.test(defaults.image) ? 'image/png' : /\.webp$/i.test(defaults.image) ? 'image/webp' : 'image/jpeg';
          showCover('data:' + type + ';base64,' + image.content.replace(/\s/g, ''));
        }
      }
      $('title').focus();
    } finally { setBusy(false); }
  }
  async function save(status) {
    if (!selected || !$('editor').reportValidity()) return;
    const slug = $('slug').value.trim();
    if (!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(slug)) return message('Use lowercase letters, numbers and hyphens in the web address.', true);
    const content = editorContent();
    if (!new DOMParser().parseFromString(content, 'text/html').body.textContent.trim()) return message('Write some article content before saving.', true);
    if (status === 'draft' && selected.meta.status === 'published' && !confirm('Unpublish this article and keep it as a draft?')) return;
    setBusy(true); message('Saving your article to GitHub…');
    try {
      const latest = await state();
      const current = latest.posts.find(p => p.slug === slug);
      if (selected.existing && (!current || !same(current, selected.meta))) throw Error('This article was changed elsewhere. Reconnect and open the latest version before saving.');
      if (!selected.existing && current) throw Error('This web address is already used. Choose another one.');
      const body = await readFile('content/blog/' + slug + '.html', latest.head, true);
      if ((selected.existing && body?.sha !== selected.bodySha) || (!selected.existing && body)) throw Error('The article file changed elsewhere or already exists. Reload before saving.');
      const post = {...(current || {}), slug, status};
      for (const name of fields) post[name] = document.querySelector('[name="' + name + '"]').value.trim();
      if (selected.existing) post.updated = new Date().toISOString().slice(0, 10);
      const changes = [{path: 'content/blog/' + slug + '.html', content: content + '\n'}];
      if (pendingImage) {
        post.image = 'assets/img/blog/' + slug + '-' + crypto.randomUUID() + '.' + pendingImage.extension;
        changes.push({path: post.image, content: base64(pendingImage.bytes), encoding: 'base64'});
      }
      if (!/^assets\/[a-zA-Z0-9/_ .-]+\.(jpe?g|png|webp)$/i.test(post.image) || post.image.includes('..')) throw Error('Choose a cover image before saving.');
      if (!pendingImage && !(await readFile(post.image, latest.head, true))) throw Error('The cover image is missing. Please upload it again.');
      const posts = current ? latest.posts.map(p => p.slug === slug ? post : p) : [...latest.posts, post];
      changes.push({path: 'content/blog/posts.json', content: JSON.stringify(posts, null, 2) + '\n'});
      await commitFiles(latest, changes, (status === 'published' ? 'Publish' : 'Save draft:') + ' blog article: ' + post.title);
      dirty = false; snapshot = await state(); await open(snapshot.posts.find(p => p.slug === slug));
      message(status === 'published' ? 'Saved to GitHub. Deployment will update your live blog shortly. Use Deployment status to follow progress.' : 'Draft saved to GitHub. It will not appear on the public blog. Repository collaborators can still access its source.');
    } catch (error) { message(error.message, true); }
    finally { setBusy(false); }
  }

  $('login-form').addEventListener('submit', async event => {
    event.preventDefault(); if (busy) return;
    repository = $('repository').value.trim(); branch = $('branch').value.trim();
    if (!/^[\w.-]+\/[\w.-]+$/.test(repository) || !branch || /[\s~^:?*\[\\]/.test(branch) || branch.includes('..')) return message('Enter a valid repository and branch.', true);
    token = $('github-token').value.trim(); $('github-token').value = ''; setBusy(true); message('Connecting to GitHub…');
    try {
      snapshot = await state();
      $('login-panel').hidden = true; $('workspace').hidden = false; $('sign-out').hidden = false; $('deployment').hidden = false;
      $('deployment').href = 'https://github.com/' + repository + '/actions';
      $('connection').textContent = repository + ' · ' + branch; list(); message('Connected. Choose an article or create a new one.');
    } catch (error) { token = ''; snapshot = null; message(error.message, true); }
    finally { setBusy(false); }
  });
  $('sign-out').addEventListener('click', () => {
    if (!discardOK()) return;
    token = ''; snapshot = selected = pendingImage = null; dirty = false;
    $('editor').hidden = true; $('welcome').hidden = false; $('login-panel').hidden = false; $('workspace').hidden = true; $('sign-out').hidden = true; $('deployment').hidden = true;
    $('connection').textContent = 'Not connected'; $('editor').reset(); $('body').replaceChildren(); $('html-source').value = ''; showCover(null); setBusy(false); list(); message('Disconnected.');
  });
  $('new-post').addEventListener('click', () => { if (discardOK()) open(null).catch(e => message(e.message, true)); });
  $('post-search').addEventListener('input', list);
  $('editor').addEventListener('input', () => { dirty = true; });
  $('title').addEventListener('input', () => { if (!selected?.existing && !$('slug').dataset.manual) $('slug').value = $('title').value.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, ''); });
  $('slug').addEventListener('input', () => { $('slug').dataset.manual = 'true'; });
  $('new-post').addEventListener('click', () => { delete $('slug').dataset.manual; });
  $('editor').addEventListener('submit', event => { event.preventDefault(); if (!busy) save('published'); });
  $('save-draft').addEventListener('click', () => { if (!busy) save('draft'); });
  $('toggle-source').addEventListener('click', () => {
    if (sourceMode) $('body').innerHTML = cleanHTML($('html-source').value); else $('html-source').value = cleanHTML($('body').innerHTML);
    sourceMode = !sourceMode; $('body').hidden = sourceMode; $('toolbar').hidden = sourceMode; $('html-source').hidden = !sourceMode;
    $('toggle-source').textContent = sourceMode ? 'Visual editor' : 'Edit HTML';
  });
  $('toolbar').addEventListener('mousedown', event => { if (event.target.closest('button')) event.preventDefault(); });
  $('toolbar').addEventListener('click', event => {
    const button = event.target.closest('button'); if (!button) return;
    if (button.dataset.format) document.execCommand(button.dataset.format, false);
    if (button.dataset.block) document.execCommand('formatBlock', false, button.dataset.block);
    dirty = true;
  });
  let savedRange = null;
  $('insert-link').addEventListener('click', () => {
    const selection = getSelection(); savedRange = selection.rangeCount ? selection.getRangeAt(0).cloneRange() : null;
    $('link-url').value = ''; $('link-dialog').showModal();
  });
  $('link-dialog').addEventListener('close', () => {
    if ($('link-dialog').returnValue !== 'add' || !savedRange) return;
    const url = $('link-url').value.trim(); if (!/^https?:\/\//i.test(url)) return message('Use a complete https:// or http:// link.', true);
    const selection = getSelection(); selection.removeAllRanges(); selection.addRange(savedRange); document.execCommand('createLink', false, url); dirty = true;
  });
  $('body').addEventListener('paste', event => {
    event.preventDefault(); const clipboard = event.clipboardData;
    const html = clipboard.getData('text/html');
    if (html) document.execCommand('insertHTML', false, cleanHTML(html)); else document.execCommand('insertText', false, clipboard.getData('text/plain'));
    dirty = true;
  });
  $('body').addEventListener('drop', event => {
    event.preventDefault();
    const text = event.dataTransfer?.getData('text/plain');
    if (text) { $('body').focus(); document.execCommand('insertText', false, text); dirty = true; }
  });
  $('upload').addEventListener('change', async () => {
    const file = $('upload').files[0]; if (!file) return;
    try {
      if (file.size > 5 * 1024 * 1024) throw Error('Choose an image smaller than 5 MB.');
      const bytes = new Uint8Array(await file.arrayBuffer()); let extension;
      if (bytes[0] === 255 && bytes[1] === 216 && bytes[2] === 255) extension = 'jpg';
      else if ([137,80,78,71,13,10,26,10].every((v, i) => bytes[i] === v)) extension = 'png';
      else if (String.fromCharCode(...bytes.slice(0,4)) === 'RIFF' && String.fromCharCode(...bytes.slice(8,12)) === 'WEBP') extension = 'webp';
      else throw Error('Choose a valid JPG, PNG or WebP image.');
      const bitmap = await createImageBitmap(file); bitmap.close(); pendingImage = {bytes, extension};
      showCover(null); imageURL = URL.createObjectURL(file); $('cover-preview').src = imageURL; $('cover-preview').hidden = false; dirty = true;
      message('Cover image ready. Save the article to upload it to GitHub.');
    } catch (error) { $('upload').value = ''; message(error.message, true); }
  });
  $('delete-post').addEventListener('click', async () => {
    if (!selected?.existing || busy || !confirm('Delete this article from the blog? Its history will remain in GitHub.')) return;
    setBusy(true);
    try {
      const latest = await state(); const slug = selected.meta.slug; const current = latest.posts.find(p => p.slug === slug);
      const file = await readFile('content/blog/' + slug + '.html', latest.head, true);
      if (!current || !same(current, selected.meta) || file?.sha !== selected.bodySha) throw Error('This article changed elsewhere. Reload it before deleting.');
      await commitFiles(latest, [{path: 'content/blog/posts.json', content: JSON.stringify(latest.posts.filter(p => p.slug !== slug), null, 2) + '\n'}, {path: 'content/blog/' + slug + '.html', remove: true}], 'Delete blog article: ' + current.title);
      dirty = false; selected = null; snapshot = await state(); $('editor').hidden = true; $('welcome').hidden = false; showCover(null); list(); message('Article deleted in GitHub. Deployment will update the blog shortly.');
    } catch (error) { message(error.message, true); } finally { setBusy(false); }
  });
  addEventListener('beforeunload', event => { if (dirty) { event.preventDefault(); event.returnValue = ''; } });
  list();
})();

/* Basic consent mode: Google Analytics is not requested until accepted. */
(() => {
  const ID = 'G-ZNKS1Z9ME4', KEY = 'spgp-cookie-choice-v1', MAX_AGE = 180 * 86400000;
  let accepted = false, loaded = false, pageSent = false, choice = null;
  const safeURL = value => { try { const u = new URL(value); return /^https?:$/.test(u.protocol) ? u.origin + u.pathname : ''; } catch { return ''; } };
  const pageContext = () => ({page_location: safeURL(location.href), page_referrer: safeURL(document.referrer)});
  try { choice = JSON.parse(localStorage.getItem(KEY)); if (!choice || !Number.isFinite(choice.at) || Date.now() - choice.at > MAX_AGE || typeof choice.analytics !== 'boolean') choice = null; } catch {}
  const banner = document.createElement('section');
  banner.className = 'cookie-consent'; banner.setAttribute('role', 'dialog'); banner.setAttribute('aria-labelledby', 'cookie-heading');
  banner.innerHTML = '<div><h2 id="cookie-heading">Your cookie choices</h2><p>We use essential storage for site preferences. With your permission, Google Analytics helps us understand visits and booking clicks. <a href="cookie-policy.html">Cookie policy</a></p></div><div class="cookie-actions"><button type="button" data-reject>Reject analytics</button><button type="button" data-accept>Accept analytics</button></div>';
  banner.hidden = true; document.body.append(banner);
  function clearAnalyticsCookies() {
    const domains = ['', location.hostname, '.' + location.hostname, '.' + location.hostname.replace(/^www\./, '')];
    for (const entry of document.cookie.split(';')) {
      const name = entry.split('=')[0].trim();
      if (!/^(_ga($|_)|_gid$|_gat)/.test(name)) continue;
      for (const domain of domains) document.cookie = name + '=; Max-Age=0; path=/' + (domain ? '; domain=' + domain : '') + '; SameSite=Lax';
    }
  }
  function apply(allow) {
    accepted = allow; window['ga-disable-' + ID] = !allow;
    window.gtag('consent', 'update', {analytics_storage: allow ? 'granted' : 'denied', ad_storage: 'denied', ad_user_data: 'denied', ad_personalization: 'denied'});
    if (!allow) { clearAnalyticsCookies(); return; }
    if (!/^https?:$/.test(location.protocol)) return;
    if (!loaded) {
      loaded = true;
      window.gtag('js', new Date());
      window.gtag('config', ID, {send_page_view: false, allow_google_signals: false, allow_ad_personalization_signals: false, ...pageContext()});
      const script = document.createElement('script'); script.async = true; script.src = 'https://www.googletagmanager.com/gtag/js?id=' + ID;
      document.head.append(script);
    }
    if (!pageSent) { pageSent = true; window.gtag('event', 'page_view', {send_to: ID, ...pageContext()}); }
  }
  function choose(allow) {
    try { localStorage.setItem(KEY, JSON.stringify({analytics: allow, at: Date.now()})); } catch {}
    apply(allow); banner.hidden = true;
    const settings = document.querySelector('[data-cookie-settings]'); if (settings) settings.focus({preventScroll: true});
  }
  banner.querySelector('[data-accept]').addEventListener('click', () => choose(true));
  banner.querySelector('[data-reject]').addEventListener('click', () => choose(false));
  document.querySelectorAll('[data-cookie-settings]').forEach(button => {
    button.hidden = false;
    button.addEventListener('click', () => { banner.hidden = false; banner.querySelector('[data-reject]').focus(); });
  });
  if (choice) apply(choice.analytics); else banner.hidden = false;
  document.addEventListener('click', event => {
    if (!accepted) return;
    const link = event.target.closest('a[href]'); if (!link) return;
    let name;
    try {
      const url = new URL(link.href);
      if (url.hostname === 'online-booking.semble.io') name = 'book_online_click';
      else if (url.protocol === 'tel:') name = 'phone_click';
      else if (url.protocol === 'mailto:') name = 'email_click';
    } catch { return; }
    if (name) window.gtag('event', name, {send_to: ID, ...pageContext()});
  });
})();

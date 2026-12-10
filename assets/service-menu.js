(() => {
  const menu = document.getElementById('menu');
  if (!menu) return;
  const groups = [...menu.querySelectorAll('[data-service-group]')];
  const desktop = () => matchMedia('(min-width:1601px)').matches;
  function close(group) { group.classList.remove('is-open'); group.querySelector('.service-toggle').setAttribute('aria-expanded', 'false'); }
  function open(group) {
    groups.forEach(other => { if (other !== group) close(other); });
    group.classList.add('is-open'); group.querySelector('.service-toggle').setAttribute('aria-expanded', 'true');
  }
  for (const group of groups) {
    const button = group.querySelector('.service-toggle');
    button.addEventListener('click', () => { group.classList.contains('is-open') ? close(group) : open(group); });
    group.addEventListener('pointerenter', event => { if (desktop() && event.pointerType === 'mouse') open(group); });
    group.addEventListener('pointerleave', event => { if (desktop() && event.pointerType === 'mouse' && !group.contains(document.activeElement)) close(group); });
    group.addEventListener('focusin', event => { if (desktop() && event.target.matches('.nav-service-row>a')) open(group); });
    group.addEventListener('focusout', event => { if (!group.contains(event.relatedTarget)) close(group); });
    group.addEventListener('keydown', event => {
      if (event.key === 'Escape') { event.preventDefault(); close(group); button.focus(); }
      if (event.key === 'ArrowDown' && event.target.closest('.nav-service-row')) { event.preventDefault(); open(group); group.querySelector('.service-submenu a').focus(); }
    });
    const current = location.pathname.replace(/\/?$/, '/');
    const matches = [...group.querySelectorAll('.service-submenu a')].some(link => new URL(link.href).pathname.replace(/\/?$/, '/') === current);
    if (matches) group.querySelector('.nav-service-row>a').classList.add('active');
  }
  document.addEventListener('click', event => { if (!menu.contains(event.target)) groups.forEach(close); });
  const resize = () => { if (desktop()) menu.style.maxHeight = ''; else if (menu.classList.contains('open')) menu.style.maxHeight = Math.max(120, innerHeight - menu.getBoundingClientRect().top - 12) + 'px'; };
  document.getElementById('hamburger')?.addEventListener('click', resize);
  addEventListener('resize', resize);
})();

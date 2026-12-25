(() => {
  const root = document.documentElement;
  const theme = document.querySelector('#theme');
  if (!document.body.classList.contains('index')) {
    root.dataset.theme = 'dark';
    try { root.dataset.theme = JSON.parse(localStorage.getItem('olt.theme')) || 'dark'; } catch {}
    theme.onclick = () => {
      root.dataset.theme = root.dataset.theme === 'dark' ? 'light' : 'dark';
      try { localStorage.setItem('olt.theme', JSON.stringify(root.dataset.theme)); } catch {}
    };
  }
  const rail = document.querySelector('#sidenav');
  const burger = document.querySelector('#burgerBtn');
  const overlay = document.querySelector('#navOverlay');
  const toggle = open => {
    burger.setAttribute('aria-expanded', String(open));
    rail.classList.toggle('mobile-open', open);
    overlay.classList.toggle('show', open);
    rail.inert = !open && mobile.matches;
  };
  const mobile = matchMedia('(max-width:767px)');
  mobile.onchange = () => toggle(false);
  toggle(false);
  burger.onclick = () => toggle(!rail.classList.contains('mobile-open'));
  overlay.onclick = () => toggle(false);
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && rail.classList.contains('mobile-open')) {
      toggle(false);
      burger.focus();
    }
  });
  rail.querySelectorAll('a').forEach(item => {
    item.title = item.textContent.trim();
    if (item.pathname === location.pathname && !item.hash) item.classList.add('active');
    item.addEventListener('click', () => toggle(false));
  });
})();

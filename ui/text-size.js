(() => {
  const choices = new Set(['100', '125', '150', '200']);
  const key = 'herd.textSize';
  const root = document.documentElement;

  function preference() {
    // A non-sensitive host cookie shares the preference across agent ports.
    try {
      const value = document.cookie.split(';').map(part => part.trim())
        .find(part => part.startsWith(key + '='))?.slice(key.length + 1);
      if (choices.has(value)) return value;
    } catch { /* Storage restrictions must not prevent reading the interface. */ }
    try {
      const value = localStorage.getItem(key);
      if (choices.has(value)) return value;
    } catch { /* The control still works for the current page. */ }
    return choices.has(root.dataset.textSize) ? root.dataset.textSize : '125';
  }

  function apply(value) {
    const size = choices.has(value) ? value : '125';
    root.dataset.textSize = size;
    const control = document.querySelector('#text-size');
    if (control) control.value = size;
  }

  apply(preference());
  const control = document.querySelector('#text-size');
  control?.addEventListener('change', () => {
    const value = choices.has(control.value) ? control.value : '125';
    apply(value);
    try { document.cookie = `${key}=${value}; Path=/; Max-Age=31536000; SameSite=Lax`; } catch {}
    try { localStorage.setItem(key, value); } catch {}
  });
  window.addEventListener('pageshow', () => apply(preference()));
  window.addEventListener('focus', () => apply(preference()));
})();

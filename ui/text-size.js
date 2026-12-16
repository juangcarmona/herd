(() => {
  const choices = new Set(['100', '125', '150', '200']);
  const key = 'herd.textSize';
  const root = document.documentElement;
  const themeKey = 'herd.appearance';
  const themes = new Set(['light', 'dark', 'system']);
  function appearance() {
    try {
      const cookie = document.cookie.split(';').map(part => part.trim())
        .find(part => part.startsWith(themeKey + '='))?.slice(themeKey.length + 1);
      if (themes.has(cookie)) return cookie;
      for (const name of [themeKey, 'herd.pack.theme', 'herd.operator.theme', 'herd.theme']) {
        let value = localStorage.getItem(name);
        if (value?.startsWith('"')) value = JSON.parse(value);
        if (themes.has(value)) return value;
      }
    } catch { /* Appearance storage is optional. */ }
    return themes.has(root.dataset.lhTheme) ? root.dataset.lhTheme : 'system';
  }
  function applyAppearance(theme) {
    root.dataset.lhTheme = theme;
    if (theme === 'system') delete root.dataset.theme;
    else root.dataset.theme = theme;
    const control = document.querySelector('#appearance-mode');
    if (control) control.value = theme;
  }
  function saveAppearance(theme) {
    applyAppearance(themes.has(theme) ? theme : 'system');
    try { document.cookie = `${themeKey}=${theme}; Path=/; Max-Age=31536000; SameSite=Lax`; } catch {}
    try { localStorage.setItem(themeKey, theme); } catch {}
  }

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
  applyAppearance(appearance());
  document.querySelector('#theme')?.addEventListener('click', () => {
    const dark = root.dataset.lhTheme === 'dark' || root.dataset.lhTheme === 'system' && matchMedia('(prefers-color-scheme:dark)').matches;
    const theme = dark ? 'light' : 'dark';
    saveAppearance(theme);
  });
  document.querySelector('#appearance-mode')?.addEventListener('change', event => saveAppearance(event.target.value));
  const control = document.querySelector('#text-size');
  control?.addEventListener('change', () => {
    const value = choices.has(control.value) ? control.value : '125';
    apply(value);
    try { document.cookie = `${key}=${value}; Path=/; Max-Age=31536000; SameSite=Lax`; } catch {}
    try { localStorage.setItem(key, value); } catch {}
  });
  const restore = () => {apply(preference()); applyAppearance(appearance());};
  window.addEventListener('pageshow', restore);
  window.addEventListener('focus', restore);
})();

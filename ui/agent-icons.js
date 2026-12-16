const portraits = new Map([
  'owl', 'suricata', 'hawk', 'spider', 'shepherd', 'cricket', 'dolphin',
  'beaver', 'elephant', 'fox',
].map(name => [name, name]));
portraits.set('suri', 'suricata');
portraits.set('castor', 'beaver');

// Illustration lookup affects presentation only, never an agent's identity or grants.
export function agentAvatar(name, extraClass = '', species = name) {
  const avatar = document.createElement('span');
  avatar.className = ['avatar', extraClass].filter(Boolean).join(' ');
  avatar.setAttribute('aria-hidden', 'true');
  const initials = name.slice(0, 2).toUpperCase();
  const portrait = portraits.get(species.toLowerCase());
  if (!portrait) { avatar.textContent = initials; return avatar; }
  avatar.classList.add('animal-avatar');
  avatar.dataset.lhTheme = 'light';
  const image = document.createElement('img');
  image.src = '/animal-icons/' + portrait + '.svg';
  image.alt = '';
  image.width = image.height = 64;
  image.addEventListener('error', () => {
    avatar.classList.remove('animal-avatar');
    delete avatar.dataset.lhTheme;
    avatar.textContent = initials;
  }, {once: true});
  avatar.append(image);
  return avatar;
}

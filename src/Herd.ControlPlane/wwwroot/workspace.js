import {mountAgents} from './agents.js';

const $ = id => document.getElementById(id);
const views = new Set(['chat', 'agents', 'activity', 'settings']);
const titles = {chat:'Conversations', agents:'Agents', activity:'Activity', settings:'Settings'};

function readRoute() {
  const params = new URLSearchParams(location.hash.slice(1));
  const query = new URLSearchParams(location.search);
  if (params.has('task') || params.has('investigation')) params.set('view', 'activity');
  if (query.has('agent')) { params.set('view', 'agents'); params.set('agent', query.get('agent')); params.set('edit', '1'); }
  if (query.has('new')) { params.set('view', 'agents'); params.set('new', '1'); }
  if (!params.has('view')) params.set('view', location.pathname === '/operator/requests' ? 'activity' : 'chat');
  if (!views.has(params.get('view'))) return {view:'chat'};
  return Object.fromEntries(params);
}

export function createWorkspace(chat) {
  let route, rendering = 0, operator, managementLoad;
  const agentView = mountAgents({startChat: name => {
    navigate({view:'chat',new:'1'});
    chat.chooseAgent(name);
    $('message').focus();
  }});

  function closeNavigation() {
    const wasOpen = document.body.classList.contains('navigation-open');
    document.body.classList.remove('navigation-open');
    document.querySelector('.workspace-body').inert = false;
    $('navigation').removeAttribute('role');
    $('navigation').removeAttribute('aria-modal');
    $('navigation-toggle').setAttribute('aria-expanded', 'false');
    $('navigation-backdrop').hidden = true;
    if (wasOpen) $('navigation-toggle').focus();
  }
  function openNavigation() {
    document.body.classList.add('navigation-open');
    document.querySelector('.workspace-body').inert = true;
    $('navigation').setAttribute('role','dialog');
    $('navigation').setAttribute('aria-modal','true');
    $('navigation-toggle').setAttribute('aria-expanded', 'true');
    $('navigation-backdrop').hidden = false;
    $('navigation-close').focus();
  }
  $('navigation-toggle').onclick = () => document.body.classList.contains('navigation-open') ? closeNavigation() : openNavigation();
  matchMedia('(max-width:60rem)').addEventListener('change',event => {if (!event.matches) closeNavigation();});
  $('navigation-close').onclick = $('navigation-backdrop').onclick = closeNavigation;
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape') closeNavigation();
    if (event.key === 'Tab' && document.body.classList.contains('navigation-open')) {
      const controls = [...$('navigation').querySelectorAll('a,button,summary')].filter(node => node.getClientRects().length);
      const first = controls[0], last = controls.at(-1);
      if (event.shiftKey && document.activeElement === first) {event.preventDefault(); last.focus();}
      else if (!event.shiftKey && document.activeElement === last) {event.preventDefault(); first.focus();}
    }
  });
  $('navigation').addEventListener('click', event => {
    const link = event.target.closest('a[data-nav]');
    if (!link || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button) return;
    event.preventDefault();
    navigate({view:link.dataset.nav, ...(link.dataset.nav === 'chat' && chat.selected ? {thread:chat.selected} : {})});
  });
  $('new-thread').onclick = () => navigate({view:'chat',new:'1'});
  document.querySelector('.skip').onclick = event => {
    event.preventDefault(); $('workspace').focus();
  };
  $('add-agent').onclick = () => navigate({view:'agents',new:'1'});
  $('open-aspire').href = `https://${location.hostname}:18888/`;

  // text-size.js owns the shared preference controls, including system appearance.
  const appearance = $('appearance-mode');
  appearance.value = document.documentElement.dataset.lhTheme || 'system';

  async function management() {
    if (!managementLoad) managementLoad = (async () => {
      const response = await fetch('/operator/pack/management.html', {cache:'no-store'});
      if (!response.ok) throw Error('The advanced workspace could not be loaded. Open this view again to retry.');
      // Only a same-origin application template is inserted here, never model or source content.
      $('management').innerHTML = await response.text();
      for (const id of ['investigations','definitions']) $(id).hidden = true;
      const {mountOperator} = await import('/console.js');
      operator = mountOperator($('management'), navigate, notify);
      await operator.ready;
      return operator;
    })().catch(error => {managementLoad = null; throw error;});
    return managementLoad;
  }
  function locationFor(params) {
    return '/operator/pack#' + new URLSearchParams(params);
  }
  function notify(params) {
    // A selected record updates the address without remounting its editor or reader.
    if (route?.view !== params.view) return;
    if (locationFor(params) !== location.pathname + location.hash) {
      history.pushState(null, '', locationFor(params));
      route = params;
    }
  }
  function navigate(params, replace = false) {
    const target = locationFor(params);
    if (target !== location.pathname + location.search + location.hash)
      history[replace ? 'replaceState' : 'pushState'](null, '', target);
    render(params);
  }
  async function render(params) {
    const version = ++rendering;
    const previous = route;
    route = params;
    $('workspace-error').hidden = true;
    closeNavigation();
    operator?.pause();
    $('management').hidden = true;
    for (const section of document.querySelectorAll('[data-view]')) section.hidden = section.dataset.view !== params.view;
    $('view-title').textContent = titles[params.view];
    document.title = `Herd · ${titles[params.view]}`;
    for (const link of document.querySelectorAll('[data-nav]')) {
      if (link.dataset.nav === params.view) link.setAttribute('aria-current', 'page');
      else link.removeAttribute('aria-current');
    }
    try {
      if (params.view === 'chat') {
        if (params.new) chat.newThread();
        else if (params.thread && params.thread !== chat.selected) chat.openThread(params.thread);
        else if (!params.thread && chat.selected) chat.newThread();
      } else if (params.view === 'agents' && !params.edit && !params.new) {
        await agentView.show(params.agent);
      } else if (params.view === 'settings') {
        appearance.value = document.documentElement.dataset.lhTheme || 'system';
      } else {
        $('agents-view').hidden = true;
        $('management').hidden = false;
        const controller = await management();
        if (version !== rendering) return;
        if (params.view === 'activity') await controller.showActivity(params);
        else if (params.new) {if (await controller.newAgent() === false && previous) navigate(previous,true);}
        else {
          const opened = await controller.editAgent(params.agent);
          if (opened === false && previous) navigate(previous, true);
        }
      }
    } catch (error) {
      if (version !== rendering) return;
      $('management').hidden = true;
      $('workspace-error').textContent = error.message || 'This view could not be loaded. Open it again to retry.';
      $('workspace-error').hidden = false;
    }
  }
  let locationFrame;
  const restoreLocation = () => {
    cancelAnimationFrame(locationFrame);
    locationFrame = requestAnimationFrame(() => {
      const params = readRoute(), keys = Object.keys(params);
      // One hash navigation can emit both events, even across animation frames.
      if (keys.length === Object.keys(route).length && keys.every(key => params[key] === route[key])) return;
      render(params);
    });
  };
  window.addEventListener('popstate', restoreLocation);
  window.addEventListener('hashchange', restoreLocation);
  const initial = readRoute();
  if (!location.hash && !location.search && initial.view === 'chat' && chat.selected) initial.thread = chat.selected;
  navigate(initial, true);
  return {navigate, selectedThread(id) {notify({view:'chat',thread:id});}, get view() {return route?.view;}};
}

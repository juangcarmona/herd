import {markdown} from '/operator/pack/markdown.js';

// Old bookmarks carry their record identifier in a fragment, which an HTTP
// redirect cannot inspect. Restore the existing request viewer for those links.
const legacyRecord = new URLSearchParams(location.hash.slice(1));
if (legacyRecord.has('task') || legacyRecord.has('investigation')) location.replace('/operator/requests' + location.hash);

const $ = id => document.getElementById(id);
const el = (tag, text, cls) => {const node = document.createElement(tag); if (text !== undefined) node.textContent = text; if (cls) node.className = cls; return node;};
const key = prefix => prefix + '-' + [...crypto.getRandomValues(new Uint8Array(16))].map(byte => byte.toString(16).padStart(2,'0')).join('');
const active = new Set(['queued', 'running', 'waiting-user', 'waiting-specialist']);
const labels = {'queued':'Queued', 'running':'Working', 'waiting-user':'Waiting for your choice', 'waiting-specialist':'Waiting for a specialist', 'completed':'Complete', 'partial':'Partial result', 'failed':'Failed', 'uncertain':'Interrupted · outcome uncertain', 'cancelled':'Cancelled', 'expired':'Expired', 'news':'News', 'no-news':'No news', 'unavailable':'Source unavailable'};
const friendly = {'pack-disabled':'Pack conversations are not enabled in this deployment.', 'consultation-denied':'This specialist is outside the configured communication permissions.', 'question-no-longer-waiting':'This question is no longer waiting. Refresh the conversation before answering.', 'no-turn-to-steer':'There is no active answer to correct. Choose “Queue this message” to send a new question.', 'routine-confirmation-required':'Routine scheduling must be enabled and this schedule explicitly confirmed.', 'invalid-routine-schedule':'Choose at least one day and a valid time in the configured timezone.', 'routine-read-only-specialist-required':'Choose a specialist with read-only tools for this routine.', 'conversation-busy':'Wait for the current conversation work to finish.', 'steering-pending':'Your correction is waiting to be applied.', 'request-key-conflict':'This request identifier already belongs to different content. Refresh before sending again.'};
let selected = localStorage.getItem('herd.pack.thread') || null;
let status = null, detail = null, threads = [], pendingMessage = null, createKey = key('thread'), refreshing = false;
let questionSignature = '', workSignature = '', routineSignature = '';
let refreshTimer, retryAfterUntil = 0, rosterLoaded = false;

async function responseValue(response) {
  const value = response.status === 204 ? null : await response.json();
  if (response.status === 429 && value?.code === 'operator-rate-limited') {
    retryAfterUntil = Date.now() + Math.max(1, Number(response.headers.get('Retry-After')) || 60) * 1000;
    throw new Error(value.message);
  }
  if (!response.ok) throw new Error(friendly[value?.code] || value?.code || 'The request could not be completed. Your message has been kept.');
  return value;
}
async function api(path, body) {
  return responseValue(await fetch('/operator/pack' + path, {method:body === undefined ? 'GET' : 'POST', headers:body === undefined ? {} : {'Content-Type':'application/json'}, body:body === undefined ? undefined : JSON.stringify(body), cache:'no-store'}));
}
function showError(error) {$('error').textContent = error.message || 'The connection is unavailable.'; $('error').hidden = false;}
function clearError() {$('error').hidden = true; $('error').textContent = '';}
async function action(operation) {try {clearError(); await operation(); await refresh();} catch (error) {showError(error);}}
function pick(id) {selected = id; detail = null; pendingMessage = null; localStorage.setItem('herd.pack.thread', id); $('transcript').replaceChildren(); questionSignature = workSignature = routineSignature = ''; refresh();}

function renderThreads() {
  const previous = new Map([...$('thread-list').children].map(node => [node.dataset.id, node]));
  const nodes = threads.map(thread => {
    const node = previous.get(thread.id) || el('button'); node.type = 'button'; node.dataset.id = thread.id;
    if (node.textContent !== thread.title) node.textContent = thread.title;
    node.setAttribute('aria-current', String(thread.id === selected)); node.onclick = () => pick(thread.id); return node;
  });
  $('thread-list').replaceChildren(...nodes);
  $('thread-state').textContent = threads.length ? '' : 'Your first message will start a conversation.';
}
function renderConversation() {
  $('thread-title').textContent = detail.thread.title;
  $('transcript').querySelector('.welcome')?.remove();
  const existing = new Set([...$('transcript').children].map(node => node.dataset.messageId));
  for (const message of detail.thread.messages) {
    if (['activity','guidance','consult'].includes(message.kind)) continue;
    if (existing.has(message.id)) continue;
    const article = el('article', undefined, 'message'); article.dataset.messageId = message.id; article.dataset.kind = message.kind;
    const who = message.agent || (['user','steer','choice'].includes(message.kind) ? 'You' : 'Herd');
    article.append(el('small', who + ' · ' + new Date(message.at).toLocaleString()));
    if (message.kind === 'answer') {
      const turn = detail.turns.find(turn => turn.id === message.turnId);
      if (turn?.parentId) {
        const contribution = el('details');
        contribution.append(el('summary', 'Read ' + who + '’s contribution'), markdown(message.text));
        article.append(contribution);
      } else article.append(markdown(message.text));
    } else article.append(el('p', message.text));
    $('transcript').append(article);
  }
  const unfinished = detail.turns.filter(turn => active.has(turn.status));
  $('reset-context').disabled = unfinished.length > 0;
  $('send-state').textContent = unfinished.length ? unfinished.length + ' task(s) in this conversation. Your selected send action will apply.' : 'A follow-up uses this conversation’s recorded context.';
  const questions = detail.turns.filter(turn => turn.status === 'waiting-user' && turn.question && !turn.question.answer);
  const qSignature = JSON.stringify(questions);
  if (qSignature !== questionSignature) {
    questionSignature = qSignature; $('questions').replaceChildren();
    for (const turn of questions) {
      const card = el('section', undefined, 'question'); card.append(el('h2', turn.agent + ' needs your choice'), el('p', turn.question.text));
      for (const option of turn.question.options) {
        const button = el('button', option); button.type = 'button';
        button.onclick = () => action(async () => {button.disabled = true; try {await api('/threads/' + selected + '/answers', {questionId:turn.question.id, answer:option, requestKey:'answer-' + turn.question.id});} finally {button.disabled = false;}});
        card.append(button);
      }
      const other = el('form');
      const label = el('label', 'Another answer');
      const input = el('input'); input.type = 'text'; input.maxLength = 1000; input.required = true;
      input.id = 'question-other-' + turn.question.id; label.htmlFor = input.id; label.append(input);
      const submit = el('button', 'Use this answer'); submit.type = 'submit'; other.append(label, submit);
      other.onsubmit = event => {event.preventDefault(); action(() => api('/threads/' + selected + '/answers', {questionId:turn.question.id, answer:input.value.trim(), requestKey:'answer-' + turn.question.id}));};
      card.append(other);
      $('questions').append(card);
    }
  }
  const visible = detail.turns.filter(turn => active.has(turn.status) || ['partial','uncertain','failed','expired','cancelled'].includes(turn.status) || turn.isRoutine).slice(-12);
  const signature = JSON.stringify(visible);
  if (signature !== workSignature) {
    workSignature = signature; $('work').replaceChildren();
    for (const turn of visible) {
      const card = el('section', undefined, 'work-item'); card.dataset.status = turn.status; card.dataset.outcome = turn.outcome || '';
      card.append(el('strong', turn.agent + ' · ' + (labels[turn.status] || turn.status)));
      if (turn.parentId) card.append(el('p', 'Contributing to the interlocutor’s request.', 'muted'));
      if (turn.outcome) card.append(el('p', (labels[turn.outcome] || turn.outcome) + (turn.summary ? ': ' + turn.summary : '')));
      if (turn.code) card.append(el('p', turn.code, 'muted'));
      if (active.has(turn.status)) {const button = el('button', 'Stop this task'); button.type = 'button'; button.onclick = () => action(() => api('/threads/' + selected + '/turns/' + turn.id + '/cancel', {})); card.append(button);}
      $('work').append(card);
    }
  }
  $('usage').textContent = detail.usage ? `${detail.usage.modelRequests} retained model requests · ${detail.usage.totalTokens ?? 'Unknown'} measured tokens. ${detail.usage.meaning}` : 'Usage unavailable.';
  const activities = [...detail.thread.messages.filter(message=>['activity','guidance','consult'].includes(message.kind))
    .map(message=>({agent:message.agent,kind:message.kind,text:message.text,timestamp:message.at})), ...(detail.activity || [])];
  const activitySignature = JSON.stringify(activities);
  if ($('activity-list').dataset.signature !== activitySignature) {
    $('activity-list').dataset.signature = activitySignature;
    $('activity-list').replaceChildren(...activities.map(item => el('p', `${item.agent} · ${item.kind} · ${item.text} · ${new Date(item.timestamp).toLocaleTimeString()}`, 'muted')));
  }
  renderRoutines();
}
function renderRoutines() {
  const signature = JSON.stringify(detail.routines);
  if (signature === routineSignature) return;
  routineSignature = signature; $('routine-list').replaceChildren();
  for (const routine of detail.routines) {
    const card = el('section', undefined, 'routine');
    card.append(el('h3', routine.name), el('p', routine.localTime + ' · ' + routine.timeZone + ' · ' + (routine.paused ? 'Paused' : 'Enabled')), el('p', routine.prompt, 'muted'));
    const outcome = detail.turns.find(turn => turn.id === routine.lastTurnId);
    if (outcome) card.append(el('p', 'Last outcome: ' + (labels[outcome.outcome || outcome.status] || outcome.status)));
    for (const [command, label] of [[routine.paused ? 'resume' : 'pause', routine.paused ? 'Resume' : 'Pause future runs'], ['run','Run now'], ['delete','Delete']]) {
      const button = el('button', label); button.type = 'button';
      button.onclick = () => action(() => api('/threads/' + selected + '/routines/' + routine.id + '/' + command, command === 'run' ? {requestKey:key('routine-now')} : {})); card.append(button);
    }
    $('routine-list').append(card);
  }
}
async function refresh() {
  if (refreshing) return; refreshing = true;
  try {
    status = await api('/status');
    $('pack-state').textContent = status.enabled ? 'Owl is the default interlocutor. Each specialist keeps its own source permissions.' : friendly['pack-disabled'];
    $('send').disabled = !status.enabled;
    $('create-routine').disabled = !status.routinesEnabled || !selected;
    $('routine-zone').value = status.timeZone || '';
    $('routine-state').textContent = status.routinesEnabled ? 'Only this explicit confirmation enables a new routine.' : 'Routine scheduling is not enabled, or its timezone has not been configured.';
    if (!status.enabled) return;
    if (!rosterLoaded) await roster();
    threads = await api('/threads'); renderThreads();
    if (selected) {
      if (!threads.some(thread => thread.id === selected)) {selected = null; localStorage.removeItem('herd.pack.thread'); return;}
      detail = await api('/threads/' + selected); renderConversation();
    }
  } catch (error) {$('pack-state').textContent = error.message || 'Connection unavailable. The last visible conversation is kept.';}
  finally {refreshing = false; scheduleRefresh();}
}
function scheduleRefresh() {
  clearTimeout(refreshTimer);
  if (document.hidden) return;
  const working = detail?.turns.some(turn => active.has(turn.status));
  refreshTimer = setTimeout(refresh, Math.max(working ? 1500 : 10000, retryAfterUntil - Date.now()));
}
document.addEventListener('visibilitychange', () => {
  if (document.hidden) clearTimeout(refreshTimer);
  else refresh();
});
$('composer').onsubmit = event => {
  event.preventDefault();
  action(async () => {
    const message = $('message').value.trim(); if (!message) return;
    $('send').disabled = true;
    if (!selected) {const thread = await api('/threads', {title:message.slice(0,100), requestKey:createKey}); selected = thread.id; localStorage.setItem('herd.pack.thread', selected); $('transcript').replaceChildren();}
    const command = {message, agent:$('recipient').value || null, busyAction:$('busy-action').value};
    if (!pendingMessage || JSON.stringify(pendingMessage.command) !== JSON.stringify(command)) pendingMessage = {command, requestKey:key('message')};
    try {await api('/threads/' + selected + '/messages', {...command, requestKey:pendingMessage.requestKey}); $('message').value = ''; pendingMessage = null;}
    finally {$('send').disabled = !status?.enabled;}
  });
};
$('new-thread').onclick = () => {selected = null; detail = null; createKey = key('thread'); pendingMessage = null; localStorage.removeItem('herd.pack.thread'); $('transcript').replaceChildren(el('p', 'Your next message starts a new conversation.', 'muted')); $('questions').replaceChildren(); $('work').replaceChildren(); $('routine-list').replaceChildren(); $('thread-title').textContent = 'A new conversation with Owl'; $('reset-context').disabled = true; questionSignature = workSignature = routineSignature = ''; renderThreads(); $('message').focus();};
$('reset-context').onclick = () => action(() => api('/threads/' + selected + '/reset', {}));
$('routine-form').onsubmit = event => {event.preventDefault(); action(async () => {if (!selected) throw new Error('Start a conversation first.'); await api('/threads/' + selected + '/routines', {name:$('routine-name').value.trim(), prompt:$('routine-prompt').value.trim(), agent:$('routine-agent').value, timeZone:$('routine-zone').value, localTime:$('routine-time').value, days:[...document.querySelectorAll('input[name=day]:checked')].map(input => Number(input.value)), confirmed:$('routine-confirm').checked}); $('routine-confirm').checked = false; routineSignature = '';});};
async function connections() {
  $('connections').hidden = false; $('connections-toggle').setAttribute('aria-expanded','true'); $('connections-close').focus();
  $('connection-list').replaceChildren(el('p', 'Loading connection state…', 'muted'));
  try {
    const response = await fetch('/operator/connections', {cache:'no-store'});
    if (!response.ok) throw new Error('Connection settings are not available in this deployment.');
    const cards = await response.json(); $('connection-list').replaceChildren();
    for (const connection of cards) {
      const card = el('section', undefined, 'connection');
      card.append(el('h3', connection.name), el('p', connection.state), el('p', connection.message, 'muted'));
      if (connection.lastVerifiedAt) card.append(el('p', 'Last verified: ' + new Date(connection.lastVerifiedAt).toLocaleString(), 'muted'));
      if (connection.lastVerification) card.append(el('p', 'Last check: ' + connection.lastVerification + (connection.lastVerificationCode ? ' · ' + connection.lastVerificationCode : ''), 'muted'));
      if (connection.authorizePath) {const button = el('button','Authorize in Home Assistant'); button.type = 'button'; button.onclick = () => action(async () => {const response = await fetch(connection.authorizePath, {method:'POST',headers:{'Content-Type':'application/json'},body:'{}'}); const result = await response.json(); if (!response.ok) throw new Error(result.code || 'Authorization could not start.'); location.assign(result.url);}); card.append(button);}
      if (connection.verifyPath) {const button = el('button','Verify one permitted read'); button.type = 'button'; button.onclick = () => action(async () => {button.disabled = true; try {const response = await fetch(connection.verifyPath,{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'}); if (!response.ok) throw new Error('Source verification failed.'); await connections();} finally {button.disabled=false;}}); card.append(button);}
      if (connection.revokePath) {const button = el('button','Revoke this connection'); button.type = 'button'; button.onclick = () => action(async () => {const response = await fetch(connection.revokePath,{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'}); if (!response.ok) throw new Error('Revocation was not confirmed. The credential has been kept for recovery.'); await connections();}); card.append(button);}
      $('connection-list').append(card);
    }
  } catch (error) {$('connection-list').replaceChildren(el('p', error.message));}
}
$('connections-toggle').onclick = connections;
function closeConnections() {$('connections').hidden = true; $('connections-toggle').setAttribute('aria-expanded','false'); $('connections-toggle').focus();}
$('connections-close').onclick = closeConnections;
document.addEventListener('keydown', event => {if (event.key === 'Escape' && !$('connections').hidden) closeConnections();});
for (const button of document.querySelectorAll('[data-prompt]')) button.onclick = () => {$('message').value = button.dataset.prompt; $('message').focus();};
async function roster() {
  const catalog = await responseValue(await fetch('/operator/catalog', {cache:'no-store'}));
  for (const agent of catalog.agents.filter(agent => agent.running)) {
    if (agent.name !== 'owl') {const option = el('option', agent.name); option.value = agent.name; $('recipient').append(option);}
    const option = el('option', agent.name); option.value = agent.name; $('routine-agent').append(option);
  }
  if ([...$('routine-agent').options].some(option=>option.value==='shepherd')) $('routine-agent').value='shepherd';
  rosterLoaded = true;
}
await refresh();

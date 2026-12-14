import {updateTaskCard, agentTask, updateRequestList} from '/task-card.js';
'use strict';
const roles = {
  suricata: {name:'Suricata', mark:'S', subtitle:'Salud del host', purpose:'Salud, capacidad y servicios de Bastion.', greeting:'Una vista clara de tu infraestructura.', prompts:[['Estado de Bastion','Revisa recursos, servicios y alertas actuales.'],['Capacidad disponible','¿Hay presión de memoria, disco o procesos?']]},
  hawk: {name:'Hawk', mark:'H', subtitle:'Red y dispositivos', purpose:'Visibilidad de tus redes, dispositivos y topología.', greeting:'¿Qué está pasando en tu red?', prompts:[['Mapa de la red','¿Qué dispositivos ves en la red de Bastion?'],['Las dos casas','Compara la visibilidad de Node Home y Almorox.']]},
  spider: {name:'Spider', mark:'Sp', subtitle:'Rutas y conectividad', purpose:'Rutas y conectividad entre tus dos casas y el hub VPN.', greeting:'Entiende cómo se conecta todo.', prompts:[['Revisar conectividad','Consulta las rutas disponibles entre las dos casas.'],['Cobertura de la VPN','¿Qué puedes confirmar sobre la VPN y qué datos faltan?']]},
  shepherd: {name:'Shepherd', mark:'Sh', subtitle:'Hogar y sensores', purpose:'Home Assistant, Zigbee y observaciones ambientales.', greeting:'Toma el pulso a tus dos casas.', prompts:[['Sensores disponibles','¿Qué sensores y dispositivos de Home Assistant conoces?'],['Estado del hogar','Resume las observaciones ambientales y su antigüedad.']]}
};
const $ = selector => document.querySelector(selector);
const nf = new Intl.NumberFormat('es-ES', {maximumFractionDigits:1});
const integer = new Intl.NumberFormat('es-ES');
let agent, snapshot, currentHistory = null, selection = null, busy = false, queryTimer;
let history = [];
let pollTimer, refreshing = false;
const input = $('#message');
function el(tag, text, className) { const node = document.createElement(tag); if (text !== undefined) node.textContent = text; if (className) node.className = className; return node; }
function format(value, digits = false) { return Number.isFinite(value) ? (digits ? nf : integer).format(value) : '—'; }
function time(value, seconds = false) { const date = new Date(value); return Number.isFinite(date.getTime()) ? date.toLocaleTimeString('es-ES', {hour:'2-digit', minute:'2-digit', ...(seconds ? {second:'2-digit'} : {})}) : '—'; }
function duration(ms) { return Number.isFinite(ms) ? (ms < 1000 ? nf.format(ms) + ' ms' : nf.format(ms / 1000) + ' s') : '—'; }
function readStorage(storage, key, fallback) { try { return JSON.parse(window[storage].getItem(key)) ?? fallback; } catch { return fallback; } }
function store(storage, key, value) { try { window[storage].setItem(key, JSON.stringify(value)); } catch { /* A disabled or full browser store must not prevent a query. */ } }
const preference = readStorage('localStorage', 'herd.theme', null);
if (preference === 'light' || preference === 'dark') document.documentElement.dataset.theme = preference;
$('#theme').addEventListener('click', () => { const dark = document.documentElement.dataset.theme ? document.documentElement.dataset.theme === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches; const next = dark ? 'light' : 'dark'; document.documentElement.dataset.theme = next; store('localStorage', 'herd.theme', next); });
function roleInfo(name) {
  return roles[name] ?? (roles[name] = {name:name.charAt(0).toUpperCase()+name.slice(1),mark:name.slice(0,2).toUpperCase(),subtitle:'Agente de Herd',purpose:'Agente definido por el operador. Consulta su definición para ver la misión y los límites.',greeting:'¿En qué puedo ayudarte?',prompts:[['Ámbito del agente','Resume tu misión, los nodos y las capacidades que tienes disponibles.']]});
}
function renderRoster(entries) {
  $('#agents').replaceChildren(); $('#agent-count').textContent = String(entries.length).padStart(2,'0');
  for (const {name:role,port} of entries) {
    const info=roleInfo(role); const link=el('a',undefined,'agent-link'); link.href=`http://${location.hostname}:${port}/`; link.dataset.agent=role;
    link.append(el('span',info.mark,'avatar')); const label=el('span'); label.append(el('strong',info.name),el('small',info.subtitle)); link.append(label,el('span',undefined,'agent-state')); $('#agents').append(link);
  }
}
renderRoster(Object.keys(roles).map((name,index)=>({name,port:17641+index})));
$('#manage-agents').href=`http://${location.hostname}:17640/?new=1`;
for (const selector of ['#aspire', '#aspire-sidebar']) $(selector).href = `https://${location.hostname}:18888/`;
$('#menu-toggle').addEventListener('click', () => { const open = document.body.classList.toggle('menu-open'); document.body.classList.remove('inspect-open'); $('#menu-toggle').setAttribute('aria-expanded', open); $('#inspector-toggle').setAttribute('aria-expanded', false); });
function showInspector() { document.body.classList.add('inspect-open'); document.body.classList.remove('menu-open'); $('#inspector-toggle').setAttribute('aria-expanded', true); $('#menu-toggle').setAttribute('aria-expanded', false); }
$('#inspector-toggle').addEventListener('click', () => { const open = document.body.classList.toggle('inspect-open'); document.body.classList.remove('menu-open'); $('#inspector-toggle').setAttribute('aria-expanded', open); $('#menu-toggle').setAttribute('aria-expanded', false); $('#inspector-toggle').setAttribute('aria-label', open ? 'Volver a la conversación' : 'Mostrar observabilidad'); });
function tab(name) { for (const button of document.querySelectorAll('[role=tab]')) { const active = button.id === 'tab-' + name; button.setAttribute('aria-selected', active); button.tabIndex = active ? 0 : -1; $('#' + button.getAttribute('aria-controls')).hidden = !active; } }
const tabs = [...document.querySelectorAll('[role=tab]')];
for (const [index, button] of tabs.entries()) { button.addEventListener('click', () => tab(button.id.slice(4))); button.addEventListener('keydown', event => { if (!['ArrowLeft','ArrowRight','Home','End'].includes(event.key)) return; event.preventDefault(); const next = event.key === 'Home' ? 0 : event.key === 'End' ? tabs.length - 1 : (index + (event.key === 'ArrowRight' ? 1 : -1) + tabs.length) % tabs.length; tabs[next].click(); tabs[next].focus(); }); }
function renderHistory() {
  const host=$('#history');
  if(!history.length){host.replaceChildren(el('p','Tus consultas aparecerán aquí. Historial guardado en el servidor.','sidebar-empty'));return;}
  updateRequestList(host,history.map(entry=>({id:entry.key,kind:'individual',agent:agent.name,question:entry.question,status:entry.taskData?.status || entry.status,created:entry.at,entry})),
    currentHistory,'history-item',item=>{if(busy)return;openRequest(item.entry);$('#menu-toggle').setAttribute('aria-expanded',false);$('#inspector-toggle').setAttribute('aria-expanded',false);});
}
function renderEmpty() {
  delete $('#messages').taskSignature;delete $('#messages').dataset.taskId;
  const info = roles[agent.name]; const empty = el('div', undefined, 'empty-conversation'); empty.append(el('div', '✳', 'empty-mark'), el('h2', info.greeting), el('p', 'Consulta las observaciones del agente y sigue cada ejecución: herramientas, tokens, tiempos y decisiones de acceso.'));
  const suggestions = el('div', undefined, 'suggestions'); for (const [title, prompt] of info.prompts) { const button = el('button', undefined, 'suggestion'); const heading = el('strong', title); heading.append(el('b', '↗')); button.append(heading, el('span', prompt)); button.addEventListener('click', () => { input.value = prompt; input.focus(); }); suggestions.append(button); } empty.append(suggestions); $('#messages').replaceChildren(empty);
}
async function copy(text, button) { try { if (navigator.clipboard?.writeText) await navigator.clipboard.writeText(text); else { const buffer = el('textarea', text, 'sr-only'); document.body.append(buffer); buffer.select(); if (!document.execCommand('copy')) throw Error(); buffer.remove(); } button.textContent = 'Copiado'; setTimeout(() => { button.textContent = 'Copiar respuesta'; }, 1800); } catch { button.textContent = 'No se pudo copiar'; } }
function renderConversation(entry) {
  const task = entry.taskData ? agentTask(entry.taskData) : {id:entry.executionId || entry.key, agent:agent.name, question:entry.question,
    status:entry.status || 'returned', created:entry.started || null, finished:entry.at, answer:entry.answer, events:[], evidence:[], usage:null};
  updateTaskCard($('#messages'),task);
  const answer = $('#messages .message.assistant');
  if(answer && !answer.querySelector('.message-footer')) {
    const footer=el('div',undefined,'message-footer'),copyButton=el('button','Copiar respuesta','text-button');
    copyButton.addEventListener('click',()=>copy(entry.taskData?.answer || entry.answer,copyButton));footer.append(copyButton);
    if(entry.executionId){const button=el('button','Ver ejecución ↗','text-button');button.addEventListener('click',()=>selectRun(entry.executionId,true));footer.append(button);}
    answer.append(footer);
  }
}
let requestKey=null, requestStarted=null, taskSelectionVersion=0, selectionPoll, historyReadVersion=0;
async function loadRequestHistory(follow = false) {
  const version=++historyReadVersion;
  try {
    const response=await fetch('/api/tasks',{cache:'no-store'});if(!response.ok)throw Error();
    const items=await response.json();if(version!==historyReadVersion)return;
    const retained=items.map(item=>({key:item.id,executionId:item.id,question:item.question,at:item.created,status:item.status,requestKey:item.requestKey,retained:true}));
    const known=new Set(retained.map(item=>item.executionId));history=[...retained,...history.filter(item=>!known.has(item.executionId))].slice(0,1000);
    renderHistory();$('#query-history-note').hidden=true;
    if(follow && requestKey){const own=retained.find(item=>item.requestKey===requestKey);if(own){currentHistory=own.key;await openRequest(own,false);}}
  } catch {if(version===historyReadVersion){$('#query-history-note').hidden=false;$('#query-history-note').textContent='No se pudo actualizar el historial del servidor. Se conserva la última vista recibida.';}}
}
async function openRequest(entry, navigate = true) {
  clearTimeout(selectionPoll);const version=++taskSelectionVersion;
  try {
    if(entry.retained){const response=await fetch('/api/tasks/'+encodeURIComponent(entry.executionId),{cache:'no-store'});if(!response.ok)throw Error();entry.taskData=await response.json();entry.answer=entry.taskData.answer;}
    if(version!==taskSelectionVersion)return;
    currentHistory=entry.key;renderConversation(entry);renderHistory();
    if(navigate){tab('chat');document.body.classList.remove('menu-open','inspect-open');}
    if(entry.executionId)selectRun(entry.executionId,false);
    if(entry.taskData?.status==='running' && !busy)selectionPoll=setTimeout(()=>openRequest(entry,false),5000);
  } catch {if(version===taskSelectionVersion){$('#query-history-note').hidden=false;$('#query-history-note').textContent='La petición no se pudo cargar. Puedes volver a seleccionar su entrada para reintentar la lectura.';}}
}
$('#new-query').addEventListener('click', () => { if (busy || !agent) return; clearTimeout(selectionPoll); taskSelectionVersion++; requestKey=null; currentHistory = null; selection = null; renderHistory(); renderEmpty(); renderActivity(); input.value = ''; tab('chat'); document.body.classList.remove('menu-open', 'inspect-open'); $('#menu-toggle').setAttribute('aria-expanded', false); $('#inspector-toggle').setAttribute('aria-expanded', false); input.focus(); });
input.addEventListener('keydown', event => { if (event.key === 'Enter' && (event.ctrlKey || event.metaKey)) { event.preventDefault(); $('#query-form').requestSubmit(); } });
document.addEventListener('keydown', event => { if (event.key.toLowerCase() === 'n' && !event.ctrlKey && !event.metaKey && event.altKey && !['INPUT','TEXTAREA'].includes(document.activeElement.tagName)) $('#new-query').click(); });
$('#query-form').addEventListener('submit', async event => {
  event.preventDefault(); const question = input.value.trim(); if (!agent || busy || !question) return;
  busy = true; $('#send').disabled = true; currentHistory = null; selection = null; tab('chat'); renderHistory();
  requestStarted=new Date().toISOString();requestKey='query-'+Date.now().toString(36)+'-'+Math.random().toString(36).slice(2,12);
  const key=requestKey;let queryError=null,rejectionStatus='uncertain',stopPolling=false;
  updateTaskCard($('#messages'),{id:key,agent:agent.name,question,status:'submitting',created:requestStarted,events:[],evidence:[]});
  clearTimeout(selectionPoll);taskSelectionVersion++;
  async function pollQuery(){
    if(stopPolling || requestKey!==key)return;
    await loadRequestHistory(true);
    if(!stopPolling && requestKey===key)queryTimer=setTimeout(pollQuery,5000);
  }
  queryTimer=setTimeout(pollQuery,5000);
  try {
    const response=await fetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message:question,requestId:key,retainPublicQuery:true})});
    const result=await response.json();if(!response.ok || !result.answer){if(['history-unavailable','history-admission-blocked','agent-busy'].includes(result.code))rejectionStatus='not-accepted';throw Error(result.error || 'No se pudo completar la consulta.');}
    const entry={key:result.executionId,at:new Date().toISOString(),started:requestStarted,question,answer:result.answer,executionId:result.executionId,status:'returned'};
    history=[entry,...history.filter(item=>item.executionId!==entry.executionId)].slice(0,1000);store('sessionStorage','herd.queries',history.filter(item=>typeof item.answer==='string').slice(0,20));
    currentHistory=entry.key;if(input.value.trim()===question)input.value='';renderConversation(entry);renderHistory();selection=entry.executionId;
  } catch(error) {
    queryError=error.message || 'No se pudo contactar con el agente. Revisa el historial antes de enviar de nuevo.';
    updateTaskCard($('#messages'),{id:key,agent:agent.name,question,status:rejectionStatus,created:requestStarted,finished:new Date().toISOString(),events:[],evidence:[]});
  } finally {
    stopPolling=true;clearTimeout(queryTimer);taskSelectionVersion++;await loadRequestHistory(true);busy=false;$('#send').disabled=false;requestKey=null;
    const completedView=$('#messages').dataset.taskId;
    const selected=history.find(entry=>entry.key===currentHistory);
    if(selected?.taskData?.status==='running')selectionPoll=setTimeout(()=>openRequest(selected,false),5000);
    await refresh();
    if(queryError && $('#messages').dataset.taskId===completedView)$('#messages').append(el('p',queryError,'error-message'));
  }

});
function svg(tag, attributes = {}) { const node = document.createElementNS('http://www.w3.org/2000/svg', tag); for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value); return node; }
function chart(samples) {
  const host = $('#throughput-chart'); host.replaceChildren(); for (const y of [10, 43, 76]) host.append(svg('line', {x1:0, x2:280, y1:y, y2:y, class:'grid-line'}));
  const values = samples.filter(s => s.status === 'completed' && Number.isFinite(s.outputTokens) && s.durationMilliseconds > 0).slice(-24).map(s => s.outputTokens / (s.durationMilliseconds / 1000));
  if (!values.length) { const text = svg('text', {x:140, y:47, 'text-anchor':'middle'}); text.textContent = 'Sin muestras de inferencia'; host.append(text); $('#chart-max').textContent = 'Sin datos'; return; }
  const max = Math.max(1, ...values); const points = values.map((value, i) => [values.length === 1 ? 140 : 4 + i * 272 / (values.length - 1), 76 - value / max * 64]);
  if (points.length > 1) { const path = points.map(p => p.join(',')).join(' '); host.append(svg('polygon', {points:`${points[0][0]},80 ${path} ${points.at(-1)[0]},80`, class:'spark-area'}), svg('polyline', {points:path, class:'spark-line'})); }
  for (const point of points) host.append(svg('circle', {cx:point[0], cy:point[1], r:2.5, class:'spark-point'})); $('#chart-max').textContent = 'Máx. ' + nf.format(Math.max(...values)) + ' tok/s';
}
function renderMetrics() {
  const completed = snapshot.samples.filter(s => s.status === 'completed');
  const known = (key) => completed.filter(s => Number.isFinite(s[key])); const sum = (rows, key) => rows.reduce((total, row) => total + row[key], 0);
  const inputs = known('inputTokens'), outputs = known('outputTokens'), totals = known('totalTokens'); const timed = outputs.filter(s => s.durationMilliseconds > 0); const latencies = completed.map(s => s.durationMilliseconds).filter(Number.isFinite).sort((a, b) => a - b); const middle = Math.floor(latencies.length / 2); const median = latencies.length ? (latencies.length % 2 ? latencies[middle] : (latencies[middle-1] + latencies[middle]) / 2) : null;
  $('#tokens').textContent = totals.length ? format(sum(totals, 'totalTokens')) : '—'; $('#token-detail').textContent = inputs.length || outputs.length ? `Entrada ${inputs.length ? format(sum(inputs,'inputTokens')) : '—'} · Salida ${outputs.length ? format(sum(outputs,'outputTokens')) : '—'}` : 'El modelo aún no ha comunicado uso';
  $('#throughput').textContent = timed.length ? format(sum(timed, 'outputTokens') / (sum(timed, 'durationMilliseconds') / 1000), true) : '—'; $('#latency').textContent = median === null ? '—' : format(median / 1000, true); $('#latency-detail').textContent = `${completed.length} inferencias · hasta 120 / 24 h`;
  $('#run-count').textContent = format(snapshot.runs.length); $('#runs-badge').textContent = snapshot.runs.length; const active = snapshot.runs.filter(r => !r.closed && new Date(r.deadline) > new Date()).length; $('#run-detail').textContent = active ? active + ' en curso · hasta 100 / 24 h' : 'Últimas 24 h · hasta 100';
  $('#model').textContent = snapshot.model; const statuses = {configured:'Perfil configurado', quarantined:'Inferencia en cuarentena', unavailable:'Circuito temporalmente abierto'}; $('#inference-state').textContent = statuses[snapshot.inferenceStatus] || 'Estado desconocido'; $('#queue').textContent = `Cola ${snapshot.admission.queued} · Activas ${snapshot.admission.active}/${snapshot.admission.concurrency}`;
  chart(snapshot.samples); renderRuns(); renderActivity();
}
function renderRuns() {
  const host = $('#runs'); host.replaceChildren(); if (!snapshot.runs.length) { const row = el('tr'); const td = el('td', 'Aún no hay ejecuciones registradas.'); td.colSpan = 6; row.append(td); host.append(row); return; }
  for (const run of snapshot.runs) { const row = el('tr', undefined, 'run-row' + (selection === run.id ? ' active' : '')); const first = el('td', time(run.started)); first.title = new Date(run.started).toLocaleString('es-ES'); const id = el('td'); const button = el('button', run.id.slice(0, 8), 'run-button'); button.setAttribute('aria-label', 'Inspeccionar ejecución ' + run.id.slice(0, 8)); button.addEventListener('click', () => selectRun(run.id, true)); id.append(button); const running = !run.closed && new Date(run.deadline) > new Date(); const state = el('td'); state.append(el('span', running ? 'En curso' : run.finished ? 'Cerrada' : run.closed ? 'Cerrada · sin tiempos' : 'Expirada', 'state-pill' + (running ? ' running' : ''))); row.append(first, id, state, el('td', format(run.tools)), el('td', run.actualTokens ? format(run.actualTokens) : '—'), el('td', run.finished ? duration(new Date(run.finished) - new Date(run.started)) : '—')); host.append(row); }
}
function selectRun(id, open) { selection = id; renderRuns(); renderActivity(); if (open && matchMedia('(max-width:1190px)').matches) showInspector(); }
$('#clear-selection').addEventListener('click', () => { selection = null; renderRuns(); renderActivity(); });
function renderActivity() {
  if (!snapshot) return;
  $('#clear-selection').hidden = !selection; $('#selection').hidden = !selection; $('#activity-title').textContent = selection ? 'Detalle de ejecución' : 'Actividad reciente';
  const chosenSamples = selection ? snapshot.samples.filter(s => s.executionId === selection) : snapshot.samples;
  if (selection) { const run = snapshot.runs.find(r => r.id === selection); const host = $('#selection'); host.replaceChildren(el('div', selection.slice(0, 12), 'mono')); const list = el('dl'); const fields = [['Inferencias', chosenSamples.length], ['Herramientas', run?.tools ?? '—'], ['Cola acumulada', duration(chosenSamples.reduce((a, s) => a + s.queueMilliseconds, 0))], ['Tiempo total', run?.finished ? duration(new Date(run.finished) - new Date(run.started)) : '—']]; for (const [key, value] of fields) { const item = el('div'); item.append(el('dt', key), el('dd', value)); list.append(item); } host.append(list); const trace = chosenSamples.find(s => s.traceId)?.traceId; if (trace) host.append(el('div', 'Trace ID: ' + trace, 'trace-id')); }
  const host = $('#activity'); host.replaceChildren(); const samplesByRun = new Map(); for (const sample of chosenSamples) { const own = samplesByRun.get(sample.executionId) || []; own.push(sample); samplesByRun.set(sample.executionId, own); }
  const events = snapshot.events.filter(e => !selection || e.execution === selection).slice(-18).reverse();
  if (!events.length) { host.append(el('p', selection ? 'Los eventos de esta ejecución no están en la ventana reciente.' : 'Las llamadas al modelo y las decisiones de herramientas aparecerán aquí.', 'empty-small')); return; }
  for (const event of events) {
    const failed = ['Denied','InvalidRequest','BudgetExceeded','ExecutionFailed','ApprovalRequired','VerificationFailed'].includes(event.decision); const row = el('div', undefined, 'event' + (failed ? ' denied' : '')); row.append(el('div', failed ? '!' : event.capability === 'inference' ? '↗' : event.capability === 'run' ? '◦' : '⌁', 'event-icon')); const body = el('div'); const heading = el('div', undefined, 'event-heading'); let title = event.capability === 'run' ? event.code === 'run-started' ? 'Ejecución iniciada' : 'Ejecución cerrada' : event.capability === 'inference' ? 'Inferencia del modelo' : event.capability; heading.append(el('span', title, 'event-title'), el('time', time(event.timestamp, true))); body.append(heading); let detail = event.code; if (event.capability === 'inference' && event.code === 'response-completed') { const samples = samplesByRun.get(event.execution) || []; const sample = samples.pop(); if (sample) detail = `${duration(sample.durationMilliseconds)} · Entrada ${format(sample.inputTokens)} / salida ${format(sample.outputTokens)} tok · Cola ${duration(sample.queueMilliseconds)}`; } else if (event.decision === 'Executed' && event.code === 'adapter-completed') detail = 'Lectura completada · ' + (Number.isFinite(event.durationMilliseconds) ? duration(event.durationMilliseconds) + ' · ' : '') + 'Política autorizada'; else if (event.decision === 'Denied') detail = 'Acceso denegado · ' + event.code; body.append(el('div', detail, 'event-meta')); row.append(body); host.append(row);
  }
}
function renderCapabilities() {
  for (const capability of agent.capabilities) { const item = el('div', undefined, 'capability'); const body = el('div'); body.append(el('code', capability), el('small', 'Solicitada en el manifiesto · Se autoriza en cada llamada')); item.append(el('span', '⌁', 'capability-symbol'), body); $('#capabilities').append(item); }
  for (const [label, value] of [['Duración máxima',agent.budgets.maxRunSeconds + ' s'],['Tope de tokens de salida',agent.budgets.maxOutputTokens ?? 'Sin tope de Herd'],['Llamadas a herramientas',agent.budgets.maxToolCalls],['Iteraciones máximas',agent.budgets.maxIterations],['Ejecuciones por hora',agent.budgets.maxRunsPerHour],['Reintentos',agent.budgets.maxRetries]]) { const item = el('div'); item.append(el('dt', label), el('dd', String(value))); $('#budgets').append(item); }
}
async function refresh() {
  if (refreshing || !agent) return; refreshing = true; clearTimeout(pollTimer);
  try { const response = await fetch('/api/telemetry', {cache:'no-store'}); if (!response.ok) throw Error(); snapshot = await response.json(); $('#telemetry-note').hidden = true; $('#status').classList.remove('offline'); $('#status').textContent = snapshot.admission.ownQueued ? 'En cola' : busy || snapshot.admission.ownRunning ? 'En ejecución' : 'Conectado'; $('#live-label').textContent = 'EN VIVO'; $('#live-label').classList.add('live'); $('#updated').textContent = 'Actualizado ' + time(snapshot.generatedAt, true); renderMetrics(); }
  catch { $('#telemetry-note').hidden = false; $('#telemetry-note').textContent = 'Telemetría temporalmente no disponible. ' + (snapshot ? 'Se conservan los últimos datos recibidos.' : 'Las métricas aparecerán cuando el gateway esté disponible.'); $('#status').classList.add('offline'); $('#status').textContent = 'Sin telemetría'; $('#live-label').textContent = 'SIN ACTUALIZAR'; $('#live-label').classList.remove('live'); }
  finally { refreshing = false; pollTimer = setTimeout(() => { if (!document.hidden) refresh(); else pollTimer = setTimeout(refresh, 15000); }, 10000); }
}
async function initialize() {
  try { const response = await fetch('/api/agent'); if (!response.ok) throw Error(); agent = await response.json(); try { const roster = await fetch('/api/roster'); if (roster.ok) renderRoster(await roster.json()); } catch {} const info = roleInfo(agent.name); $('#edit-agent').href = `http://${location.hostname}:17640/?agent=${encodeURIComponent(agent.name)}`; document.title = `${info.name} · Herd`; $('#name').textContent = info.name; $('#breadcrumb-name').textContent = info.name; $('#purpose').textContent = info.purpose; $('#emblem').textContent = info.mark; $(`[data-agent="${agent.name}"]`)?.setAttribute('aria-current', 'page'); for (const node of agent.nodes) $('#scope').append(el('span', node)); history = readStorage('sessionStorage', 'herd.queries', []); if (!Array.isArray(history)) history = []; history = history.filter(e => e && typeof e.key === 'string' && typeof e.question === 'string' && typeof e.answer === 'string' && e.question.length <= 4096 && e.answer.length <= 65536).slice(0,20); renderHistory(); renderEmpty(); renderCapabilities(); await loadRequestHistory(); await refresh(); }
  catch { $('#status').textContent = 'No disponible'; $('#status').classList.add('offline'); $('#purpose').textContent = 'No se pudo cargar el agente. Recarga la página para volver a intentarlo.'; $('#send').disabled = true; }
}
document.addEventListener('visibilitychange', () => { if (!document.hidden && agent) refresh(); });
initialize();

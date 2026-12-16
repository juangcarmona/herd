const el = (tag, text, cls) => {const node = document.createElement(tag); if (text !== undefined) node.textContent = text; if (cls) node.className = cls; return node;};
// Deliberately render a small Markdown subset through text nodes; model HTML is never executable.
function inline(host, text) {
  const pattern = /(\*\*([^*\n]+)\*\*|`([^`\n]+)`)/g; let end = 0;
  for (const match of text.matchAll(pattern)) { host.append(document.createTextNode(text.slice(end, match.index))); host.append(el(match[2] ? 'strong' : 'code', match[2] || match[3])); end = match.index + match[0].length; }
  host.append(document.createTextNode(text.slice(end)));
}
export function markdown(text) {
  const root = el('div'); const lines = String(text).split('\n');
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i]; if (!line.trim()) continue;
    if (/^\s*```/.test(line)) { const code = []; while (++i < lines.length && !/^\s*```/.test(lines[i])) code.push(lines[i]); const pre = el('pre'); pre.append(el('code', code.join('\n'))); root.append(pre); continue; }
    if (line.includes('|') && i + 1 < lines.length && /^\s*\|?\s*:?-{3,}/.test(lines[i+1])) { const wrapper = el('div', undefined, 'table-scroll'); const table = el('table'); const header = el('thead'); const headers = line.replace(/^\s*\||\|\s*$/g, '').split('|'); wrapper.tabIndex = 0; wrapper.setAttribute('role', 'region'); wrapper.setAttribute('aria-label', headers.map(cell => cell.trim()).join(', '));
      wrapper.addEventListener('keydown', event => {
        if (event.target !== wrapper || !['ArrowLeft','ArrowRight'].includes(event.key)) return;
        event.preventDefault();
        wrapper.scrollLeft += (event.key === 'ArrowRight' ? 1 : -1) * Math.max(40, wrapper.clientWidth / 2);
      });
      const tr = el('tr'); for (const cell of headers) { const th = el('th'); th.scope = 'col'; inline(th, cell.trim()); tr.append(th); } header.append(tr); table.append(header); const body = el('tbody'); i++; while (i + 1 < lines.length && lines[i+1].includes('|') && lines[i+1].trim()) { const row = el('tr'); for (const cell of lines[++i].replace(/^\s*\||\|\s*$/g, '').split('|')) { const td = el('td'); inline(td, cell.trim()); row.append(td); } body.append(row); } table.append(body); wrapper.append(table); root.append(wrapper); continue; }
    const heading = line.match(/^#{1,6}\s+(.+)/); if (heading) { const node = el('h3'); inline(node, heading[1]); root.append(node); continue; }
    const bullet = line.match(/^\s*(?:[-*]|\d+\.)\s+(.+)/); if (bullet) { let list = root.lastElementChild; const ordered = /^\s*\d+\./.test(line); if (!list || list.tagName !== (ordered ? 'OL' : 'UL')) { list = el(ordered ? 'ol' : 'ul'); root.append(list); } const item = el('li'); inline(item, bullet[1]); list.append(item); continue; }
    const p = el('p'); inline(p, line); root.append(p);
  }
  return root;
}

const active = new Set(['submitting', 'running', 'accepted', 'waiting-child']);
const labels = {submitting:'Submitting request', running:'In progress', accepted:'Accepted', 'waiting-child':'Waiting for specialist', returned:'Response ready',
  completed:'Execution complete', 'insufficient-evidence':'Partial result', failed:'Failed', cancelled:'Cancelled', uncertain:'Uncertain', expired:'Expired', 'not-accepted':'Not accepted'};
function date(value) {const parsed = new Date(value); return value && Number.isFinite(parsed.getTime()) ? parsed.toLocaleString() : 'Unknown';}
function measurement(value) {return Number.isFinite(value) ? String(value) : 'Unknown';}
export function updateRequestList(host, entries, selectedId, className, select) {
  const previous = new Map([...host.children].filter(e => e.dataset.requestId).map(e => [e.dataset.requestId,e]));
  const keep = new Set(); let position=host.firstElementChild;
  for (const entry of entries) {
    const key=(entry.kind || 'individual')+':'+entry.id;
    const button=previous.get(key) || el('button',undefined,className);button.type='button';button.dataset.requestId=key;
    button.dataset.requestKind=entry.kind || 'individual';
    const signature=JSON.stringify([entry.question,entry.agent,entry.status,entry.created]);
    if(button.dataset.signature!==signature){button.replaceChildren(el('strong',entry.question || 'Request '+entry.id),
      el('small',`${entry.kind === 'investigation' ? 'Network investigation' : 'Independent query'} · ${entry.agent} · ${labels[entry.status] || entry.status || 'Legacy response'} · ${date(entry.created)}`));button.dataset.signature=signature;}
    if(entry.id===selectedId)button.setAttribute('aria-current','true');else button.removeAttribute('aria-current');
    button.onclick=()=>select(entry);keep.add(button);
    if(button===position)position=position.nextElementSibling;else host.insertBefore(button,position);
  }
  for(const child of [...host.children])if(!keep.has(child))child.remove();
}
function timing(task) {
  const end = task.finished ? new Date(task.finished).getTime() : Date.now();
  const seconds = task.created ? Math.max(0,Math.floor((end-new Date(task.created).getTime())/1000)) : NaN;
  return `Created ${date(task.created)}${Number.isFinite(seconds) ? ` · ${seconds} s ${task.finished ? 'to recorded termination' : 'elapsed'}` : ''}`;
}

export function agentTask(task) {
  return {id:task.id, agent:task.agent, question:task.question, status:task.status, created:task.created,
    finished:task.finished, deadline:task.deadline, answer:task.answer, events:task.activity || [], usage:task.usage, evidence:[]};
}
export function investigationTask(conversation) {
  const messages = conversation.messages || [];
  const last = kind => messages.filter(message => message.kind === kind).at(-1);
  const participants=messages.map(message=>message.sender).filter(name=>name!=='gateway' && name!=='operator');
  const handoffs=participants.filter((name,index)=>index===0 || name!==participants[index-1]);
  const agents=handoffs.map(name=>name.charAt(0).toUpperCase()+name.slice(1)).join(' → ') || 'Hawk';
  return {id:conversation.id, agent:agents, status:conversation.status, code:conversation.code,
    question:last('question')?.text, created:conversation.created, deadline:conversation.deadline,
    finished:last('terminal')?.timestamp, answer:last('answer')?.text || last('limitation')?.text,
    detail:last('answer-detail')?.text, events:messages.filter(m => !['question','answer','answer-detail','limitation'].includes(m.kind))
      .map(m => ({agent:m.sender, kind:m.kind, text:m.text, timestamp:m.timestamp})),
    evidence:messages.flatMap(m => (m.evidence || []).map(e => ({...e,agent:m.sender}))), usage:conversation.usage};
}

// Reconcile only the public view. Refresh never submits another model or tool request.
export function updateTaskCard(host, task) {
  const signature = JSON.stringify(task);
  if (host.taskSignature === signature) {const clock=host.querySelector('.task-timing');if(clock)clock.textContent=timing(task);return;}
  const same = host.dataset.taskId === task.id && host.dataset.taskStatus === task.status;
  const opened = new Map([...host.querySelectorAll('details[data-section]')].map(e => [e.dataset.section,e.open]));
  const focus = host.contains(document.activeElement) ? document.activeElement.closest('details')?.dataset.section : null;
  host.taskSignature = signature; host.dataset.taskId = task.id; host.dataset.taskStatus = task.status;
  const article = el('article',undefined,'task-card'); article.dataset.status = task.status;
  const question = el('section',undefined,'message user'); question.dataset.kind='question'; question.append(el('small',task.agent,'task-agent'),el('h3',task.question || 'Question unavailable','message-content'));
  const activity = el('section',undefined,'task-current'); activity.setAttribute('role','status');
  const status = task.code === 'unsupported-question' ? 'Outside supported scope' : task.code === 'clarification-needed' ? 'Needs clarification'
    : task.code === 'model-output-limit' ? 'Output limit reached' : labels[task.status] || task.status;
  activity.append(el('strong',status,'task-status'));
  const latest = task.events?.at(-1);
  activity.append(el('p',latest ? `${latest.agent} · ${latest.text}` : active.has(task.status) ? 'Waiting for the first recorded event.' : 'No activity details were retained.','task-latest'));
  activity.append(el('small',timing(task),'task-timing'));
  if (latest) activity.append(el('small',`Last recorded event: ${date(latest.timestamp)}`));
  article.append(question,activity);
  if (task.answer) {
    const result = el('section',undefined,'message assistant'); result.dataset.kind='answer'; result.append(el('h3',task.status === 'insufficient-evidence' ? 'Available result' : 'Response'));
    const content = el('div',undefined,'message-content'); const summary=el('div',undefined,'conversation-text'); summary.append(markdown(task.answer));content.append(summary);
    if (task.detail) content.append(markdown(task.detail)); result.append(content); article.append(result);
  } else if (!active.has(task.status)) article.append(el('p','No response was retained. Check the recorded activity before deciding whether to submit a new request.','task-no-result'));
  function disclosure(key,label) {
    const details = el('details'); details.dataset.section=key;
    details.open = same && opened.has(key) ? opened.get(key) : key === 'activity' && active.has(task.status);
    details.append(el('summary',label)); article.append(details); return details;
  }
  const detail = disclosure('activity','Activity and evidence'); detail.dataset.investigationProgress='true';
  const events = el('ol',undefined,'task-events');
  for (const event of task.events || []) {
    const row = el('li',undefined,'conversation-message'); row.dataset.kind=event.kind;row.dataset.sender=event.agent;
    row.append(el('strong',event.agent),el('time',date(event.timestamp)),el('p',event.text));events.append(row);
  }
  detail.append(events);
  if (!task.evidence?.length) detail.append(el('p','No structured evidence references were retained. Data freshness is not inferred from task completion.','task-note'));
  for (const evidence of task.evidence || []) {
    const wrapper=el('div');wrapper.dataset.sender=evidence.agent || task.agent;const box = el('section',undefined,'task-evidence conversation-evidence');box.append(el('strong',`${evidence.classification || 'Unclassified'} · ${evidence.source}`),el('p',evidence.summary),
      el('small',`${evidence.node} / ${evidence.resource} · Observed ${date(evidence.timestamp)} · Freshness ${evidence.freshnessSeconds == null ? 'Unknown' : evidence.freshnessSeconds+' s'}`));wrapper.append(box);detail.append(wrapper);
  }
  const usage = disclosure('usage','Usage'); const list=el('dl',undefined,'task-usage');
  for (const [label,value] of [['Model requests',task.usage?.modelCalls],['Tool attempts',task.usage?.toolCalls],['Actual tokens',task.usage?.actualTokens],
    ...(task.usage?.reservedTokens === undefined ? [] : [['Reserved tokens',task.usage.reservedTokens]])]) {
    const pair=el('div');pair.append(el('dt',label),el('dd',measurement(value)));list.append(pair);
  }
  usage.append(list,el('p','Reservations are estimates, not measured consumption or output limits. A returned response does not by itself verify that the question was answered.','task-note'));
  host.replaceChildren(article);
  if (focus) host.querySelector(`details[data-section="${focus}"] summary`)?.focus({preventScroll:true});
}

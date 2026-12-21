import {agentAvatar} from '/agent-icons.js';

const make = (tag, text, cls) => {const node=document.createElement(tag);if(text!==undefined)node.textContent=text;if(cls)node.className=cls;return node;};
const states = {queued:'Waiting for model',streaming:'Receiving response',tool:'Tool cycle returned',returned:'Response returned',interrupted:'Interrupted · incomplete',incomplete:'Incomplete response',failed:'Model unavailable',unavailable:'Model unavailable'};

export function renderLiveTimeline(host, detail, presentations, following) {
  if (!detail.cycles?.length) return;
  host.classList.add('live-timeline');
  const order=[];
  for (const message of detail.thread.messages) {
    const node=[...host.children].find(n=>n.dataset.messageId===message.id);
    if(node) order.push({node,at:message.at,key:message.id});
  }
  const retained = new Set(detail.cycles.map(c=>c.id));
  host.querySelectorAll('[data-cycle-id]').forEach(n=>{if(!retained.has(n.dataset.cycleId))n.remove();});
  for(const cycle of detail.cycles) {
    let node=[...host.children].find(n=>n.dataset.cycleId===cycle.id);
    const turn=detail.turns.find(t=>t.id===cycle.turnId);
    const completeAnswer=detail.thread.messages.some(m=>m.kind==='answer'&&m.turnId===cycle.turnId);
    const siblings=detail.cycles.filter(c=>c.turnId===cycle.turnId);
    const number=siblings.findIndex(c=>c.id===cycle.id)+1;
    const later=siblings.some(c=>c.started>cycle.started);
    const active=['queued','streaming'].includes(cycle.state)&&turn?.status==='running';
    if(!node) {
      node=make('article',undefined,'model-cycle');node.dataset.cycleId=cycle.id;node.dataset.turnId=cycle.turnId;
      const persona=presentations.get(cycle.agent);
      const header=make('div',undefined,'cycle-author');
      header.append(agentAvatar(persona?.displayName||cycle.agent,'',persona?.species||cycle.agent),make('strong',persona?.displayName||cycle.agent),make('span','','cycle-state'));
      const details=make('details');details.append(make('summary'),make('ul',undefined,'cycle-activity'));
      const label=make('small',undefined,'cycle-text-label');
      const text=make('p',undefined,'cycle-text');text.setAttribute('aria-live','off');
      node.append(header,details,label,text); host.append(node);
    }
    node.dataset.state=active?cycle.state:cycle.state==='streaming'?'interrupted':cycle.state;
    node.querySelector('.cycle-state').textContent=states[node.dataset.state]||node.dataset.state;
    const details=node.querySelector('details');
    if(node.dataset.active!==String(active)) {details.open=active;node.dataset.active=String(active);}
    const next=siblings.filter(c=>c.started>cycle.started).sort((a,b)=>a.started.localeCompare(b.started))[0];
    const activity=(detail.activity||[]).filter(a=>a.agent===cycle.agent&&a.kind!=='inference'&&a.timestamp>=cycle.started&&(!next||a.timestamp<next.started));
    const elapsed=Math.max(0,(new Date(cycle.updated)-new Date(cycle.started))/1000);
    details.querySelector('summary').textContent=`Cycle ${number} · ${states[node.dataset.state]||node.dataset.state} · ${activity.length} source events · ${elapsed.toFixed(1)} s`;
    const steps=details.querySelector('ul');const signature=JSON.stringify(activity);
    if(steps.dataset.signature!==signature) {
      steps.dataset.signature=signature;
      steps.replaceChildren(...activity.map(a=>make('li',a.kind+' · '+a.text)));
      if(!activity.length)steps.append(make('li',active?'Waiting for the next observed update.':'No source event recorded in this cycle.'));
    }
    const hide=!cycle.text||completeAnswer&&!later&&cycle.finishReason!=='tool_calls';
    const text=node.querySelector('.cycle-text');const label=node.querySelector('.cycle-text-label');
    text.hidden=label.hidden=hide;
    if(text.textContent!==cycle.text)text.textContent=cycle.text;
    label.textContent=cycle.truncated?'Partial preview · full completed answer is retained separately':active?'Response · arriving live':cycle.finishReason==='tool_calls'||later?'Interim response':cycle.state==='returned'?'Response · awaiting turn completion':'Incomplete response';
    order.push({node,at:cycle.started,key:cycle.id});
  }
  order.sort((a,b)=>a.at.localeCompare(b.at)||a.key.localeCompare(b.key));
  for(let i=0;i<order.length;i++) if(host.children[i]!==order[i].node)host.insertBefore(order[i].node,host.children[i]||null);
  for (let i=0;i<order.length;i++) {
    const node=order[i].node, previous=order[i-1]?.node;
    node.classList.toggle('cycle-answer',node.dataset.kind==='answer'&&Boolean(previous?.dataset.cycleId)&&previous.dataset.turnId===node.dataset.turnId);
  }
  if(following)window.scrollTo(0,document.documentElement.scrollHeight);
}

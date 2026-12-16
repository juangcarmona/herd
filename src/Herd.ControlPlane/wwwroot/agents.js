import {agentAvatar} from '/agent-icons.js';

const $ = id => document.getElementById(id);
const el = (tag, text, cls) => {const node = document.createElement(tag); if (text !== undefined) node.textContent = text; if (cls) node.className = cls; return node;};
const roles = {
  owl:'Conversation and specialist coordination', suricata:'Host health and resources',
  hawk:'Network inventory and topology', spider:'Routes and connectivity',
  shepherd:'Household sources and sensors', cricket:'Conference opportunities', dolphin:'Source-linked newsletters',
};
async function read(path) {
  const response = await fetch(path, {cache:'no-store'});
  if (!response.ok) throw Error(`Agent information is unavailable (${response.status}). Open Agents again to retry.`);
  return response.json();
}

export function mountAgents({startChat}) {
  let selection = 0;
  function link(label, params) {
    const anchor = el('a', label); anchor.href = '#'+new URLSearchParams(params);
    return anchor;
  }
  function fieldList(values) {
    const list = el('dl', undefined, 'definition-values');
    for (const [label, value] of values) {
      const row = el('div'); row.append(el('dt',label),el('dd',value)); list.append(row);
    }
    return list;
  }
  function metricDetails(name, host) {
    const details = el('details'); details.append(el('summary','Recent execution and usage'));
    let loading = false;
    details.addEventListener('toggle', async () => {
      if (!details.open || loading) return;
      loading = true;
      const content = el('div'); content.setAttribute('role','status'); content.textContent = 'Loading recorded metrics…'; details.append(content);
      try {
        const data = await read('/operator/agents/'+encodeURIComponent(name)+'/telemetry');
        const total = data.samples.reduce((sum, item) => Number.isFinite(item.totalTokens) ? sum + item.totalTokens : sum, 0);
        const measured = data.samples.filter(item => Number.isFinite(item.totalTokens)).length;
        const completed = data.samples.filter(sample => sample.status === 'completed');
        const durations = completed.map(sample => sample.durationMilliseconds).filter(Number.isFinite).sort((a,b) => a-b);
        const timed = completed.filter(sample => Number.isFinite(sample.outputTokens) && sample.durationMilliseconds > 0);
        const seconds = timed.reduce((sum,sample) => sum + sample.durationMilliseconds / 1000,0);
        const middle = Math.floor(durations.length/2);
        const median = durations.length ? (durations[middle] + durations[Math.floor((durations.length-1)/2)]) / 2 : null;
        content.replaceChildren(fieldList([
          ['Model',data.model],['Inference',data.inferenceStatus],['Recorded runs',String(data.runs.length)],
          ['Measured tokens',measured ? String(total) : 'Unknown'],
          ['Effective throughput',seconds ? (timed.reduce((sum,sample) => sum + sample.outputTokens,0)/seconds).toFixed(1)+' tokens/s' : 'Unknown'],
          ['Median model latency',median === null ? 'Unknown' : (median/1000).toFixed(2)+' s'],
        ]));
        content.append(el('p',`Retained ${data.windowHours}-hour window. A closed run does not certify a successful result.`, 'muted'));
        const list = el('ol', undefined, 'execution-list');
        for (const run of data.runs.slice(-20).reverse()) {
          const row = el('li'), runDetail = el('details');
          runDetail.append(el('summary',`${run.id.slice(0,12)} · ${new Date(run.started).toLocaleString()} · ${run.closed ? 'Closed' : 'Open'}`));
          runDetail.append(fieldList([['Tool calls',String(run.tools)],['Measured tokens',Number.isFinite(run.actualTokens) ? String(run.actualTokens) : 'Unknown'],
            ['Duration',run.finished ? ((new Date(run.finished)-new Date(run.started))/1000).toFixed(1)+' s' : 'Unknown']]));
          for (const event of data.events.filter(event => event.execution === run.id))
            runDetail.append(el('p',`${event.capability} · ${event.decision} · ${event.code} · ${new Date(event.timestamp).toLocaleString()}`,'muted'));
          row.append(runDetail);
          list.append(row);
        }
        content.append(list);
      } catch (error) {content.textContent = error.message; loading = false;}
    });
    host.append(details);
  }
  async function show(name) {
    const version = ++selection;
    $('agents-state').textContent = 'Loading agents…';
    $('agent-directory').replaceChildren();
    $('agent-detail').hidden = true;
    try {
      const catalog = await read('/operator/catalog');
      if (version !== selection) return;
      for (const agent of catalog.agents) {
        const card = el('article',undefined,'agent-card');
        const heading = el('div', undefined, 'agent-card-heading');
        heading.append(agentAvatar(agent.persona.displayName,'',agent.persona.species),link(agent.persona.displayName,{view:'agents',agent:agent.name}));
        card.append(heading,el('small',agent.name,'muted'));
        card.append(el('p',agent.persona.profileId ? `${agent.persona.profileId} · v${agent.persona.profileVersion}` : roles[agent.name] || 'Custom specialist','muted'));
        card.append(el('small',agent.archived ? 'Archived' : agent.pending ? 'Restart pending' : agent.draft ? 'Draft changes' : agent.running ? 'Deployed' : 'Not activated'));
        if (agent.name === name) card.setAttribute('aria-current','true');
        $('agent-directory').append(card);
      }
      $('agents-state').textContent = catalog.agents.length ? '' : 'No agents are configured.';
      if (!name) return;
      const deployment = catalog.agents.find(agent => agent.name === name);
      if (!deployment) throw Error('This agent is not in the current catalog.');
      const agent = await read('/operator/agents/'+encodeURIComponent(name));
      if (version !== selection) return;
      const definition = JSON.parse(agent.document.manifest);
      const host = $('agent-detail'), heading = el('div', undefined, 'agent-detail-heading');
      const description = el('div'); description.append(el('h2',agent.persona.displayName),el('p',roles[name] || 'Operator-defined specialist','muted'));
      heading.append(agentAvatar(agent.persona.displayName,'',agent.persona.species),description); host.replaceChildren(heading);
      const actions = el('div',undefined,'agent-actions');
      const talk = el('button','Talk to '+agent.persona.displayName); talk.type = 'button'; talk.disabled = !deployment.running;
      talk.onclick = () => startChat(name);
      actions.append(talk,link('Edit definition',{view:'agents',agent:name,edit:'1'})); host.append(actions);
      host.append(fieldList([['Stable ID',name],['Species',agent.persona.species],['Profile',agent.persona.profileId ? `${agent.persona.profileId} · v${agent.persona.profileVersion}` : 'Custom'],['Personality',agent.persona.personality || 'Species default'],['Nodes',definition.nodes.join(', ')],['Requested capabilities',definition.requestedCapabilities.join(', ')]]));
      const access = el('details'); access.append(el('summary','Permissions and limits'));
      access.append(el('p','Capabilities are requested by the definition. Independent policy grants each operation.','muted'));
      access.append(fieldList(agent.grants.map(grant => [grant.capability,grant.node+' / '+grant.resource])));
      if (!agent.grants.length) access.append(el('p','No source grants are configured.'));
      access.append(fieldList([['Maximum duration',definition.budgets.maxRunSeconds+' s'],['Tool calls',String(definition.budgets.maxToolCalls)],['Iterations',String(definition.budgets.maxIterations)]]));
      host.append(access);
      if (deployment.running) metricDetails(name,host);
      host.hidden = false;
    } catch (error) {if (version === selection) {$('agents-state').textContent = error.message; $('agent-detail').hidden = true;}}
  }
  return {show};
}

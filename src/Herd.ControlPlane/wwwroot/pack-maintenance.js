let signature = '';
export function renderMaintenance(root, detail, action, api) {
  const proposals = detail.maintenance || [];
  const busy = detail.turns.some(turn => ['queued', 'running', 'waiting-user', 'waiting-specialist'].includes(turn.status));
  const next = JSON.stringify([detail.thread.id, proposals, busy]);
  if (next === signature) return;
  signature = next; root.replaceChildren();
  for (const proposal of proposals.slice(-6)) {
    const card = document.createElement('section'); card.className = 'question';
    const heading = document.createElement('h2'); heading.textContent = 'Castor · Bastion maintenance';
    const scope = document.createElement('p');
    scope.textContent = 'Only approved expired temporary caches. Docker images, volumes, repositories and service data are excluded. Root-disk pressure may remain.';
    const state = document.createElement('p'); state.textContent = proposal.status === 'pending'
      ? 'Nothing has run. Confirm this operation before ' + new Date(proposal.expiresAt).toLocaleTimeString() + '.'
      : 'Request: ' + proposal.status + '. Execution results appear in this conversation.';
    card.append(heading, scope, state);
    if (proposal.status === 'pending') {
      for (const [confirmed, label] of [[true, 'Confirm cleanup on Bastion'], [false, 'Cancel cleanup']]) {
        const button = document.createElement('button'); button.type = 'button'; button.textContent = label;
        button.disabled = confirmed && busy;
        button.onclick = () => action(async () => {
          button.disabled = true;
          try { await api('/threads/' + detail.thread.id + '/maintenance/' + proposal.id, {confirmed}); }
          finally { signature = ''; button.disabled = false; }
        });
        card.append(button);
      }
    }
    root.append(card);
  }
}

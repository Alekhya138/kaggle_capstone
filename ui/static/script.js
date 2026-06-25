let selectedAction = null;

const actionCards = document.querySelectorAll('.action-card');
const messageInput = document.getElementById('messageInput');
const sendBtn = document.getElementById('sendBtn');
const selectedActionEl = document.getElementById('selectedAction');
const responseArea = document.getElementById('responseArea');
const llmBadge = document.getElementById('llmBadge');

async function checkLlmStatus() {
  try {
    const res = await fetch('/api/status');
    const data = await res.json();
    if (data.llm_available) {
      llmBadge.textContent = 'AI: Gemini active';
      llmBadge.classList.remove('fallback');
    } else {
      llmBadge.textContent = 'AI: rule-based fallback mode';
      llmBadge.classList.add('fallback');
    }
  } catch (err) {
    llmBadge.textContent = 'AI: status unknown';
    llmBadge.classList.add('fallback');
  }
}
checkLlmStatus();

const ACTION_LABELS = {
  ask: 'Ask a question',
  content: 'Get a post idea',
  insight: "Today's insight",
  offer: 'Suggest an offer',
};

const ACTION_PLACEHOLDERS = {
  ask: "e.g. What's today's menu? / Are you open Sunday?",
  content: "e.g. Pesarattu / weekend thali",
  insight: "(no input needed - press Send)",
  offer: "(no input needed - press Send)",
};

actionCards.forEach(card => {
  card.addEventListener('click', () => {
    actionCards.forEach(c => c.classList.remove('selected'));
    card.classList.add('selected');
    selectedAction = card.dataset.action;
    selectedActionEl.textContent = `Quick action: ${ACTION_LABELS[selectedAction]}`;
    messageInput.placeholder = ACTION_PLACEHOLDERS[selectedAction];
    if (selectedAction === 'insight' || selectedAction === 'offer') {
      messageInput.value = '';
    }
    messageInput.focus();
  });
});

function escapeHtml(str) {
  const div = document.createElement('div');
  div.textContent = str;
  return div.innerHTML;
}

function renderTicket(result) {
  const empty = responseArea.querySelector('.empty-state');
  if (empty) empty.remove();

  const ticket = document.createElement('div');
  ticket.className = 'ticket';

  const trailChips = (result.reasoning_trail || [])
    .map(step => `<span class="trail-chip">${escapeHtml(step)}</span>`)
    .join('<span class="trail-arrow">→</span>');

  const usedLlm = (result.reasoning_trail || []).some(s => s.includes('LLM (Gemini)'));
  const methodNote = result.classification_method === 'llm' || usedLlm
    ? '<span class="method-pill llm">LLM-powered</span>'
    : '<span class="method-pill rule">rule-based</span>';

  ticket.innerHTML = `
    <div class="ticket-head">
      <span>${escapeHtml(result.agent || 'Tiffin Mitra')} ${methodNote}</span>
      <span>${new Date().toLocaleTimeString()}</span>
    </div>
    <div class="ticket-body">${escapeHtml(result.answer || '')}</div>
    <div class="ticket-trail">${trailChips}</div>
  `;

  responseArea.prepend(ticket);
}

function renderError(message) {
  const empty = responseArea.querySelector('.empty-state');
  if (empty) empty.remove();

  const ticket = document.createElement('div');
  ticket.className = 'ticket error-ticket';
  ticket.innerHTML = `
    <div class="ticket-head"><span>Tiffin Mitra</span></div>
    <div class="ticket-body">${escapeHtml(message)}</div>
  `;
  responseArea.prepend(ticket);
}

async function sendMessage() {
  const message = messageInput.value;
  if (!message.trim() && selectedAction !== 'insight' && selectedAction !== 'offer') {
    renderError('Please type something first, or pick "Today\'s insight" / "Suggest an offer".');
    return;
  }

  sendBtn.disabled = true;
  sendBtn.textContent = '...';

  try {
    const res = await fetch('/api/handle', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message: message, action: selectedAction }),
    });
    const data = await res.json();
    if (res.ok) {
      renderTicket(data);
      messageInput.value = '';
    } else {
      renderError(data.error || 'Something went wrong.');
    }
  } catch (err) {
    renderError('Could not reach Tiffin Mitra. Is the server running?');
  } finally {
    sendBtn.disabled = false;
    sendBtn.textContent = 'Send';
  }
}

sendBtn.addEventListener('click', sendMessage);
messageInput.addEventListener('keydown', (e) => {
  if (e.key === 'Enter') sendMessage();
});

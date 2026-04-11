// IstruttorIA — Frontend Logic

document.addEventListener('DOMContentLoaded', init);

function init() {
  // Check if this is a /pratica/{id} URL — auto-load results
  const match = window.location.pathname.match(/^\/pratica\/([a-f0-9]+)$/);
  if (match) {
    loadPratica(match[1]);
    return;
  }
  loadTestCases();
  setupUpload();
}

async function loadPratica(praticaId) {
  document.getElementById('input-panel').style.display = 'none';
  showProcessing();
  try {
    const res = await fetch(`/api/pratica/${praticaId}`);
    if (!res.ok) throw new Error('Pratica non trovata');
    const data = await res.json();
    showResults(data);
  } catch (e) {
    alert('Errore: ' + e.message);
    window.location.href = '/';
  }
}

// --- Test Cases ---

async function loadTestCases() {
  const container = document.getElementById('test-cases');
  try {
    const res = await fetch('/api/test-cases');
    const data = await res.json();
    if (!data.cases || data.cases.length === 0) {
      container.innerHTML = '<p class="loading">Nessun caso di test disponibile.</p>';
      return;
    }
    container.innerHTML = '';
    data.cases.forEach(tc => {
      const btn = document.createElement('button');
      btn.className = 'test-case-btn';
      btn.innerHTML = `
        <div class="tc-name">${tc.name}</div>
        <div class="tc-desc">${tc.description || ''}</div>
        <div class="tc-files">${tc.file_count} documenti</div>
      `;
      btn.onclick = () => processTestCase(tc.id);
      container.appendChild(btn);
    });
  } catch (e) {
    container.innerHTML = '<p class="loading">Errore nel caricamento dei casi di test.</p>';
  }
}

// --- Upload ---

function setupUpload() {
  const zone = document.getElementById('upload-zone');
  const input = document.getElementById('file-input');
  const btn = document.getElementById('process-upload-btn');
  let selectedFiles = [];

  zone.addEventListener('dragover', e => {
    e.preventDefault();
    zone.classList.add('dragover');
  });

  zone.addEventListener('dragleave', () => {
    zone.classList.remove('dragover');
  });

  zone.addEventListener('drop', e => {
    e.preventDefault();
    zone.classList.remove('dragover');
    selectedFiles = [...e.dataTransfer.files];
    showFileList(selectedFiles);
  });

  input.addEventListener('change', () => {
    selectedFiles = [...input.files];
    showFileList(selectedFiles);
  });

  btn.onclick = () => processUpload(selectedFiles);

  function showFileList(files) {
    const list = document.getElementById('file-list');
    list.innerHTML = files.map(f => `<span class="file-tag">${f.name}</span>`).join('');
    btn.style.display = files.length > 0 ? 'inline-block' : 'none';
  }
}

// --- Processing ---

async function processTestCase(caseId) {
  showProcessing();
  try {
    const res = await fetch(`/api/process-test-case/${caseId}`, { method: 'POST' });
    if (!res.ok) throw new Error(await res.text());
    const data = await res.json();
    showResults(data);
  } catch (e) {
    alert('Errore: ' + e.message);
    resetUI();
  }
}

async function processUpload(files) {
  if (!files.length) return;
  showProcessing();
  const formData = new FormData();
  files.forEach(f => formData.append('files', f));
  try {
    const res = await fetch('/api/process-upload', { method: 'POST', body: formData });
    if (!res.ok) throw new Error(await res.text());
    const data = await res.json();
    showResults(data);
  } catch (e) {
    alert('Errore: ' + e.message);
    resetUI();
  }
}

// --- Processing Animation ---

function showProcessing() {
  document.getElementById('input-panel').style.display = 'none';
  document.getElementById('results').style.display = 'none';
  document.getElementById('processing').style.display = 'block';

  const stages = ['stage-1', 'stage-2', 'stage-3', 'stage-4', 'stage-5'];
  const labels = [
    'Lettura e analisi dei documenti...',
    'Classificazione della pratica...',
    'Verifica completezza documentale...',
    'Rilevamento criticità...',
    'Generazione proposta operativa...'
  ];

  let current = 0;
  const interval = setInterval(() => {
    if (current > 0) {
      document.getElementById(stages[current - 1]).classList.remove('active');
      document.getElementById(stages[current - 1]).classList.add('done');
    }
    if (current < stages.length) {
      document.getElementById(stages[current]).classList.add('active');
      document.getElementById('processing-stage').textContent = labels[current];
      current++;
    } else {
      clearInterval(interval);
    }
  }, 1800);

  // Store interval for cleanup
  window._processingInterval = interval;
}

// --- Render Results ---

function showResults(data) {
  if (window._processingInterval) clearInterval(window._processingInterval);

  try {
  document.getElementById('processing').style.display = 'none';
  document.getElementById('results').style.display = 'block';

  const ext = data.extraction || {};
  const assess = data.assessment || {};
  const classification = data.classification || ext.classification || {};
  const action = assess.proposed_action || {};

  // Action Banner
  const banner = document.getElementById('action-banner');
  const actionType = action.action || 'escalation_manuale';
  banner.className = 'action-banner ' + actionType;

  const actionLabels = {
    procedi: 'PROCEDI',
    richiedi_integrazione: 'RICHIEDI INTEGRAZIONE',
    rinvia_pubblico_spettacolo: 'RINVIA A PUBBLICO SPETTACOLO',
    reindirizza_ufficio: 'REINDIRIZZA AD ALTRO UFFICIO',
    escalation_manuale: 'ESCALATION MANUALE'
  };
  document.getElementById('action-text').textContent = actionLabels[actionType] || actionType;
  document.getElementById('action-explanation').innerHTML = renderMarkdown(action.explanation || '');

  // Case Summary
  const summary = document.getElementById('case-summary');
  summary.innerHTML = `
    ${field('Richiedente', ext.applicant_name || '—')}
    ${field('Tipo soggetto', ext.applicant_type === 'ente' || ext.applicant_type === 'associazione' ? 'Ente/Associazione' : 'Persona fisica')}
    ${field('Evento', ext.event_description || '—')}
    ${field('Luogo', ext.event_location || '—')}
    ${field('Date', ext.event_dates || '—')}
    ${field('Partecipanti', ext.expected_attendance || '—')}
    ${field('Superficie', ext.requested_area_sqm ? ext.requested_area_sqm + ' mq' : '—')}
  `;

  // Classification
  const classDiv = document.getElementById('classification');
  const typeLabels = {
    osp_evento_municipale: { text: 'OSP Evento Municipale', bg: '#ecfdf5', color: '#059669' },
    pubblico_spettacolo: { text: 'Pubblico Spettacolo (art. 68/80 TULPS)', bg: '#fff7ed', color: '#ea580c' },
    osp_commerciale: { text: 'OSP Commerciale', bg: '#eff6ff', color: '#2563eb' },
    osp_cantiere: { text: 'OSP Cantiere (ufficio errato)', bg: '#fef2f2', color: '#dc2626' },
    non_classificabile: { text: 'Non Classificabile', bg: '#f5f5f5', color: '#555' }
  };
  const ct = typeLabels[classification.case_type] || typeLabels.non_classificabile;
  classDiv.innerHTML = `
    <div class="case-type" style="background:${ct.bg};color:${ct.color}">${ct.text}</div>
    <div class="reasoning">${classification.reasoning || ''}</div>
  `;

  // Escalation flags
  const flags = classification.escalation_flags || [];
  const escPanel = document.getElementById('escalation-panel');
  if (flags.length > 0) {
    escPanel.style.display = 'block';
    document.getElementById('escalation-flags').innerHTML = flags.map(f =>
      `<div class="escalation-flag"><span class="flag-icon">&#9888;</span> ${f}</div>`
    ).join('');
  } else {
    escPanel.style.display = 'none';
  }

  // Completeness
  const score = assess.completeness_score != null ? assess.completeness_score : 0;
  const badge = document.getElementById('completeness-badge');
  const pct = Math.round(score * 100);
  badge.textContent = pct + '%';
  badge.className = 'completeness-badge ' + (pct >= 80 ? 'high' : pct >= 50 ? 'medium' : 'low');

  // Checklist
  const checklist = assess.checklist || [];
  document.getElementById('checklist').innerHTML = checklist.map(item => {
    const icons = { presente: '&#10003;', mancante: '&#10007;', incerto: '?' };
    const refLink = item.reference_url
      ? `<div class="doc-ref"><a href="${item.reference_url}" target="_blank">${item.reference_label || 'Riferimento normativo'}</a></div>`
      : '';
    return `
      <div class="checklist-item">
        <div class="check-icon ${item.status}">${icons[item.status] || '?'}</div>
        <div class="checklist-detail">
          <div class="doc-name">${item.document_name}</div>
          ${item.note ? `<div class="doc-note">${item.note}</div>` : ''}
          ${item.matched_file ? `<div class="doc-match">&#8594; ${item.matched_file}</div>` : ''}
          ${item.status === 'mancante' ? refLink : ''}
        </div>
      </div>
    `;
  }).join('');

  // Problems
  const problems = assess.problems || [];
  const probDiv = document.getElementById('problems');
  if (problems.length === 0) {
    probDiv.innerHTML = '<p style="font-size:13px;color:var(--green)">Nessuna criticità rilevata.</p>';
  } else {
    probDiv.innerHTML = problems.map(p => `
      <div class="problem ${p.severity}">
        <div class="problem-severity">${p.severity}</div>
        <div class="problem-title">${p.title}</div>
        <div class="problem-desc">${p.description}</div>
      </div>
    `).join('');
  }

  // Risk
  if (assess.risk_score != null) {
    // Could show risk score somewhere
  }

  // Operator notes
  document.getElementById('operator-notes').innerHTML = renderMarkdown(assess.operator_notes || assess.summary || '');

  // Draft communication
  const draft = action.draft_communication || '';
  const draftPanel = document.getElementById('draft-panel');
  if (draft) {
    draftPanel.style.display = 'block';
    document.getElementById('draft-communication').innerHTML = renderMarkdown(draft);
  } else {
    draftPanel.style.display = 'none';
  }

  // Emails sent
  const emails = data.emails_sent || [];
  const emailsPanel = document.getElementById('emails-panel');
  if (emails.length > 0) {
    emailsPanel.style.display = 'block';
    document.getElementById('emails-sent').innerHTML = emails.map(e => `
      <div class="email-card">
        <div class="email-header">
          <span><strong>A:</strong> ${e.to}</span>
          <span><strong>Da:</strong> ${e.from}</span>
          <span><strong>Motivo:</strong> ${e.reason}</span>
        </div>
        <div><strong>Oggetto:</strong> ${e.subject}</div>
        <div class="email-body">${renderMarkdown(e.body)}</div>
      </div>
    `).join('');
  } else {
    emailsPanel.style.display = 'none';
  }

  // Forwards sent
  const forwards = data.forwards_sent || [];
  const forwardsPanel = document.getElementById('forwards-panel');
  if (forwards.length > 0) {
    forwardsPanel.style.display = 'block';
    document.getElementById('forwards-sent').innerHTML = forwards.map(fw => `
      <div class="forward-card">
        <div class="forward-header">
          <span><strong>Ufficio:</strong> ${fw.to_office}</span>
          <span><strong>PEC:</strong> ${fw.to_email}</span>
          <span><strong>Motivo:</strong> ${fw.reason}</span>
        </div>
        <div><strong>Oggetto:</strong> ${fw.subject}</div>
        <div class="forward-body">${renderMarkdown(fw.body)}</div>
      </div>
    `).join('');
  } else {
    forwardsPanel.style.display = 'none';
  }

  // Agent log
  const log = data.agent_log || [];
  const logDiv = document.getElementById('agent-log');
  if (log.length > 0) {
    logDiv.innerHTML = log.map((entry, i) => `
      <div class="log-entry">
        <div class="log-step">${i + 1}</div>
        <div>
          <div class="log-tool">${entry.tool}</div>
          <div class="log-detail">${entry.input_summary} &rarr; ${entry.result_summary}</div>
        </div>
      </div>
    `).join('');
  } else {
    logDiv.innerHTML = '<p class="loading">Nessuna traccia disponibile.</p>';
  }

  // Files received
  const files = data.files_received || [];
  document.getElementById('docs-received').innerHTML = files.map(f =>
    `<span class="doc-tag">${f}</span>`
  ).join('');

  } catch (e) {
    console.error('Error rendering results:', e);
    document.getElementById('processing').style.display = 'none';
    document.getElementById('results').style.display = 'block';
    document.getElementById('operator-notes').textContent = 'Errore nel rendering: ' + e.message;
  }
}

function field(label, value) {
  return `<div class="field"><span class="field-label">${label}</span><span>${value}</span></div>`;
}

function renderMarkdown(text) {
  if (!text) return '';
  return text
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
    .replace(/\\n/g, '\n')
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/\n/g, '<br>');
}

// --- Reset ---

function resetUI() {
  document.getElementById('input-panel').style.display = 'block';
  document.getElementById('processing').style.display = 'none';
  document.getElementById('results').style.display = 'none';

  // Reset stage animations
  for (let i = 1; i <= 5; i++) {
    const el = document.getElementById('stage-' + i);
    el.classList.remove('active', 'done');
  }

  // Clear file input
  document.getElementById('file-input').value = '';
  document.getElementById('file-list').innerHTML = '';
  document.getElementById('process-upload-btn').style.display = 'none';
}

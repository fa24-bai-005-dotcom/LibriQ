(function () {
  'use strict';
  const API = 'http://127.0.0.1:8000';
  const statusEl = document.getElementById('apiStatus');
  const analyzeBtn = document.getElementById('apiAnalyze');
  const resultEl = document.getElementById('apiResult');
  const textEl = document.getElementById('txt');
  const sourceEl = document.getElementById('dom');
  const languageEl = document.getElementById('language');
  const gauge = document.getElementById('gauge');
  const pill = document.getElementById('vpill');
  const title = document.getElementById('vtitle');
  const subtitle = document.getElementById('vsub');
  const votes = document.getElementById('votes');
  const highlights = document.getElementById('hl');
  const flags = document.getElementById('flags');

  function setApiState(online) {
    if (!statusEl) return;
    statusEl.textContent = online ? 'API ONLINE' : 'API OFFLINE';
    statusEl.style.borderColor = online ? 'var(--accent-deep)' : 'var(--line)';
  }

  async function checkApi() {
    try {
      const response = await fetch(API + '/health');
      if (!response.ok) throw new Error('API unavailable');
      const health = await response.json();
      setApiState(true);
      if (resultEl) resultEl.textContent = health.message;
    } catch (_) {
      setApiState(false);
      if (resultEl) resultEl.textContent = 'Start the backend first. The browser cannot reach http://127.0.0.1:8000.';
    }
  }

  function showNoModel(data) {
    gauge.textContent = '—';
    pill.className = 'pill';
    pill.textContent = 'Saved · no prediction';
    title.textContent = 'Investigation saved';
    const modelMissing = data.model_status === 'model_missing' || data.model_status === 'not_trained';
    subtitle.textContent = data.notice || (modelMissing
      ? 'No healthy trained model is available. The text was saved without a prediction.'
      : 'The model did not return a prediction. The text was saved.');
    votes.textContent = 'Model status: ' + String(data.model_status || 'unknown');
    const chart = document.getElementById('universalProbabilityChart');
    if (chart) chart.innerHTML = '<div class="prob-empty">No prediction was returned. No real/fake percentages have been invented.</div>';
    highlights.textContent = 'Investigation ID: ' + data.investigation_id;
    flags.innerHTML = '<li><i style="background:var(--warn)"></i><span>Text saved without a model prediction.</span></li><li><i style="background:var(--warn)"></i><span>Model classifications are not independent fact verification.</span></li>';
  }

  function showPrediction(data) {
    const prediction = data.prediction;
    const label = String(prediction.label || 'unknown');
    gauge.textContent = label;
    pill.className = 'pill';
    pill.textContent = 'Model prediction';
    title.textContent = 'Model classified: ' + label;
    subtitle.textContent = 'This is a learned text classification, not independent fact verification.';
    votes.textContent = prediction.class_probabilities ? JSON.stringify(prediction.class_probabilities, null, 2) : 'This model does not expose class probabilities.';
    renderUniversalProbability(prediction);
    highlights.textContent = 'Investigation ID: ' + data.investigation_id;
    flags.innerHTML = '<li><i style="background:var(--accent)"></i><span>Model: ' + String(prediction.model_name) + ' · version ' + String(prediction.model_version) + '</span></li><li><i style="background:var(--warn)"></i><span>Verify the claim independently using external evidence.</span></li>';
  }


  function renderUniversalProbability(prediction) {
    const host = document.getElementById('universalProbabilityChart'); if (!host) return;
    const p = prediction.class_probabilities || {};
    const realKey = Object.keys(p).find(k => ['real','true','legit','legitimate'].includes(k.toLowerCase()));
    const fakeKey = Object.keys(p).find(k => ['fake','false','misinformation','misleading'].includes(k.toLowerCase()));
    if (!realKey || !fakeKey) { host.innerHTML = '<div class="prob-empty">This model does not expose recognizable real/fake class labels. No labels were guessed.</div>'; return; }
    const real = Math.max(0,Math.min(1,Number(p[realKey])))*100, fake = Math.max(0,Math.min(1,Number(p[fakeKey])))*100;
    host.innerHTML = '<div class="ch"><div><h3>Real vs fake probability</h3><p>Model output · not independent fact verification</p></div></div><div class="metric-bars"><div class="metric-bar"><span>Likely real</span><div class="prob-track"><div class="prob-fill" style="width:'+real+'%;background:#10b981"></div></div><strong>'+real.toFixed(1)+'%</strong></div><div class="metric-bar"><span>Likely fake</span><div class="prob-track"><div class="prob-fill" style="width:'+fake+'%;background:#e45b62"></div></div><strong>'+fake.toFixed(1)+'%</strong></div></div>';
  }

  if (analyzeBtn) analyzeBtn.addEventListener('click', async function () {
    const text = (textEl.value || '').trim();
    if (text.length < 20) {
      resultEl.textContent = 'Please enter at least 20 characters of text.';
      return;
    }
    analyzeBtn.disabled = true;
    analyzeBtn.textContent = 'Saving investigation…';
    resultEl.textContent = 'Sending text to the local TruthLens backend…';
    try {
      const response = await fetch(API + '/api/analyze/text', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text, source: sourceEl.value.trim() || null, language: languageEl.value })
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || 'Analysis request failed');
      if (data.prediction) showPrediction(data); else showNoModel(data);
      resultEl.textContent = data.notice + ' Case: ' + data.investigation_id;
      setApiState(true);
    } catch (error) {
      resultEl.textContent = 'Could not complete the request: ' + error.message;
      setApiState(false);
    } finally {
      analyzeBtn.disabled = false;
      analyzeBtn.textContent = 'Analyze & save investigation';
    }
  });

  checkApi();

  const uploadInput = document.getElementById('uploadFile');
  const uploadBtn = document.getElementById('uploadBtn');
  if (uploadBtn) uploadBtn.addEventListener('click', async function () {
    const file = uploadInput && uploadInput.files && uploadInput.files[0];
    if (!file) { resultEl.textContent = 'Choose a file first.'; return; }
    if (file.size > 20 * 1024 * 1024) { resultEl.textContent = 'This milestone allows files up to 20 MB.'; return; }
    const form = new FormData();
    form.append('file', file);
    form.append('language', languageEl ? languageEl.value : 'en');
    uploadBtn.disabled = true;
    uploadBtn.textContent = 'Uploading…';
    resultEl.textContent = 'Uploading file to local storage…';
    try {
      const response = await fetch(API + '/api/uploads', { method: 'POST', body: form });
      const uploadData = await response.json();
      if (!response.ok) throw new Error(uploadData.detail || 'Upload failed');
      if (!uploadData.analyze_endpoint) throw new Error('The backend did not return a processing endpoint.');
      resultEl.textContent = 'Upload saved. Extracting content and running the text classifier…';
      const processUrl = new URL(uploadData.analyze_endpoint, API).href;
      const processResponse = await fetch(processUrl, { method: 'POST' });
      const data = await processResponse.json();
      if (!processResponse.ok) throw new Error(data.detail || 'File processing failed');
      if (data.prediction) {
        showPrediction(data);
        resultEl.textContent = 'Classification completed. Case: ' + data.investigation_id;
      } else {
        showNoModel({
          investigation_id: data.investigation_id,
          model_status: data.model_status,
          notice: data.notice
        });
        resultEl.textContent = (data.notice || 'File processing completed without a prediction.') +
          ' Case: ' + data.investigation_id + ' · Extracted characters: ' +
          String(data.extracted_characters ?? 0);
      }
      setApiState(true);
      if (location.hash !== '#investigations') location.hash = 'investigations';
      loadCases();
    } catch (error) {
      resultEl.textContent = 'Upload/processing failed: ' + error.message;
      setApiState(false);
    } finally {
      uploadBtn.disabled = false;
      uploadBtn.textContent = 'Upload & create case';
    }
  });

  function escapeHtml(value) {
    return String(value == null ? '' : value).replace(/[&<>"']/g, function (ch) {
      return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[ch];
    });
  }
  async function loadCases() {
    const body = document.querySelector('#inv tbody');
    const count = document.getElementById('invCount');
    const sub = document.getElementById('invSub');
    if (!body) return;
    try {
      const response = await fetch(API + '/api/investigations?limit=100');
      if (!response.ok) throw new Error('Could not load cases');
      const payload = await response.json();
      const rows = payload.items || [];
      body.innerHTML = rows.map(function (item) {
        const date = item.created_at ? new Date(item.created_at).toLocaleString() : '—';
        const status = item.model_status === 'completed' ? 'Model result available' :
          (item.status === 'uploaded' ? 'Uploaded · pending analysis' :
          (item.status === 'no_text_extracted' ? 'No text extracted' :
          (item.status === 'text_too_short' ? 'Text too short to classify' :
          (item.status === 'model_unavailable' ? 'Model unavailable' :
          (item.status === 'prediction_unavailable' ? 'No prediction returned' : 'Saved · not classified')))));
        return '<tr><td class="mono">' + escapeHtml(item.id) + '</td><td><div class="title">' + escapeHtml(item.title) + '</div></td><td>' + escapeHtml(item.input_type) + '</td><td><span class="pill">' + escapeHtml(status) + '</span></td><td class="num">—</td><td class="mini">' + escapeHtml(item.source || '—') + '</td><td class="num">' + escapeHtml(date) + '</td></tr>';
      }).join('') || '<tr><td colspan="7" class="empty">No saved investigations yet. Submit text or upload a file in Universal Analyzer.</td></tr>';
      if (count) count.textContent = 'Showing ' + rows.length + ' saved investigations';
      if (sub) sub.textContent = rows.length + ' records from the local SQLite database.';
    } catch (_) {
      body.innerHTML = '<tr><td colspan="7" class="empty">Backend unavailable. Start the FastAPI server to load real cases.</td></tr>';
    }
  }
  window.addEventListener('hashchange', function () {
    if (location.hash === '#investigations') loadCases();
  });
  if (location.hash === '#investigations') loadCases();
})();

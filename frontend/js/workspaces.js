(function () {
  'use strict';
  const API = 'http://127.0.0.1:8000';
  const $ = (id) => document.getElementById(id);
  const pretty = (value) => JSON.stringify(value, null, 2);
  const esc = (value) => String(value == null ? '' : value).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));

  function showEmptyChart(id, message) {
    const host = $(id);
    if (host) host.innerHTML = '<div class="prob-empty">' + esc(message || 'No prediction yet. Run an analysis to populate this chart.') + '</div>';
  }

  function renderProbabilityChart(id, prediction) {
    const host = $(id);
    if (!host) return;
    const probs = prediction && prediction.class_probabilities;
    if (!probs || !Object.keys(probs).length) {
      showEmptyChart(id, 'No probability scores were returned by the model. A trained model with predict_proba support is required.');
      return;
    }
    const entries = Object.entries(probs).map(([label, value]) => [label, Math.max(0, Math.min(1, Number(value) || 0))]);
    const find = (names) => entries.find(([label]) => names.includes(label.toLowerCase().replace(/[^a-z]/g, '')));
    const real = find(['real','true','legit','legitimate','reliable']);
    const fake = find(['fake','false','misinformation','misleading','unreliable']);
    const predicted = String(prediction.label || '').toLowerCase();
    const confidence = probs[prediction.label] == null ? null : Number(probs[prediction.label]) * 100;
    let rows;
    if (real && fake) {
      const realPct = real[1] * 100, fakePct = fake[1] * 100;
      rows = [
        {label:'Likely real', value:realPct, color:'#10b981'},
        {label:'Likely fake', value:fakePct, color:'#e45b62'}
      ];
      host.innerHTML = '<div class="prob-grid"><div style="position:relative;width:150px;height:150px"><div class="prob-ring" style="width:150px;height:150px;border-radius:50%;background:conic-gradient(#10b981 0 '+realPct+'%,#e45b62 '+realPct+'% 100%);mask:radial-gradient(circle,transparent 55%,#000 57%);-webkit-mask:radial-gradient(circle,transparent 55%,#000 57%)"></div><div style="position:absolute;inset:0;display:grid;place-content:center;text-align:center"><strong style="font-size:24px">'+(confidence == null ? '—' : confidence.toFixed(1)+'%')+'</strong><span class="mini">MODEL CONFIDENCE</span></div></div><div class="prob-legend">'+rows.map(r => '<div class="prob-row"><span>'+r.label+'</span><div class="prob-track"><div class="prob-fill" style="width:'+r.value.toFixed(2)+'%;background:'+r.color+'"></div></div><strong>'+r.value.toFixed(1)+'%</strong></div>').join('')+'</div></div><p class="prob-note">Predicted label: <strong>'+esc(prediction.label)+'</strong> · '+esc(prediction.model_name || 'Local model')+' v'+esc(prediction.model_version || '—')+'. These are model class probabilities, not proof of factual truth.</p>';
      return;
    }
    host.innerHTML = '<div class="prob-empty">This model uses labels other than recognizable real/fake classes. Showing its original class probabilities without relabelling them.</div><div class="metric-bars">'+entries.map(([label,value]) => '<div class="metric-bar"><span>'+esc(label)+'</span><div class="prob-track"><div class="prob-fill" style="width:'+(value*100).toFixed(2)+'%;background:#10b981"></div></div><strong>'+(value*100).toFixed(1)+'%</strong></div>').join('')+'</div><p class="prob-note">Predicted label: <strong>'+esc(prediction.label)+'</strong>. No conversion to real/fake was assumed.</p>';
  }

  async function uploadAndProcess(file, language, output, button, chartId) {
    if (!file) { output.textContent = 'Choose a file first.'; return; }
    if (file.size > 20 * 1024 * 1024) { output.textContent = 'File is larger than the 20 MB limit.'; return; }
    const old = button.textContent;
    button.disabled = true;
    showEmptyChart(chartId, 'Processing file… waiting for extraction and model results.');
    try {
      output.textContent = 'Uploading file and creating investigation…';
      const form = new FormData(); form.append('file', file); form.append('language', language || 'auto');
      const up = await fetch(API + '/api/uploads', { method: 'POST', body: form });
      const uploaded = await up.json();
      if (!up.ok) throw new Error(uploaded.detail || 'Upload failed');
      output.textContent = 'Upload saved. Starting extraction and (if trained) classification for case ' + uploaded.investigation_id + '…';
      const run = await fetch(API + '/api/investigations/' + encodeURIComponent(uploaded.investigation_id) + '/process', { method: 'POST' });
      const result = await run.json();
      if (!run.ok) throw new Error(result.detail || 'Processing failed');
      output.textContent = 'CASE ' + uploaded.investigation_id + '\nSHA-256 ' + uploaded.sha256 + '\n\n' + pretty(result);
      if (result.prediction) renderProbabilityChart(chartId, result.prediction);
      else {
        const reason = result.notice || (result.processing_status === 'no_text_extracted'
          ? 'No usable text was extracted. Check OCR/transcription dependencies and file quality.'
          : 'No classifier prediction was returned.');
        showEmptyChart(chartId, reason + ' No real/fake percentages have been invented.');
      }
    } catch (err) {
      output.textContent = 'Could not complete this task: ' + err.message + '\nCheck that the backend is running at http://127.0.0.1:8000.';
      showEmptyChart(chartId, 'Analysis did not complete. No chart data is available.');
    } finally { button.disabled = false; button.textContent = old; }
  }

  function bindUpload(prefix, lang, chartId) {
    const file = $(prefix + 'File'), language = lang ? $(prefix + 'Language') : null;
    const button = $(prefix + 'Run'), output = $(prefix + 'Result');
    if (!file || !button || !output) return;
    button.addEventListener('click', () => uploadAndProcess(file.files[0], language ? language.value : 'auto', output, button, chartId));
  }
  bindUpload('imageWorkspace', true, 'imageProbabilityChart');
  bindUpload('audioWorkspace', true, 'audioProbabilityChart');
  bindUpload('videoWorkspace', true, 'videoProbabilityChart');
  bindUpload('documentWorkspace', false, 'documentsProbabilityChart');

  const textButton = $('textWorkspaceRun');
  if (textButton) textButton.addEventListener('click', async function () {
    const content = $('textWorkspaceInput').value.trim(), output = $('textWorkspaceResult');
    if (content.length < 20) { output.textContent = 'Enter at least 20 characters.'; return; }
    textButton.disabled = true; showEmptyChart('textProbabilityChart', 'Analyzing text…');
    try {
      output.textContent = 'Submitting text to the local classifier…';
      const response = await fetch(API + '/api/analyze/text', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({text:content, language:$('textWorkspaceLanguage').value}) });
      const data = await response.json(); if (!response.ok) throw new Error(data.detail || 'Text analysis failed');
      output.textContent = pretty(data);
      if (data.prediction) renderProbabilityChart('textProbabilityChart', data.prediction);
      else showEmptyChart('textProbabilityChart', (data.notice || 'Text saved, but no model prediction was returned.') + ' No real/fake percentages are available.');
    } catch (err) { output.textContent = 'Text analysis unavailable: ' + err.message; showEmptyChart('textProbabilityChart', 'Analysis failed.'); }
    finally { textButton.disabled = false; }
  });

  async function loadTrainingStatus() {
    const caps = $('trainingCapabilities'), status = $('trainingStatus');
    if (!caps || !status) return;
    try {
      const [c, h, m] = await Promise.all([fetch(API + '/api/capabilities'), fetch(API + '/health'), fetch(API + '/api/model/metrics')]);
      if (!c.ok || !h.ok || !m.ok) throw new Error('Backend did not respond');
      const capabilities = await c.json(), health = await h.json(), metricPayload = await m.json();
      caps.textContent = 'Backend online · OCR: ' + (capabilities.ocr ? 'Python packages installed' : 'not installed') + ' · Transcription: ' + (capabilities.transcription ? 'installed' : 'not installed') + ' · Video frames: ' + (capabilities.video_frames ? 'installed' : 'not installed') + ' · PDF: ' + (capabilities.pdf_text ? 'installed' : 'not installed') + ' · FFmpeg: ' + (capabilities.ffmpeg ? 'installed' : 'not installed');
      status.textContent = 'Text model: ' + health.text_model + '\nDatabase: ' + health.database + '\nData cutoff configured: ' + health.data_cutoff + '\n\n' + health.message;
      renderModelMetrics(metricPayload);
    } catch (err) { caps.textContent = 'Backend offline'; status.textContent = 'Start the backend to inspect training and media capabilities. ' + err.message; showEmptyChart('modelMetricsChart', 'Start the backend to load saved model evaluation metrics.'); }
  }

  function renderModelMetrics(payload) {
    const host = $('modelMetricsChart'); if (!host) return;
    const m = payload && payload.metrics;
    if (!m) { showEmptyChart('modelMetricsChart', payload.notice || 'No model evaluation metrics saved yet.'); return; }
    const vals = [{label:'Accuracy',value:Number(m.accuracy)},{label:'Macro F1',value:Number(m.macro_f1)}].filter(x => Number.isFinite(x.value));
    host.innerHTML = '<div class="metric-bars">'+vals.map(x => '<div class="metric-bar"><span>'+x.label+'</span><div class="prob-track"><div class="prob-fill" style="width:'+(Math.max(0,Math.min(1,x.value))*100)+'%;background:#10b981"></div></div><strong>'+(x.value*100).toFixed(1)+'%</strong></div>').join('')+'</div><p class="prob-note">Measured on '+esc(m.test_samples)+' held-out rows from '+esc(m.dataset_file)+'. '+esc(m.split_note || '')+'</p>';
  }

  const modelLink = document.querySelector('[data-v="models"]');
  if (modelLink) modelLink.addEventListener('click', loadTrainingStatus);
  window.addEventListener('hashchange', function () { if (location.hash === '#models') loadTrainingStatus(); });
  if (location.hash === '#models') loadTrainingStatus();
})();

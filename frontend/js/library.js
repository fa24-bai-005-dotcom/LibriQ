(function () {
  'use strict';
  const API = 'http://127.0.0.1:8000';
  const $ = (id) => document.getElementById(id);
  const esc = (value) => String(value == null ? '' : value).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));

  async function getJson(path) {
    const response = await fetch(API + path);
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || 'Request failed');
    return data;
  }

  async function loadDatasets() {
    const host = $('datasetCatalog'), files = $('localDatasetFiles');
    if (!host || !files) return;
    host.textContent = 'Loading dataset catalog…';
    try {
      const data = await getJson('/api/datasets');
      host.innerHTML = (data.datasets || []).map(item => '<article class="library-item"><div class="library-meta"><span class="library-tag">' + esc(item.status || 'status unknown') + '</span><span>' + esc(item.format || 'format not specified') + '</span></div><h4>' + esc(item.name) + '</h4><p>' + esc(item.task) + '</p><p>' + esc(item.notes) + '</p><p><a href="' + esc(item.source) + '" target="_blank" rel="noopener noreferrer">Dataset source ↗</a></p></article>').join('') || '<p>No dataset entries found.</p>';
      files.textContent = (data.local_files || []).length ? data.local_files.join('\n') : 'No local dataset files detected. Add reviewed data files to backend\\datasets\\raw.';
    } catch (error) { host.textContent = 'Could not load dataset catalog: ' + error.message; }
  }

  async function loadEvidence() {
    const host = $('savedEvidenceList'), count = $('evidenceCount');
    if (!host) return;
    host.textContent = 'Loading saved evidence…';
    try {
      const data = await getJson('/api/evidence');
      if (count) count.textContent = data.count + ' saved evidence item(s)';
      host.innerHTML = (data.items || []).map(item => '<article class="library-item"><div class="library-meta"><span class="library-tag">' + esc(item.id) + '</span><span>Case ' + esc(item.investigation_id) + '</span><span>' + esc(new Date(item.created_at).toLocaleString()) + '</span></div><h4>' + esc(item.title) + '</h4><p>' + esc((item.evidence_text || '').slice(0, 420)) + ((item.evidence_text || '').length > 420 ? '…' : '') + '</p><p>Source: ' + esc(item.source || 'Not provided') + '</p><button class="btn" type="button" data-delete-evidence="' + esc(item.id) + '">Remove saved item</button></article>').join('') || '<p class="mini">No evidence saved yet. Save extracted text from an investigation above.</p>';
    } catch (error) { host.textContent = 'Could not load saved evidence: ' + error.message; }
  }

  async function loadNotifications() {
    const host = $('notificationList');
    if (!host) return;
    host.textContent = 'Checking local services…';
    try {
      const data = await getJson('/api/notifications');
      host.innerHTML = (data.items || []).map(item => '<article class="library-item"><div class="library-meta"><span class="library-tag">' + esc(item.level) + '</span></div><h4>' + esc(item.title) + '</h4><p>' + esc(item.message) + '</p></article>').join('');
    } catch (error) { host.textContent = 'Backend unavailable: ' + error.message; }
  }

  const saveButton = $('saveEvidenceBtn');
  if (saveButton) saveButton.addEventListener('click', async function () {
    const id = ($('evidenceCaseId').value || '').trim();
    const status = $('evidenceActionStatus');
    if (!id) { status.textContent = 'Enter an investigation ID first.'; return; }
    saveButton.disabled = true; status.textContent = 'Saving evidence…';
    try {
      const response = await fetch(API + '/api/evidence/' + encodeURIComponent(id), { method: 'POST' });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || 'Could not save evidence');
      status.textContent = 'Saved evidence ' + data.id + ' from case ' + data.investigation_id + '.';
      await loadEvidence();
    } catch (error) { status.textContent = error.message; }
    finally { saveButton.disabled = false; }
  });

  const evidenceHost = $('savedEvidenceList');
  if (evidenceHost) evidenceHost.addEventListener('click', async function (event) {
    const button = event.target.closest('[data-delete-evidence]');
    if (!button) return;
    button.disabled = true;
    try {
      const response = await fetch(API + '/api/evidence/' + encodeURIComponent(button.dataset.deleteEvidence), { method: 'DELETE' });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || 'Could not remove item');
      await loadEvidence();
    } catch (error) { button.disabled = false; button.textContent = error.message; }
  });

  $('refreshDatasets')?.addEventListener('click', loadDatasets);
  $('refreshEvidence')?.addEventListener('click', loadEvidence);
  $('refreshNotifications')?.addEventListener('click', loadNotifications);
  window.addEventListener('hashchange', function () {
    if (location.hash === '#datasets') loadDatasets();
    if (location.hash === '#evidence') loadEvidence();
    if (location.hash === '#notifications') loadNotifications();
  });
  if (location.hash === '#datasets') loadDatasets();
  if (location.hash === '#evidence') loadEvidence();
  if (location.hash === '#notifications') loadNotifications();
})();

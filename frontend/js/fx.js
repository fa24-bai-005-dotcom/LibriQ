/* Scroll animations, robot reactions, assistant dock and the details form. */
(function () {
  'use strict';
  const API = 'http://127.0.0.1:8000';
  const $ = id => document.getElementById(id);
  const all = s => Array.from(document.querySelectorAll(s));
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* reveal on scroll + counters */
  function count(el) {
    const end = Number(el.dataset.count), start = performance.now();
    if (calm) return;
    (function step(t) {
      const p = Math.min(1, Math.max(0, (t - start) / 1400));
      el.textContent = Math.round(end * (1 - Math.pow(1 - p, 3)));
      if (p < 1) requestAnimationFrame(step);
    })(start);
  }
  const io = new IntersectionObserver(es => es.forEach(e => {
    if (!e.isIntersecting) return;
    e.target.classList.add('in');
    e.target.querySelectorAll('[data-count]').forEach(count);
    io.unobserve(e.target);
  }), { threshold: 0.12 });
  all('.reveal').forEach(el => io.observe(el));
  all('.stat [data-count]').forEach(count);

  all('[data-go]').forEach(b => b.addEventListener('click', () => $(b.dataset.go).scrollIntoView({ behavior: calm ? 'auto' : 'smooth' })));

  /* progress bar + hero parallax */
  function onScroll() {
    const max = document.documentElement.scrollHeight - innerHeight;
    $('progress').style.transform = 'scaleX(' + (max > 0 ? scrollY / max : 0) + ')';
    const word = document.querySelector('.bigword');
    if (word && !calm) word.style.setProperty('--px', (-scrollY * 0.25) + 'px');
  }
  addEventListener('scroll', onScroll, { passive: true });

  /* 3D tilt */
  if (!calm) all('[data-tilt]').forEach(el => {
    el.addEventListener('pointermove', e => {
      const r = el.getBoundingClientRect();
      const x = (e.clientX - r.left) / r.width - 0.5, y = (e.clientY - r.top) / r.height - 0.5;
      el.style.transform = 'perspective(700px) rotateX(' + (-y * 9) + 'deg) rotateY(' + (x * 9) + 'deg) translateY(-4px)';
    });
    el.addEventListener('pointerleave', () => { el.style.transform = ''; });
  });

  /* floating dust */
  const cv = $('dust'), cx = cv.getContext('2d');
  const dots = Array.from({ length: 45 }, () => ({ x: Math.random(), y: Math.random(), r: Math.random() * 1.8 + 0.4, v: Math.random() * 0.0005 + 0.0002 }));
  function size() { cv.width = innerWidth; cv.height = innerHeight; }
  size(); addEventListener('resize', size);
  if (!calm) (function draw() {
    cx.clearRect(0, 0, cv.width, cv.height); cx.fillStyle = '#e5d9b8';
    dots.forEach(d => { d.y -= d.v; if (d.y < 0) d.y = 1; cx.beginPath(); cx.arc(d.x * cv.width, d.y * cv.height, d.r, 0, 7); cx.fill(); });
    requestAnimationFrame(draw);
  })();

  /* assistant dock + robot reactions */
  let timer;
  function say(text) {
    const box = $('dockSay');
    box.textContent = text; box.classList.add('show');
    clearTimeout(timer); timer = setTimeout(() => box.classList.remove('show'), 4500);
  }
  function move(frames, ms) {
    if (calm) return;
    ['headwrap', 'dockBot'].forEach(id => {
      const el = $(id);
      if (el.animate) el.animate(frames.map(f => ({ rotate: f[0] + 'deg', translate: '0 ' + f[1] + 'px' })), { duration: ms, easing: 'ease-in-out', composite: 'replace' });
    });
  }
  $('headwrap').style.transformOrigin = '300px 232px';
  function react(label, confidence) {
    if (confidence < 0.65) { move([[0, 0], [14, 0], [14, 0], [0, 0]], 1800); say('Hmm, I am not sure. Check the original sources.'); }
    else if (label === 'fake') { move([[0, 0], [-12, 0], [12, 0], [-10, 0], [10, 0], [0, 0]], 1300); say('This reads like fake news to my model. Please verify it.'); }
    else { move([[0, 0], [0, 16], [0, 0], [0, 16], [0, 0]], 1300); say('This reads like real reporting. Still verify it.'); }
  }
  const tips = {
    overview: 'Scroll down to see more. 👇', analyzer: 'Paste an article and I will score it.', investigations: 'Your saved cases live here.',
    image: 'Upload a picture and I will read its text.', audio: 'Upload a clip to transcribe it.', video: 'I can sample frames from a video.',
    explain: 'See which words moved the score.', verification: 'Give me one claim to look up.', auth: 'Create an account or sign in here.'
  };
  function route() {
    const page = location.hash.slice(1) || 'overview';
    say(tips[page] || 'I am here if you need me.');
    move([[0, 0], [-10, 0], [8, 0], [0, 0]], 900);
    setTimeout(() => { all('.view:not([hidden]) .reveal').forEach(el => io.observe(el)); onScroll(); }, 50);
  }
  addEventListener('hashchange', route);
  $('dockBot').addEventListener('click', () => { say('Hi! I am Lens. A score is a clue, not proof.'); move([[0, 0], [-16, 0], [16, 0], [0, 0]], 900); });
  // Hide the small helper while the big robot is on screen.
  new IntersectionObserver(es => $('dock').classList.toggle('off', es[0].intersectionRatio > 0.3), { threshold: [0, 0.3, 0.6] }).observe($('stage'));

  /* react to the existing Universal analyzer results */
  const votes = $('votes');
  if (votes) new MutationObserver(() => {
    try { const p = JSON.parse(votes.textContent); const top = Object.entries(p).sort((a, b) => b[1] - a[1])[0]; react(top[0], top[1]); } catch (_) { /* not a prediction */ }
  }).observe(votes, { childList: true });

  /* details form */
  async function post(path, body) {
    const r = await fetch(API + path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
    const data = await r.json();
    if (!r.ok) { const e = new Error(typeof data.detail === 'string' ? data.detail : 'Please check your details.'); e.status = r.status; throw e; }
    return data;
  }
  const out = $('dResult');
  try { $('dName').value = localStorage.getItem('truthlens_name') || ''; } catch (_) { /* storage blocked */ }
  function line(text) { const p = document.createElement('p'); p.textContent = text; out.appendChild(p); }

  $('detailsForm').addEventListener('submit', async ev => {
    ev.preventDefault();
    const name = $('dName').value.trim(), email = $('dEmail').value.trim(), password = $('dPass').value, text = $('dText').value.trim();
    out.textContent = '';
    if (text.length < 20) { line('Please paste at least 20 characters of article text.'); return; }
    if ((email || password) && (!email || password.length < 10)) { line('For an account, enter an email and a password of 10+ characters. Or leave both empty.'); return; }
    try { localStorage.setItem('truthlens_name', name); } catch (_) { /* storage blocked */ }
    $('dGo').disabled = true; $('detailsForm').classList.add('scanning'); say('Scanning…');
    try {
      if (email) {
        let account;
        try { account = await post('/api/auth/register', { email, password }); }
        catch (e) { if (e.status !== 409) throw e; account = await post('/api/auth/login', { email, password }); }
        try { sessionStorage.setItem('truthlens_token', account.access_token); } catch (_) { /* storage blocked */ }
        line('Signed in as ' + account.user.email + ' (' + account.user.role + ').');
      }
      const data = await post('/api/analyze/text', { text, language: 'en' });
      const probs = data.prediction && data.prediction.class_probabilities;
      if (!probs) { line(data.notice); return; }
      const top = Object.entries(probs).sort((a, b) => b[1] - a[1])[0];
      line((name ? name + ', the' : 'The') + ' model says this reads as ' + (top[1] < 0.65 ? 'uncertain' : 'likely ' + top[0]) + '. Case ' + data.investigation_id + '.');
      [['real', '#8fbf6a'], ['fake', '#d9735a']].forEach(([key, colour]) => {
        const pct = (probs[key] || 0) * 100, row = document.createElement('div');
        row.className = 'meter';
        row.innerHTML = '<span>Likely ' + key + '</span><div><i style="background:' + colour + '"></i></div><b>' + pct.toFixed(1) + '%</b>';
        out.appendChild(row);
        setTimeout(() => { row.querySelector('i').style.width = pct + '%'; }, 60);
      });
      line('This is a pattern-based estimate, not fact verification.');
      react(top[0], top[1]);
    } catch (e) {
      line(e.message === 'Failed to fetch' ? 'Cannot reach the backend. Start it with run_backend.ps1.' : e.message);
    } finally {
      $('dGo').disabled = false; $('detailsForm').classList.remove('scanning');
    }
  });
  route();
})();

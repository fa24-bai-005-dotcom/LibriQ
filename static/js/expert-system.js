(() => {
  const $ = (id) => document.getElementById(id);
  const api = async (url, options={}) => { const response = await fetch(url, {headers:{'Content-Type':'application/json'}, ...options}); const data = await response.json(); if (!response.ok) throw new Error(data.error || data.message || 'Request failed'); return data; };
  const showError = (target, error) => { target.textContent = error.message || String(error); };
  document.querySelectorAll('.ex-tabs button').forEach(button => button.addEventListener('click', () => {
    document.querySelectorAll('.ex-tabs button').forEach(b => b.classList.toggle('active', b === button));
    document.querySelectorAll('.ex-panel').forEach(panel => panel.classList.toggle('active', panel.id === `tab-${button.dataset.tab}`));
  }));
  let allFacts = [];
  async function loadStatus(){
    try { const s=await api('/api/expert/status'); $('factCount').textContent=s.facts; $('ruleCount').textContent=s.rules;
      $('engineStatus').classList.toggle('online',s.online); $('engineStatus').querySelector('span').textContent=s.online?'SWI-Prolog available':'SWI-Prolog not detected'; $('engineMessage').textContent=s.message;
    } catch(e){ $('engineMessage').textContent=e.message; }
  }
  async function loadFacts(){
    try { const d=await api('/api/expert/facts'); allFacts=d.facts; $('visibleFactCount').textContent=`(${d.count})`;
      $('vocabulary').innerHTML=d.vocabulary.map(v=>`<div class="ex-vocab-row"><b>${escapeHtml(v.predicate)}</b><span>${escapeHtml(v.meaning)}</span></div>`).join(''); renderFacts();
    } catch(e){ $('factsList').textContent=e.message; }
  }
  function escapeHtml(value){return String(value).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
  function renderFacts(){const term=$('factSearch').value.toLowerCase();const rows=allFacts.filter(x=>x.toLowerCase().includes(term));$('factsList').innerHTML=rows.map(x=>`<div class="ex-fact">${escapeHtml(x)}</div>`).join('')||'No matching facts.';}
  $('factSearch').addEventListener('input',renderFacts); $('reloadFacts').addEventListener('click',loadFacts);
  async function ask(question,target){target.textContent='Running query against SWI-Prolog…';try{const d=await api('/api/expert/ask',{method:'POST',body:JSON.stringify({question})});target.textContent=`${d.answer}\n\nExplanation: ${d.explanation}\nEngine: ${d.engine}`;}catch(e){showError(target,e);}}
  $('askExpert').addEventListener('click',()=>ask($('expertQuestion').value,$('expertQueryOutput')));
  document.querySelectorAll('[data-question]').forEach(b=>b.addEventListener('click',()=>{$('expertQuestion').value=b.dataset.question;ask(b.dataset.question,$('expertQueryOutput'));}));
  $('explainButton').addEventListener('click',()=>ask('Explain why Python Programming was recommended',$('explanationOutput')));
  async function manage(action){const out=$('manageOutput');out.textContent='Updating the Prolog knowledge base…';try{const d=await api('/api/expert/manage',{method:'POST',body:JSON.stringify({action,book:$('manageBook').value})});out.textContent=d.message;await loadFacts();}catch(e){showError(out,e);}}
  $('addAvailability').addEventListener('click',()=>manage('add')); $('removeAvailability').addEventListener('click',()=>manage('remove')); $('saveKnowledge').addEventListener('click',()=>manage('save')); $('loadKnowledge').addEventListener('click',()=>manage('load'));
  $('runTests').addEventListener('click',async()=>{const out=$('testOutput');out.textContent='Executing SWI-Prolog tests…';try{const d=await api('/api/expert/tests');out.textContent=d.output||'The test command completed without printed output.';}catch(e){showError(out,e);}});
  loadStatus(); loadFacts();
})();

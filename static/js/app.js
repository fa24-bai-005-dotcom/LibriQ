const $ = (id) => document.getElementById(id);
let allBooks = [];
let chartInstance = null;
let marqueeX = 0, marqueeVelocity = 0, marqueeFrame = null, marqueeDragging = false, marqueeDragged = false, marqueeLastX = 0, marqueeLastTime = 0, marqueeHalfWidth = 0;

function toast(message) {
  const el = $("toast");
  el.textContent = message;
  el.classList.add("show");
  setTimeout(() => el.classList.remove("show"), 2600);
}
async function api(url, options = {}) {
  const response = await fetch(url, {
    headers: {"Content-Type": "application/json", ...(options.headers || {})},
    ...options
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Something went wrong.");
  return data;
}
function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
}
function escapeSvg(value) {
  return String(value ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&apos;"}[c]));
}
function demoCoverData(book, index = Math.max(0, (Number(book.id) || 1) - 1)) {
  const palettes = [
    ["#6f3544", "#c78f91", "#f5e6d8"], ["#ead8c5", "#a96e70", "#5a303b"],
    ["#7a5145", "#d6b69b", "#fff0df"], ["#8b6473", "#d8b8b0", "#fff1e7"],
    ["#4d3944", "#a97778", "#f4dfd0"], ["#c49a83", "#f1dfc9", "#653d43"],
    ["#70444b", "#b9857c", "#f7e9d8"], ["#92716b", "#d8b9a5", "#fff4e8"]
  ];
  const [a,b,ink] = palettes[index % palettes.length];
  const title = String(book.title || "A LibriQ Story");
  const words = title.split(/\s+/);
  const lines = []; let line = "";
  words.forEach(word => { if ((line + " " + word).trim().length > 17 && line) { lines.push(line); line = word; } else line = (line + " " + word).trim(); });
  if (line) lines.push(line);
  const titleSvg = lines.slice(0,4).map((part,i) => `<text x="210" y="${285+i*39}" text-anchor="middle" font-family="Georgia,serif" font-size="${part.length>15?24:29}" fill="${ink}">${escapeSvg(part)}</text>`).join("");
  const author = String(book.author || "LibriQ Collection");
  const safeAuthor = escapeSvg(author.length > 30 ? author.slice(0,27) + "…" : author);
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="420" height="620" viewBox="0 0 420 620"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop stop-color="${a}"/><stop offset="1" stop-color="${b}"/></linearGradient><pattern id="p" width="22" height="22" patternUnits="userSpaceOnUse"><path d="M0 22L22 0" stroke="${ink}" stroke-opacity=".08" stroke-width="1"/></pattern></defs><rect width="420" height="620" fill="url(#g)"/><rect width="420" height="620" fill="url(#p)"/><rect x="18" y="18" width="384" height="584" rx="5" fill="none" stroke="${ink}" stroke-opacity=".72" stroke-width="2"/><circle cx="210" cy="165" r="78" fill="none" stroke="${ink}" stroke-opacity=".36" stroke-width="2"/><circle cx="210" cy="165" r="58" fill="none" stroke="${ink}" stroke-opacity=".26"/><path d="M210 75l18 70-18 28-18-28zM120 165h180M210 75v180" fill="none" stroke="${ink}" stroke-opacity=".34" stroke-width="2"/><text x="210" y="55" text-anchor="middle" font-family="Arial,sans-serif" font-size="13" letter-spacing="5" fill="${ink}">LIBRIQ EDITIONS</text>${titleSvg}<path d="M95 475h230" stroke="${ink}" stroke-opacity=".55"/><text x="210" y="515" text-anchor="middle" font-family="Arial,sans-serif" font-size="15" letter-spacing="2" fill="${ink}">${safeAuthor}</text><text x="210" y="565" text-anchor="middle" font-family="Arial,sans-serif" font-size="10" letter-spacing="4" fill="${ink}" opacity=".8">A WORLD OF KNOWLEDGE</text></svg>`;
  return `data:image/svg+xml;charset=UTF-8,${encodeURIComponent(svg)}`;
}
function bookCard(book, recommendation = false) {
  const left = Number(book.available_copies) || 0;
  return `<article class="book-card">
    <button class="book-card-cover" type="button" data-detail="${book.id}" aria-label="View details for ${escapeHtml(book.title)}">${window.LibriQShowcase.coverSVG(book)}</button>
    <div class="book-card-body">
      <p class="book-card-genre">${escapeHtml(book.genre)}</p>
      <h3>${escapeHtml(book.title)}</h3>
      <p class="book-card-author">by ${escapeHtml(book.author)}${book.year ? " · " + book.year : ""}</p>
      <p class="book-card-desc">${escapeHtml(book.description || "")}</p>
      ${recommendation ? `<div class="book-card-why"><strong>${book.score}% match</strong><span>${escapeHtml(book.reason)}</span></div>` : ""}
      <div class="book-meta"><span class="${left ? "in" : "out"}">${left ? left + " available" : "All copies out"}</span></div>
      <div class="book-card-actions"><button class="btn primary" data-issue="${book.id}">Select this book</button><button class="btn outline" type="button" data-detail="${book.id}">Details</button></div>
    </div>
  </article>`;
}
function renderBooks(books) {
  window.LibriQShelf?.render(books, allBooks);
}

// Select one live catalogue title for the daily editorial feature.
// The last title is stored so a page refresh chooses a different book.
let featuredBookOfDay = null;
function renderFeaturedBookOfDay(books) {
  const section = $("featuredBookDay");
  if (!section || !Array.isArray(books) || !books.length) return;

  const storageKey = "libriq-last-featured-book";
  let previousId = "";
  try { previousId = localStorage.getItem(storageKey) || ""; } catch (_) {}

  const candidates = books.length > 1
    ? books.filter(book => String(book.id) !== previousId)
    : books;
  const pool = candidates.length ? candidates : books;
  featuredBookOfDay = pool[Math.floor(Math.random() * pool.length)];

  try { localStorage.setItem(storageKey, String(featuredBookOfDay.id)); } catch (_) {}

  const f = featuredBookOfDay;
  $("featuredBookTitle").textContent = f.title || "A title from the LibriQ collection";
  $("featuredBookAuthor").textContent = f.author ? `by ${f.author}${f.year ? " · " + f.year : ""}` : "From the LibriQ collection";
  $("featuredBookGenre").textContent = f.genre || "Library";
  const left = Number(f.available_copies) || 0;
  $("featuredBookStock").textContent = left > 0 ? `${left} ${left === 1 ? "copy" : "copies"} available` : "All copies out";
  $("featuredBookDescription").textContent = f.description || "A thoughtful addition to the LibriQ collection. Discover its ideas, explore its themes, and find your next favourite read.";
  $("featuredBookCover").innerHTML = window.LibriQShowcase.coverSVG(f);
  $("featuredBookCover").setAttribute("aria-label", `Open ${f.title}`);
  $("featuredBookDiscover").disabled = false;
}
const openFeatured = () => { if (featuredBookOfDay) window.LibriQShowcase.open(featuredBookOfDay, $("featuredBookCover")); };
$("featuredBookDiscover")?.addEventListener("click", openFeatured);
$("featuredBookCover")?.addEventListener("click", openFeatured);

// The hero shelf (static/js/hero.js) is built from the live catalogue.
function renderArchitecturalHero(books) {
  window.LibriQShowcase?.init(books);
}
function featuredCoverUrl(book, index) {
  return window.LibriQCovers.featuredCoverData(book, index);
}

let activeBookOrigin = null;
function openBook(book, originRect = null, coverDataUrl = null) {
  activeBookOrigin = originRect?.element || document.activeElement;
  if (!book) return;
  const cover = coverDataUrl || featuredCoverUrl(book, Math.max(0, (Number(book.id)||1)-1));
  $("modalCover").innerHTML = `<img src="${cover}" alt="Cover of ${escapeHtml(book.title)}">`;
  $("modalBookTitle").textContent = book.title;
  $("modalBookAuthor").textContent = `by ${book.author} · ${book.genre}`;
  $("modalBookDescription").textContent = book.description || "Discover this title in the LibriQ collection.";
  $("modalBookAvailability").textContent = `${Number(book.available_copies)||0} copies available`;
  $("modalSelectBook").disabled = Number(book.available_copies) < 1;
  $("modalSelectBook").textContent = Number(book.available_copies) ? "Select this book ↗" : "Currently unavailable";
  $("modalSelectBook").onclick = () => {
    $("issueBookSelect").value = String(book.id);
    closeBook();
    $("circulation").scrollIntoView({behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth"});
  };
  const modal=$("bookModal");
  if(originRect){
    modal.style.setProperty("--origin-x", `${originRect.left + originRect.width/2}px`);
    modal.style.setProperty("--origin-y", `${originRect.top + originRect.height/2}px`);
    modal.classList.add("has-origin");
  } else modal.classList.remove("has-origin");
  modal.classList.add("open");
  modal.setAttribute("aria-hidden", "false");
  $("modalClose").focus();
}
function closeBook() {
  const modal=$("bookModal"); modal.classList.remove("open"); modal.setAttribute("aria-hidden", "true");
  if (activeBookOrigin?.isConnected) activeBookOrigin.focus();
  activeBookOrigin = null;
}
window.LibriQHero = { openBook, closeBook };
// Book details open in the shared catalogue modal.
$("modalClose").addEventListener("click", closeBook);
$("bookModal").addEventListener("click", e => { if (e.target === $("bookModal")) closeBook(); });
$("bookModal").addEventListener("keydown", e => {
  if (e.key === "Escape") { e.preventDefault(); closeBook(); return; }
  if (e.key !== "Tab") return;
  const focusable=[...$("bookModal").querySelectorAll('button:not([disabled]),a[href],input:not([disabled]),[tabindex]:not([tabindex="-1"])')];
  if (!focusable.length) return;
  const first=focusable[0], last=focusable[focusable.length-1];
  if (e.shiftKey && document.activeElement===first) { e.preventDefault(); last.focus(); }
  else if (!e.shiftKey && document.activeElement===last) { e.preventDefault(); first.focus(); }
});


async function loadBooks() {
  allBooks = await api("/api/books");
  const genres = [...new Set(allBooks.map(b => b.genre))].sort();
  $("genreFilter").innerHTML = '<option value="">All genres</option>' + genres.map(g => `<option>${escapeHtml(g)}</option>`).join("");
  renderBooks(allBooks);
  renderFeaturedBookOfDay(allBooks);
  // Populate the architectural hero and daily editorial feature from live catalogue records.
  renderArchitecturalHero(allBooks);
}
async function loadStats() {
  const s = await api("/api/stats");
  $("statBooks").textContent = s.total_books;
  $("statAvailable").textContent = s.available;
  $("statLoans").textContent = s.active_loans;
  $("statStudents").textContent = s.students;
}
async function loadStudents() {
  const students = await api("/api/students");
  $("studentSelect").innerHTML = students.map(s => `<option value="${s.id}">${escapeHtml(s.name)}</option>`).join("");
}
async function loadRecommendations() {
  const studentId = $("studentSelect").value || 1;
  const books = await api(`/api/recommendations/${studentId}`);
  $("recommendationGrid").innerHTML = books.length ? books.map(b => bookCard(b, true)).join("") : '<div class="empty">No recommendations yet.</div>';
}
async function loadLoans() {
  const loans = await api("/api/loans");
  $("loanList").innerHTML = loans.length ? loans.map(l => `<div class="loan-row"><span>${escapeHtml(l.book)} · ${escapeHtml(l.student)}</span><span>${l.returned ? "Returned" : "Due " + escapeHtml(l.due_date)} ${l.returned ? "" : `<button class="text-button" data-return="${l.id}">Return</button>`}</span></div>`).join("") : "No circulation records yet.";
}
async function loadAnalytics() {
  const data = await api("/api/analytics");
  const ctx = $("genreChart");
  if (chartInstance) chartInstance.destroy();
  const css = getComputedStyle(document.body);
  chartInstance = new Chart(ctx, {
    type: "doughnut",
    data: {labels: data.genres.map(x => x.genre), datasets: [{data: data.genres.map(x => x.copies), backgroundColor: ["#6B1F35","#8E2F4D","#B25570","#C98A97","#DDB0B8","#4A1424","#A26A72","#E8C7C9","#7A3A4A","#D49CA6","#9C4560"], borderWidth: 3, borderColor: css.getPropertyValue("--lq-surface").trim() || "#FCF4F2", hoverOffset: 8}]},
    options: {maintainAspectRatio:false, plugins: {legend: {position: "right", labels: {color: css.getPropertyValue("--lq-ink").trim() || "#3A2A2C", font:{family:"Inter, sans-serif", size:13}, usePointStyle:true, padding:14}}}, cutout: "64%"}
  });
}
async function loadGraph() {
  const graph = await api("/api/knowledge");
  const elements = [...graph.nodes, ...graph.edges];
  if (!window.cytoscape) {
    $("knowledgeGraph").textContent = "Knowledge graph library could not load. Check your internet connection.";
    return;
  }
  const cy = cytoscape({container: $("knowledgeGraph"), elements, style: [
    {selector:"node",style:{"background-color":"#C98A97","border-width":3,"border-color":"#FCF4F2","label":"data(label)","color":"#4A1424","font-family":"Inter, sans-serif","font-size":12,"font-weight":600,"text-wrap":"wrap","text-max-width":110,"text-valign":"bottom","text-margin-y":8,"text-background-color":"#F6E7E4","text-background-opacity":.85,"text-background-padding":2,"width":54,"height":54}},
    {selector:'node[kind = "book"]',style:{"background-color":"#6B1F35","shape":"round-rectangle","width":46,"height":62,"font-weight":500}},
    {selector:"edge",style:{"width":1.6,"line-color":"#D9AEB4","target-arrow-color":"#D9AEB4","target-arrow-shape":"triangle","arrow-scale":.9,"curve-style":"bezier","opacity":.9}},
    {selector:".faded",style:{"opacity":.14}},
    {selector:"node:selected",style:{"border-color":"#6B1F35","border-width":5}}
  ],layout:{name:"cose",padding:40,nodeRepulsion:9000,idealEdgeLength:90,animate:true,animationDuration:700}});
  const info = document.querySelector(".knowledge-note");
  cy.on("mouseover","node",e=>{const n=e.target; cy.elements().addClass("faded"); n.closedNeighborhood().removeClass("faded");});
  cy.on("mouseout","node",()=>cy.elements().removeClass("faded"));
  cy.on("tap","node",e=>{ const n=e.target; if (info) { const t=info.querySelector("h3"), p=info.querySelector("p"); if (!info.dataset.t) { info.dataset.t=t.textContent; info.dataset.p=p.textContent; } t.textContent=n.data("label"); p.textContent=`${n.data("kind")==="book"?"Book":"Topic"} · connected to ${n.neighborhood("node").length} other ${n.neighborhood("node").length===1?"entity":"entities"} in the knowledge graph.`; } });
  cy.on("tap",e=>{ if (e.target===cy && info?.dataset.t) { info.querySelector("h3").textContent=info.dataset.t; info.querySelector("p").textContent=info.dataset.p; } });
}
async function refreshAll() {
  try {
    await Promise.all([loadBooks(), loadStats(), loadStudents()]);
    await Promise.all([loadRecommendations(), loadLoans(), loadAnalytics(), loadGraph()]);
  } catch (err) {
    toast(err.message);
  }
}
async function loadRuleLibrary() {
  const host = $("ruleLibraryOutput"); if (!host) return;
  try {
    const data = await api("/api/rules");
    $("ruleCountBadge").textContent = `${data.enabled_count}/${data.count} rules enabled`;
    host.innerHTML = data.rules.map((r)=>`<article class="rule-row"><strong>R${String(r.id+1).padStart(2,"0")}</strong><code>${escapeHtml(r.head)} :- ${escapeHtml(r.body.join(", "))}</code><button class="rule-toggle ${r.enabled?"enabled":"disabled"}" data-rule-id="${r.id}" data-enabled="${r.enabled}" aria-label="${r.enabled?"Disable":"Enable"} rule ${r.id+1}">${r.enabled?"Enabled":"Disabled"}</button></article>`).join("");
  } catch (e) { host.textContent = e.message; }
}
async function evaluateModel() {
  const host=$("modelEvaluationOutput"); host.textContent="Evaluating model…";
  try { const d=await api("/api/model/evaluation",{method:"POST",body:JSON.stringify({})});
    if (d.status !== "evaluated") { host.textContent=d.message; return; }
    host.innerHTML=`<div class="metric-chips"><span>Accuracy <b>${(d.metrics.accuracy*100).toFixed(1)}%</b></span><span>Precision <b>${(d.metrics.precision*100).toFixed(1)}%</b></span><span>Recall <b>${(d.metrics.recall*100).toFixed(1)}%</b></span><span>F1 <b>${(d.metrics.f1*100).toFixed(1)}%</b></span></div><p>${escapeHtml(d.note)}</p><p>Train records: ${d.train_records} · Test records: ${d.test_records}</p><pre>${escapeHtml(JSON.stringify(d.confusion_matrix,null,2))}</pre>`;
  } catch(e) { host.textContent=e.message; }
}
async function runWhatIf() {
  const host=$("whatIfOutput"); host.textContent="Comparing reasoning scenarios…";
  try { const d=await api("/api/what-if",{method:"POST",body:JSON.stringify({first:$ ("whatIfA").value,second:$ ("whatIfB").value})});
    const render=(x)=>`<div><strong>${escapeHtml(x.query)}</strong><p>${x.results.length?x.results.map(b=>escapeHtml(b.title)).join(" · "):"No recommendation was derived."}</p><small>${x.results.length} derived result(s) · ${x.mode} chaining</small></div>`;
    host.innerHTML=render(d.first)+`<div class="scenario-diff">Shared results: ${d.shared.length} · Only in first: ${d.only_first.length} · Only in second: ${d.only_second.length}</div>`+render(d.second);
  } catch(e) { host.textContent=e.message; }
}
async function buildLearningPath() {
  const host=$("learningPathOutput"); host.textContent="Building a prerequisite-aware path…";
  try { const d=await api("/api/learning-path",{method:"POST",body:JSON.stringify({goal:$ ("learningGoal").value})});
    host.innerHTML=d.path.length?`<ol class="path-steps">${d.path.map((b,i)=>`<li><span>${i+1}</span><div><strong>${escapeHtml(b.title)}</strong><small>${escapeHtml(b.author)} · ${escapeHtml(b.genre)}</small><p>${escapeHtml(b.reason)}</p></div></li>`).join("")}</ol>`:`<p>${escapeHtml(d.message)}</p>`;
  } catch(e) { host.textContent=e.message; }
}
$("evaluateModel")?.addEventListener("click",evaluateModel);
$("runWhatIf")?.addEventListener("click",runWhatIf);
$("buildLearningPath")?.addEventListener("click",buildLearningPath);

loadRuleLibrary();
$("ruleLibraryOutput")?.addEventListener("click", async event => {
  const button = event.target.closest("[data-rule-id]"); if (!button) return;
  const enabled = button.dataset.enabled !== "true";
  try { await api("/api/rules/toggle", {method:"POST", body:JSON.stringify({id:Number(button.dataset.ruleId), enabled})}); await loadRuleLibrary(); toast(`Rule ${enabled?"enabled":"disabled"}.`); }
  catch(error) { toast(error.message); }
});

$("bookSearch").addEventListener("input", async () => {
  const q = $("bookSearch").value.toLowerCase();
  const genre = $("genreFilter").value;
  const filtered = allBooks.filter(b => (!genre || b.genre === genre) &&
    [b.title,b.author,b.genre,b.description].some(v => String(v).toLowerCase().includes(q)));
  renderBooks(filtered);
});
$("genreFilter").addEventListener("change", () => $("bookSearch").dispatchEvent(new Event("input")));
$("studentSelect").addEventListener("change", loadRecommendations);
$("refreshRecommendations").addEventListener("click", () => loadRecommendations().then(() => toast("Recommendations refreshed.")));
$("issueButton").addEventListener("click", async () => {
  try {
    const result = await api("/api/issue", {method:"POST", body:JSON.stringify({student_id:$("studentSelect").value, book_id:$("issueBookSelect").value})});
    $("issueMessage").textContent = result.message;
    toast(result.message);
    await refreshAll();
  } catch (err) { $("issueMessage").textContent = err.message; toast(err.message); }
});
async function executeKnowledgeQuery() {
  const query = $("knowledgeQuery").value.trim();
  $("queryTitle").textContent = "Running query…";
  $("queryOutput").textContent = "Checking the LibriQ knowledge records…";
  try {
    const result = await api("/api/knowledge/query", {method:"POST", body:JSON.stringify({query})});
    $("queryTitle").textContent = `${result.count ?? result.answers.length} result(s) found`;
    const rows = result.answers.map(item => item.title
      ? `<div class="query-result-row"><strong>${escapeHtml(item.title)}</strong><span>${escapeHtml(item.author)} · ${escapeHtml(item.genre)} · ${item.available} available</span></div>`
      : `<div class="query-result-row">${escapeHtml(item.answer)}</div>`).join("");
    $("queryOutput").innerHTML = `${rows || '<p>No matching facts were found. Try another query.</p>'}<p class="query-rule">Rule evaluated: ${escapeHtml(result.rule)}<br>${escapeHtml(result.explanation)}</p>`;
  } catch (err) {
    $("queryTitle").textContent = "Query needs attention";
    $("queryOutput").textContent = err.message;
  }
}
$("runQuery").addEventListener("click", executeKnowledgeQuery);
$("knowledgeQuery").addEventListener("keydown", e => { if ((e.ctrlKey || e.metaKey) && e.key === "Enter") executeKnowledgeQuery(); });
document.querySelectorAll("[data-query]").forEach(button => button.addEventListener("click", () => { $("knowledgeQuery").value = button.dataset.query; executeKnowledgeQuery(); }));

function appendChat(message, who) {
  const bubble = document.createElement("div");
  bubble.className = `chat-bubble ${who === "user" ? "user-bubble" : "bot-bubble"}`;
  bubble.textContent = message;
  $("chatMessages").appendChild(bubble);
  $("chatMessages").scrollTop = $("chatMessages").scrollHeight;
}
function appendAssistantBooks(books) {
  if (!books.length) return;
  const wrap = document.createElement("div");
  wrap.className = "assistant-book-list";
  wrap.innerHTML = books.map(book => `<article class="assistant-book"><div class="assistant-book-cover"><img src="${demoCoverData(book)}" alt="Demo cover for ${escapeHtml(book.title)}"></div><div><strong>${escapeHtml(book.title)}</strong><span>${escapeHtml(book.author)} · ${escapeHtml(book.genre)}</span><small>${book.available_copies} available · ${book.year}</small><p>${escapeHtml(book.description || "")}</p><button class="text-button" data-issue="${book.id}">Select this book ↗</button></div></article>`).join("");
  $("chatMessages").appendChild(wrap);
  $("chatMessages").scrollTop = $("chatMessages").scrollHeight;
}
async function askQbot(message) {
  appendChat(message, "user");
  const pending = document.createElement("div"); pending.className = "chat-bubble bot-bubble typing-bubble"; pending.textContent = "Q-Bot is exploring the shelves…"; $("chatMessages").appendChild(pending);
  try {
    const result = await api("/api/assistant", {method:"POST", body:JSON.stringify({message})});
    pending.remove(); appendChat(result.answer, "bot"); appendAssistantBooks(result.recommendations || []);
  } catch (err) { pending.remove(); appendChat(err.message, "bot"); }
}
$("assistantForm").addEventListener("submit", async event => { event.preventDefault(); const input = $("assistantInput"); const message = input.value.trim(); if (!message) return; input.value = ""; await askQbot(message); });
document.querySelectorAll("[data-prompt]").forEach(button => button.addEventListener("click", () => askQbot(button.dataset.prompt)));
$("addBookForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = new FormData(event.currentTarget);
  const payload = Object.fromEntries(form.entries());
  try {
    await api("/api/books", {method:"POST", body:JSON.stringify(payload)});
    $("adminMessage").textContent = "Book added to the collection.";
    event.currentTarget.reset();
    await refreshAll();
    toast("Book added successfully.");
  } catch (err) { $("adminMessage").textContent = err.message; }
});
document.addEventListener("click", async (event) => {
  const issueId = event.target.dataset.issue;
  if (issueId) {
    $("issueBookSelect").value = issueId;
    $("circulation").scrollIntoView({behavior:"smooth"});
  }
  const returnId = event.target.dataset.return;
  if (returnId) {
    try {
      const result = await api(`/api/return/${returnId}`, {method:"POST"});
      toast(result.message);
      await refreshAll();
    } catch (err) { toast(err.message); }
  }
});
$("themeToggle").addEventListener("click", () => {
  const next = document.body.dataset.theme === "dark" ? "light" : "dark";
  document.body.dataset.theme = next;
  localStorage.setItem("libriq-theme", next);
  $("themeToggle").textContent = next === "dark" ? "☀" : "☾";
  if (chartInstance) loadAnalytics();
});
const savedTheme = localStorage.getItem("libriq-theme") || "light";
document.body.dataset.theme = savedTheme;
$("themeToggle").textContent = savedTheme === "dark" ? "☀" : "☾";
refreshAll();


// KRR Studio: concept-specific demonstrations evaluated by the Flask knowledge service.
const krrModules = {
  facts: {title:"Facts, predicates & vocabulary", description:"Inspect structured facts stored in the live LibriQ catalog.", query:"show facts about Python Programming", examples:["show facts about Python Programming","show facts about Cosmos","show facts about Artificial Intelligence"]},
  production: {title:"Production rules & conflict resolution", description:"Fire catalog rules, inspect working memory and see how matching candidates are prioritized.", query:"recommend programming books", examples:["recommend programming books","recommend AI books"]},
  frames: {title:"Frames & inheritance", description:"Explore category frames, slots, instances and inherited properties.", query:"show category frames", examples:["show category frames"]},
  defaults: {title:"Default & closed-world reasoning", description:"Compare a default conclusion with current availability facts and exceptions.", query:"check default for Cosmos", examples:["check default for Cosmos","check default for The Hobbit"]},
  fol: {title:"First-order logic", description:"Evaluate bounded universal and existential statements over the current book domain.", query:"exists available book", examples:["exists available book","all books have valid copy counts"]},
  proof: {title:"Unification, resolution & Horn clauses", description:"Follow a simplified proof trace and see which catalog constants unify with a goal.", query:"prove Python Programming", examples:["prove Python Programming","prove Cosmos"]},
  chaining: {title:"Forward & backward chaining", description:"Compare data-driven inference with goal-driven proof search.", query:"trace artificial intelligence", examples:["trace artificial intelligence","trace programming"]},
  bayes: {title:"Bayesian-style recommendation", description:"Inspect evidence-weighted topic matching. Scores are illustrative, not calibrated probabilities.", query:"recommend artificial intelligence", examples:["recommend artificial intelligence","recommend science","recommend fiction"]},
  description: {title:"Description logic & subsumption", description:"Explore the TBox class hierarchy and how subclass membership implies parent-class membership.", query:"show class hierarchy", examples:["show class hierarchy"]},
  asp: {title:"Answer-set / constraint planning", description:"Preview a constrained book selection. This is a Python constraint demonstration, not a Clingo solver run.", query:"select programming books", examples:["select programming books","select science books"]},
  strips: {title:"Situation calculus & STRIPS", description:"Preview a borrowing plan, its preconditions and expected state changes without issuing a real book.", query:"plan borrowing Python Programming", examples:["plan borrowing Python Programming","plan borrowing Cosmos"]},
  hybrid: {title:"Hybrid reasoning", description:"Combine symbolic availability checks with catalog matching and transparent ranking.", query:"hybrid recommend machine learning", examples:["hybrid recommend machine learning","hybrid recommend Python"]}
};
let activeKrrModule = "facts";
function selectKrrModule(module) {
  if (!krrModules[module]) return;
  activeKrrModule = module;
  const config = krrModules[module];
  document.querySelectorAll(".krr-concept").forEach(btn => btn.classList.toggle("active", btn.dataset.module === module));
  $("krrLabTitle").textContent = config.title;
  $("krrLabDescription").textContent = config.description;
  $("krrInput").value = config.query;
  $("krrExamples").innerHTML = config.examples.map(example => `<button type="button" data-krr-example="${escapeHtml(example)}">${escapeHtml(example)}</button>`).join("");
  $("krrOutput").innerHTML = '<span style="color:#f0c8bd">Ready.</span> Run the example to inspect the live result and reasoning trace.';
}
async function runKrrLab() {
  const button = $("runKrrLab");
  const output = $("krrOutput");
  const query = $("krrInput").value.trim();
  if (!query) { output.textContent = "Enter a query or goal first."; return; }
  button.disabled = true; button.textContent = "Reasoning…";
  output.textContent = "Evaluating against the LibriQ knowledge base…";
  try {
    const data = await api("/api/krr/lab", {method:"POST", body:JSON.stringify({module:activeKrrModule, query})});
    const trace = (data.explanation || []).map((line, i) => `${i + 1}. ${line}`).join("\n");
    const results = data.results?.length ? JSON.stringify(data.results, null, 2) : "No matching result in the current catalog.";
    output.textContent = `${data.title}\n${trace}\n\nRESULTS (${data.result_count})\n${results}`;
  } catch (error) { output.textContent = `Could not run this concept: ${error.message}`; }
  finally { button.disabled = false; button.textContent = "Run concept ↗"; }
}
$("krrConceptGrid")?.addEventListener("click", event => {
  const card = event.target.closest("[data-module]");
  if (card) selectKrrModule(card.dataset.module);
});
$("krrExamples")?.addEventListener("click", event => {
  const example = event.target.closest("[data-krr-example]");
  if (example) $("krrInput").value = example.dataset.krrExample;
});
$("runKrrLab")?.addEventListener("click", runKrrLab);
$("krrInput")?.addEventListener("keydown", event => { if (event.key === "Enter") runKrrLab(); });
selectKrrModule("facts");


// Neuro-symbolic integration: neural predictions become facts for Horn-clause inference.
async function runNeuroSymbolic() {
  const button = $("runNeuro");
  const output = $("neuroOutput");
  const query = $("neuroQuery").value.trim();
  const mode = $("neuroMode").value;
  if (!query) { output.textContent = "Enter a topic first."; return; }
  button.disabled = true; button.textContent = "Training model + reasoning…";
  output.textContent = "Training the MLP on the live catalog, converting predictions into facts, and running inference…";
  try {
    const data = await api("/api/neuro-symbolic", {method:"POST", body:JSON.stringify({query, mode})});
    $("neuroTitle").textContent = `${data.results.length} recommendation(s) · ${mode} chaining`;
    const model = data.model || {};
    const recs = data.results.length ? data.results.map(book => `<article class="neuro-book"><strong>${escapeHtml(book.title)}</strong><span>${escapeHtml(book.author)} · ${escapeHtml(book.actual_genre)}</span><small>Neural prediction: ${escapeHtml(book.predicted_genre)} · confidence ${(book.confidence*100).toFixed(1)}% · ${book.available_copies} available</small></article>`).join("") : `<p>${escapeHtml(data.diagnostic)}</p>`;
    const trace = (data.trace || []).slice(0, 18).map((item, i) => `<li>${escapeHtml(JSON.stringify(item))}</li>`).join("");
    const facts = (data.sample_facts || []).slice(0, 12).map(f => `<code>${escapeHtml(JSON.stringify(f))}</code>`).join(" ");
    output.innerHTML = `<div class="neuro-summary"><b>${escapeHtml(model.model || "Neural model")}</b><span>${model.training_records || 0} catalog records · ${model.epochs || 0} epochs · ${data.rule_count} rules</span><p>${escapeHtml(model.note || "")}</p></div><h4>Derived recommendations</h4>${recs}<h4>Symbolic facts (sample)</h4><div class="neuro-facts">${facts}</div><h4>Reasoning trace</h4><ol class="neuro-trace">${trace || "<li>No rule fired for this query.</li>"}</ol><p class="neuro-diagnostic">${escapeHtml(data.diagnostic)} Knowledge base: ${data.fact_count} facts; inference derived ${data.derived_fact_count} new facts.</p>`;
  } catch (error) { $("neuroTitle").textContent = "Reasoning could not complete"; output.textContent = error.message; }
  finally { button.disabled = false; button.textContent = "Run neural + symbolic reasoning ↗"; }
}
$("runNeuro")?.addEventListener("click", runNeuroSymbolic);
$("neuroQuery")?.addEventListener("keydown", event => { if (event.key === "Enter") runNeuroSymbolic(); });

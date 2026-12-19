/* Collection: category bookshelves that glide horizontally, right to left.
   Books and covers come from the live catalogue; the render() API is unchanged. */
(() => {
  const $ = id => document.getElementById(id);
  const esc = v => String(v ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  const GLIDE_MS = 2600, PAUSE_MS = 3600, MAX_PER_SHELF = 8;
  const motion = matchMedia("(prefers-reduced-motion: reduce)");

  let slides = [], idx = 0, n = 0, track, viewport, timer = null, busy = false, hovering = false, visible = true, lastTitle = "", io = null;

  /* Group the real catalogue into shelves: big genres keep their own shelf, small ones share one. */
  function group(books) {
    const map = new Map();
    books.forEach(b => { const g = String(b.genre || "Other").trim() || "Other"; if (!map.has(g)) map.set(g, []); map.get(g).push(b); });
    const all = [...map.entries()].sort((a, b) => b[1].length - a[1].length || a[0].localeCompare(b[0]));
    const shelves = []; let bucket = [];
    const flush = () => { if (bucket.length) { shelves.push({name: bucket.map(x => x[0]).join(" & "), books: bucket.flatMap(x => x[1])}); bucket = []; } };
    all.forEach(entry => {
      if (entry[1].length >= 4) shelves.push({name: entry[0], books: entry[1]});
      else { bucket.push(entry); if (bucket.reduce((s, x) => s + x[1].length, 0) >= 4) flush(); }
    });
    flush();
    const out = [];
    shelves.forEach(s => {
      const parts = Math.ceil(s.books.length / MAX_PER_SHELF);
      for (let i = 0; i < parts; i++) out.push({name: s.name + (parts > 1 ? ` · ${i + 1}` : ""), total: s.books.length, books: s.books.slice(i * MAX_PER_SHELF, (i + 1) * MAX_PER_SHELF)});
    });
    return out;
  }

  function bookHtml(book, i, count) {
    const left = Number(book.available_copies) || 0;
    const cover = window.LibriQShowcase ? window.LibriQShowcase.coverSVG(book) : "";
    const w = [1, .96, .99, .94, 1, .97, .95, .98][(Number(book.id) || i) % 8];
    return `<button class="bs-book" type="button" data-detail="${esc(book.id)}" style="--bw:${w}" aria-label="${esc(book.title)} by ${esc(book.author)}, ${left} copies available">${cover}</button>`;
  }
  function noteHtml(book) {
    const left = Number(book.available_copies) || 0;
    const desc = String(book.description || "").trim() || `${book.genre || "Library"} reading by ${book.author || "an undisclosed author"}.`;
    return `<article class="bs-note">
      <h4>${esc(book.title)}</h4>
      <p class="bs-note-author">${esc(book.author)}${book.year ? " · " + esc(book.year) : ""}</p>
      <p class="bs-note-desc">${esc(desc)}</p>
      <p class="bs-note-stock ${left ? "in" : "out"}">${left ? left + " available" : "All copies out"}</p>
      <div class="bs-note-actions"><button class="bs-link" type="button" data-issue="${esc(book.id)}" ${left ? "" : "disabled"}>${left ? "Select this book" : "Unavailable"}</button><button class="bs-link" type="button" data-detail="${esc(book.id)}">Details</button></div>
    </article>`;
  }
  function slideHtml(s, si, clone) {
    return `<section class="bs-slide" ${clone ? 'aria-hidden="true" inert' : `aria-roledescription="slide" aria-label="${esc(s.name)}, shelf ${si + 1} of ${n}"`}>
      <header class="bs-head"><h3>${esc(s.name)}</h3><span>${s.total} ${s.total === 1 ? "BOOK" : "BOOKS"}</span></header>
      <div class="bs-shelf"><div class="bs-books" style="--n:${s.books.length}">${s.books.map((b, i) => bookHtml(b, i, s.books.length)).join("")}</div><div class="bs-board" aria-hidden="true"></div></div>
      <div class="bs-notes">${s.books.map(noteHtml).join("")}</div>
    </section>`;
  }

  function setX(animate) {
    track.style.transition = animate && !motion.matches ? `transform ${GLIDE_MS}ms cubic-bezier(.65,0,.35,1)` : "none";
    track.style.transform = `translate3d(${-idx * 100}%,0,0)`;
  }
  function updateTabs() {
    const cur = ((idx % n) + n) % n;
    document.querySelectorAll(".bs-tab").forEach((t, i) => { t.classList.toggle("is-active", i === cur); t.setAttribute("aria-current", i === cur ? "true" : "false"); });
    lastTitle = slides[cur]?.name || "";
  }
  function schedule() {
    clearTimeout(timer); timer = null;
    if (n < 2 || motion.matches || hovering || !visible || document.hidden) return;
    timer = setTimeout(() => go(1), PAUSE_MS);
  }
  /* Seamless loop: a clone of the first shelf sits after the last one; we jump back silently after reaching it. */
  function go(dir, target) {
    if (busy || n < 2) return;
    clearTimeout(timer);
    if (target != null) { idx = target; }
    else if (dir < 0 && idx === 0) { idx = n; setX(false); track.getBoundingClientRect(); idx = n - 1; }
    else idx += dir;
    busy = true; setX(true); updateTabs();
    const done = () => {
      track.removeEventListener("transitionend", onEnd); clearTimeout(fallback);
      if (idx >= n) { idx = 0; setX(false); }
      busy = false; schedule();
    };
    const onEnd = e => { if (e.target === track && e.propertyName === "transform") done(); };
    const fallback = setTimeout(done, motion.matches ? 30 : GLIDE_MS + 300);
    track.addEventListener("transitionend", onEnd);
  }

  function render(filteredBooks, allBooks) {
    const root = $("bookGrid"); if (!root) return;
    const list = filteredBooks || [];
    window.__lqAllBooks = allBooks || list;
    clearTimeout(timer); busy = false; io?.disconnect();
    const select = $("issueBookSelect");
    if (select) select.innerHTML = list.map(b => `<option value="${esc(b.id)}">${esc(b.title)} (${Number(b.available_copies) || 0} available)</option>`).join("");
    const count = $("bookCount"); if (count) count.textContent = `${list.length} ${list.length === 1 ? "title" : "titles"}`;
    if (!list.length) { root.innerHTML = `<div class="empty">No books match your search.</div>`; slides = []; n = 0; return; }

    slides = group(list); n = slides.length;
    const keep = slides.findIndex(s => s.name === lastTitle); idx = keep > -1 ? keep : 0;
    root.innerHTML = `<div class="bs-wrap" role="region" aria-roledescription="carousel" aria-label="Book collection by category">
      <div class="bs-viewport"><div class="bs-track">${slides.map((s, i) => slideHtml(s, i, false)).join("")}${n > 1 ? slideHtml(slides[0], 0, true) : ""}</div></div>
      ${n > 1 ? `<nav class="bs-nav" aria-label="Shelves"><button class="bs-arrow" type="button" data-bs="-1" aria-label="Previous shelf">←</button><div class="bs-tabs">${slides.map((s, i) => `<button class="bs-tab" type="button" data-bs-to="${i}">${esc(s.name)}</button>`).join("")}</div><button class="bs-arrow" type="button" data-bs="1" aria-label="Next shelf">→</button></nav>` : ""}
    </div>`;
    viewport = root.querySelector(".bs-viewport"); track = root.querySelector(".bs-track");
    setX(false); updateTabs();
    const wrap = root.querySelector(".bs-wrap");
    wrap.addEventListener("pointerenter", () => { hovering = true; clearTimeout(timer); });
    wrap.addEventListener("pointerleave", () => { hovering = false; schedule(); });
    wrap.addEventListener("focusin", () => { hovering = true; clearTimeout(timer); });
    wrap.addEventListener("focusout", () => { hovering = false; schedule(); });
    wrap.addEventListener("click", e => {
      const a = e.target.closest("[data-bs]"); if (a) return go(Number(a.dataset.bs));
      const t = e.target.closest("[data-bs-to]"); if (t) go(0, Number(t.dataset.bsTo));
    });
    if ("IntersectionObserver" in window) { io = new IntersectionObserver(es => { visible = es[0].isIntersecting; visible ? schedule() : clearTimeout(timer); }); io.observe(wrap); }
    schedule();
  }
  document.addEventListener("visibilitychange", () => document.hidden ? clearTimeout(timer) : schedule());
  motion.addEventListener?.("change", () => { clearTimeout(timer); if (track) setX(false); schedule(); });
  window.LibriQShelf = { render };
})();

/* LibriQ hero: bookshelf carousel + full-page book detail.
   Exposes window.LibriQShowcase.init(books) — called by app.js once the catalogue has loaded. */
(() => {
  const $ = id => document.getElementById(id);
  const esc = v => String(v ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  const reduceMotion = matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* ---------- Cover artwork (rich burgundy / mustard / rose palette) ---------- */
  const PALETTES = {
    burgundy: {bg:["#8c2142","#5e1229"], art:"#f1a995", art2:"#5e1229", ink:"#f8e8d8"},
    crimson:  {bg:["#a32d47","#701d33"], art:"#f4b8a5", art2:"#701d33", ink:"#fbeadb"},
    plum:     {bg:["#63294d","#41193a"], art:"#e8aaa0", art2:"#41193a", ink:"#f7e6da"},
    mauve:    {bg:["#7d3b50","#5a2639"], art:"#efc0b0", art2:"#5a2639", ink:"#f9eadc"},
    rose:     {bg:["#c98f89","#a96d6b"], art:"#6e1f35", art2:"#f1d6c3", ink:"#fff1e6"},
    mustard:  {bg:["#e6d49a","#cdb774"], art:"#b4623f", art2:"#7d2a3c", ink:"#6a3326"},
    sand:     {bg:["#ebdeb9","#d5c28f"], art:"#8e2a3f", art2:"#5b2a2a", ink:"#5b2a2a"},
    wine:     {bg:["#4f1830","#2f0e1f"], art:"#f0b39d", art2:"#2f0e1f", ink:"#f6e3d3"}
  };
  /* Hand-picked looks for well-known titles; everything else falls back to a genre/ID based look. */
  const DESIGNS = [
    {k:"hobbit",       pal:"rose",     motif:"mountains"},
    {k:"splendid",     pal:"mustard",  motif:"dunes"},
    {k:"little prince",pal:"plum",     motif:"planet"},
    {k:"alchemist",    pal:"sand",     motif:"pyramids"},
    {k:"silent patient",pal:"burgundy",motif:"eye"},
    {k:"sapiens",      pal:"mauve",    motif:"growth"},
    {k:"cosmos",       pal:"wine",     motif:"galaxy"},
    {k:"brief history",pal:"crimson",  motif:"blackhole"},
    {k:"atomic habits",pal:"mustard",  motif:"atom"},
    {k:"clean code",   pal:"burgundy", motif:"code"},
    {k:"deep learning",pal:"rose",     motif:"network"},
    {k:"thinking, fast",pal:"sand",    motif:"duality"}
  ];
  const FALLBACK_PALS = ["burgundy","mustard","plum","rose","sand","crimson","mauve","wine"];
  const FALLBACK_MOTIFS = ["skyline","flower","tree","dunes","galaxy","eye","mountains","network"];
  const GENRE_MOTIFS = {"Programming":["code","network","skyline"],"Artificial Intelligence":["network","duality","eye"],"Computer Science":["network","skyline","code"],"Data Science":["growth","network","galaxy"],"Science":["galaxy","atom","blackhole"],"Fiction":["mountains","dunes","planet","pyramids"],"Personal Development":["atom","tree","growth"],"History":["growth","pyramids","tree"],"Psychology":["duality","eye","tree"],"Design":["flower","skyline","duality"],"Business":["skyline","growth","tree"]};

  function designFor(book) {
    const t = String(book.title || "").toLowerCase();
    const hit = DESIGNS.find(d => t.includes(d.k));
    if (hit) return hit;
    const id = Number(book.id) || 1;
    const set = GENRE_MOTIFS[book.genre] || FALLBACK_MOTIFS;
    return {pal: FALLBACK_PALS[(id * 3 + 1) % FALLBACK_PALS.length], motif: set[id % set.length]};
  }

  // Each motif is drawn inside a 280 x 190 box whose floor is y=190.
  const MOTIFS = {
    skyline: (p,u) => {
      const h=[78,128,66,150,104,138,86,70], w=28, gap=6;
      const bars=h.map((hh,i)=>`<rect x="${i*(w+gap)+4}" y="${190-hh}" width="${w}" height="${hh}" fill="${p.art}"/><rect x="${i*(w+gap)+4}" y="${190-hh}" width="${w}" height="${hh}" fill="url(#win${u})"/>`).join("");
      return `<defs><pattern id="win${u}" width="9" height="13" patternUnits="userSpaceOnUse" x="6" y="2"><rect x="0" y="2" width="4" height="6" fill="${p.art2}" opacity=".55"/></pattern></defs>${bars}<circle cx="236" cy="26" r="15" fill="${p.art}" opacity=".95"/>`;
    },
    mountains: p => `<polygon points="6,190 104,34 202,190" fill="${p.art}"/><polygon points="104,34 132,80 112,72 98,92 84,70 76,78" fill="${p.art2}" opacity=".5"/><polygon points="120,190 202,62 280,190" fill="${p.art}" opacity=".78"/><circle cx="236" cy="34" r="16" fill="${p.art2}" opacity=".9"/><ellipse cx="120" cy="196" rx="150" ry="26" fill="${p.art}"/><circle cx="116" cy="170" r="15" fill="${p.art2}"/><circle cx="116" cy="170" r="9" fill="none" stroke="${p.art}" stroke-width="2"/>`,
    dunes: p => `<circle cx="140" cy="84" r="40" fill="${p.art2}" opacity=".9"/><path d="M0 140 Q60 82 128 128 T280 112 V190 H0Z" fill="${p.art}" opacity=".85"/><path d="M0 168 Q82 116 160 158 T280 150 V190 H0Z" fill="${p.art}"/><path d="M0 184 Q90 150 180 180 T280 176 V190 H0Z" fill="${p.art2}" opacity=".45"/>`,
    planet: p => `<circle cx="140" cy="262" r="110" fill="${p.art}"/><path d="M60 214 Q140 170 220 214" fill="none" stroke="${p.art2}" stroke-opacity=".35" stroke-width="3"/><circle cx="140" cy="132" r="9" fill="${p.art}"/><path d="M140 141 L128 164 H152Z" fill="${p.art}"/><path d="M150 148 q22 -12 30 4" fill="none" stroke="${p.art}" stroke-width="3" stroke-linecap="round"/><path d="M56 46v14M49 53h14M232 80v12M226 86h12M206 24v10M201 29h10M92 100v10M87 105h10M30 130v10M25 135h10" stroke="${p.art}" stroke-width="2" stroke-linecap="round"/><circle cx="78" cy="30" r="3" fill="${p.art}"/><circle cx="252" cy="130" r="3" fill="${p.art}"/>`,
    pyramids: p => `<circle cx="140" cy="86" r="48" fill="none" stroke="${p.art}" stroke-width="3"/><circle cx="140" cy="86" r="30" fill="${p.art}" opacity=".9"/><polygon points="20,190 112,92 204,190" fill="${p.art}" opacity=".9"/><polygon points="112,92 204,190 112,190" fill="${p.art2}" opacity=".35"/><polygon points="140,190 214,116 280,190" fill="${p.art}" opacity=".7"/><path d="M0 184 Q70 166 140 182 T280 178 V190 H0Z" fill="${p.art2}" opacity=".55"/><path d="M140 14 l4 9 10 1 -8 7 3 10 -9-5 -9 5 3-10 -8-7 10-1z" fill="${p.art}"/>`,
    eye: p => `<path d="M14 98 Q140 6 266 98 Q140 190 14 98Z" fill="none" stroke="${p.art}" stroke-width="3"/><circle cx="140" cy="98" r="44" fill="${p.art}"/><circle cx="140" cy="98" r="22" fill="${p.art2}"/><circle cx="150" cy="88" r="7" fill="${p.art}"/><path d="M60 52 L48 32M100 34 L94 12M140 28 V4M180 34 L186 12M220 52 L232 32" stroke="${p.art}" stroke-width="3" stroke-linecap="round"/>`,
    growth: p => {
      const pts=[[26,168,8],[68,148,11],[112,122,14],[154,92,18],[194,60,23],[232,30,29]];
      return `<path d="M20 176 Q130 150 240 24" fill="none" stroke="${p.art}" stroke-opacity=".5" stroke-width="2" stroke-dasharray="3 6"/>`+pts.map(([x,y,r])=>`<circle cx="${x}" cy="${y}" r="${r}" fill="${p.art}"/>`).join("")+`<path d="M10 188H270" stroke="${p.art}" stroke-width="2"/>`;
    },
    galaxy: p => `<g transform="translate(140 95)"><ellipse rx="128" ry="44" transform="rotate(-24)" fill="none" stroke="${p.art}" stroke-width="2.5"/><ellipse rx="100" ry="30" transform="rotate(-24)" fill="none" stroke="${p.art}" stroke-width="2" opacity=".75"/><ellipse rx="70" ry="18" transform="rotate(-24)" fill="none" stroke="${p.art}" stroke-width="2" opacity=".55"/><circle r="15" fill="${p.art}"/></g><g fill="${p.art}"><circle cx="40" cy="40" r="2.5"/><circle cx="230" cy="168" r="2.5"/><circle cx="244" cy="36" r="3"/><circle cx="26" cy="150" r="2"/><circle cx="190" cy="14" r="2"/><circle cx="90" cy="176" r="2.5"/></g><path d="M64 20v12M58 26h12M214 124v12M208 130h12" stroke="${p.art}" stroke-width="2" stroke-linecap="round"/>`,
    blackhole: p => `<circle cx="140" cy="95" r="76" fill="none" stroke="${p.art}" stroke-width="1.5" opacity=".45"/><circle cx="140" cy="95" r="58" fill="none" stroke="${p.art}" stroke-width="1.5" opacity=".65"/><circle cx="140" cy="95" r="36" fill="${p.art2}"/><ellipse cx="140" cy="95" rx="126" ry="26" transform="rotate(-14 140 95)" fill="none" stroke="${p.art}" stroke-width="7"/><path d="M104 95a36 36 0 0 1 72 0" fill="none" stroke="${p.art}" stroke-width="3"/><circle cx="252" cy="62" r="5" fill="${p.art}"/><circle cx="30" cy="132" r="4" fill="${p.art}"/>`,
    atom: p => `<g transform="translate(140 95)" fill="none" stroke="${p.art}" stroke-width="3"><ellipse rx="112" ry="38"/><ellipse rx="112" ry="38" transform="rotate(60)"/><ellipse rx="112" ry="38" transform="rotate(120)"/></g><circle cx="140" cy="95" r="16" fill="${p.art2}"/><circle cx="140" cy="95" r="9" fill="${p.art}"/><circle cx="252" cy="95" r="8" fill="${p.art2}"/><circle cx="84" cy="46" r="8" fill="${p.art2}"/><circle cx="196" cy="144" r="8" fill="${p.art2}"/>`,
    code: p => `<text x="140" y="108" text-anchor="middle" font-family="'Cormorant Garamond',Georgia,serif" font-weight="600" font-size="104" fill="${p.art}">&lt;/&gt;</text><g fill="${p.art}" opacity=".85"><rect x="44" y="136" width="120" height="8" rx="4"/><rect x="64" y="154" width="150" height="8" rx="4"/><rect x="44" y="172" width="92" height="8" rx="4"/></g>`,
    network: p => {
      const L=[[40,[40,95,150]],[110,[22,68,122,168]],[180,[40,95,150]],[245,[68,122]]];
      let lines="",nodes="";
      for(let i=0;i<L.length-1;i++) L[i][1].forEach(a=>L[i+1][1].forEach(b=>{lines+=`<line x1="${L[i][0]}" y1="${a}" x2="${L[i+1][0]}" y2="${b}"/>`;}));
      L.forEach(([x,ys])=>ys.forEach(y=>{nodes+=`<circle cx="${x}" cy="${y}" r="11"/>`;}));
      return `<g stroke="${p.art}" stroke-opacity=".5" stroke-width="1.6">${lines}</g><g fill="${p.art}">${nodes}</g><g fill="${p.art2}"><circle cx="110" cy="68" r="4"/><circle cx="180" cy="95" r="4"/></g>`;
    },
    duality: p => `<circle cx="104" cy="95" r="66" fill="${p.art}" opacity=".9"/><circle cx="176" cy="95" r="66" fill="${p.art2}" opacity=".85"/><path d="M140 41 a66 66 0 0 1 0 108 a66 66 0 0 1 0 -108Z" fill="${p.ink||p.art}" opacity=".55"/><path d="M104 95 V58M104 95 L128 106" stroke="${p.art2}" stroke-width="4" stroke-linecap="round"/><circle cx="176" cy="95" r="5" fill="${p.art}"/>`,
    flower: p => `<path d="M140 190 V92" stroke="${p.art}" stroke-width="4" stroke-linecap="round"/><path d="M140 150 q-46 -6 -52 -42 q40 -2 52 42Z M140 134 q46 -6 52 -42 q-40 -2 -52 42Z" fill="${p.art}" opacity=".85"/><circle cx="140" cy="70" r="36" fill="none" stroke="${p.art}" stroke-width="3"/><circle cx="140" cy="70" r="22" fill="none" stroke="${p.art}" stroke-width="3"/><circle cx="140" cy="70" r="8" fill="${p.art}"/><circle cx="60" cy="60" r="12" fill="none" stroke="${p.art}" stroke-width="3"/><circle cx="224" cy="52" r="10" fill="none" stroke="${p.art}" stroke-width="3"/><path d="M60 72v52M224 62v58" stroke="${p.art}" stroke-width="3"/>`,
    tree: p => `<circle cx="140" cy="62" r="46" fill="${p.art}"/><circle cx="102" cy="88" r="34" fill="${p.art}"/><circle cx="178" cy="88" r="34" fill="${p.art}"/><rect x="133" y="108" width="14" height="76" fill="${p.art}"/><path d="M140 140 L112 112M140 128 L168 100" stroke="${p.art2}" stroke-width="3" opacity=".55"/><ellipse cx="140" cy="188" rx="90" ry="6" fill="${p.art}" opacity=".7"/>`
  };

  function shortTitle(t) { return String(t || "LibriQ").split(/[:—–]/)[0].trim(); }
  function wrap(text, limit) {
    const lines=[]; let cur="";
    text.split(/\s+/).forEach(w => { if (cur && (cur+" "+w).length > limit) { lines.push(cur); cur=w; } else cur=(cur+" "+w).trim(); });
    if (cur) lines.push(cur);
    return lines;
  }
  function shortAuthor(a) {
    const first = String(a || "LibriQ Collection").split(/\s+and\s+|,|&/)[0].trim();
    return (/ et al/i.test(a || "") ? first.replace(/ et al\.?/i,"") : first).toUpperCase().slice(0,26);
  }

  let coverSeq = 0;
  function coverSVG(book) {
    const u = ++coverSeq;
    const d = designFor(book), p = PALETTES[d.pal];
    let lines = wrap(shortTitle(book.title), 12);
    if (lines.length > 4) lines = wrap(shortTitle(book.title), 16).slice(0,4);
    const longest = Math.max(...lines.map(l => l.length));
    const fs = Math.max(34, Math.min(64, Math.floor(330 / (longest * 0.5))));
    const lh = fs * 1.04;
    const y0 = 86 + fs * 0.78 + (lines.length < 3 ? 8 : 0);
    const titleSvg = lines.map((l,i) => `<text x="200" y="${y0 + i*lh}" text-anchor="middle" font-family="'Cormorant Garamond',Georgia,serif" font-weight="600" font-size="${fs}" fill="${p.ink}">${esc(l)}</text>`).join("");
    const plusY = Math.min(288, y0 + (lines.length-1)*lh + 36);
    const art = (MOTIFS[d.motif] || MOTIFS.skyline)({...p, ink:p.ink}, u);
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 600" role="img" aria-label="Cover of ${esc(book.title)}" preserveAspectRatio="xMidYMid slice">
<defs><linearGradient id="bg${u}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="${p.bg[0]}"/><stop offset="1" stop-color="${p.bg[1]}"/></linearGradient><clipPath id="clip${u}"><rect width="280" height="190"/></clipPath></defs>
<rect width="400" height="600" fill="url(#bg${u})"/>
<rect x="16" y="16" width="368" height="568" fill="none" stroke="${p.ink}" stroke-opacity=".38" stroke-width="1.5"/>
<path d="M200 56v18M191 65h18" stroke="${p.ink}" stroke-width="2" stroke-linecap="round" opacity=".85"/>
${titleSvg}
<path d="M200 ${plusY-9}v18M191 ${plusY}h18" stroke="${p.ink}" stroke-width="2" stroke-linecap="round" opacity=".85"/>
<g transform="translate(60 308)"><g clip-path="url(#clip${u})">${art}</g></g>
<path d="M62 508H338M92 515H308" stroke="${p.ink}" stroke-opacity=".6" stroke-width="1.5"/>
<text x="200" y="552" text-anchor="middle" font-family="'Cormorant Garamond',Georgia,serif" font-weight="700" font-size="19" letter-spacing="3.2" fill="${p.ink}">${esc(shortAuthor(book.author))}</text>
</svg>`;
  }

  /* ---------- Carousel ---------- */
  const PREFERRED = DESIGNS.map(d => d.k);
  const BASE = {cw:264, ch:396, sw:176, sh:264, gap:12};
  let books = [], active = 0, els = [], overlayOpen = false, ready = false;
  let shelf, track, captionMeta, caption;

  function pickBooks(all) {
    const chosen = [];
    PREFERRED.forEach(k => { const b = all.find(x => String(x.title||"").toLowerCase().includes(k)); if (b && !chosen.includes(b)) chosen.push(b); });
    // Pad with other catalogue books so the shelf always has enough titles.
    all.forEach(b => { if (chosen.length < 9 && !chosen.includes(b)) chosen.push(b); });
    return chosen;
  }

  function signedOffset(j) {
    const n = books.length;
    let d = ((j - active) % n + n) % n;
    if (d > n/2) d -= n;
    return d;
  }

  function layout() {
    if (!els.length) return;
    const W = shelf.clientWidth;
    const rad = W >= 1000 ? 3 : W >= 640 ? 2 : 1;
    const need = BASE.cw + 2*rad*(BASE.sw + BASE.gap);
    const s = Math.min(1, (W - 16) / (need * (rad === 3 ? 1.06 : 1.02)));
    shelf.style.height = Math.round((BASE.ch + 10) * s + 84) + "px";
    const trackH = track.clientHeight;
    els.forEach((el, j) => {
      const d = signedOffset(j), a = Math.abs(d);
      if (a > rad + 1 || books.length < 2 && d !== 0) { el.classList.add("is-hidden"); el.style.transform = `translateX(${d>0?"":"-"}${W}px)`; return; }
      el.classList.remove("is-hidden");
      const center = d === 0;
      const shrink = center ? 1 : 1 - 0.035 * (a - 1);
      const w = (center ? BASE.cw : BASE.sw * shrink) * s;
      const h = (center ? BASE.ch : BASE.sh * shrink) * s;
      const off = center ? 0 : Math.sign(d) * (BASE.cw/2 + BASE.gap + (a-1)*(BASE.sw+BASE.gap) + BASE.sw/2) * s;
      el.style.width = w + "px"; el.style.height = h + "px";
      el.style.transform = `translateX(${off - w/2}px) translateY(${center ? -10*s : 0}px)`;
      el.style.zIndex = String(20 - a);
      el.style.opacity = a > rad ? "0" : "1";
      el.style.filter = center ? "none" : `brightness(${1 - 0.045*(a-1)}) saturate(.96)`;
      el.classList.toggle("is-center", center);
      el.tabIndex = center ? 0 : -1;
      el.setAttribute("aria-hidden", a > rad ? "true" : "false");
    });
    updateCaption();
  }

  function updateCaption() {
    const b = books[active]; if (!b) return;
    captionMeta.textContent = `${b.author || "LibriQ Collection"} / ${b.year || ""}`.replace(/ \/ $/, "");
  }

  function go(delta, user) {
    if (!books.length) return;
    active = ((active + delta) % books.length + books.length) % books.length;
    caption.classList.add("is-swapping");
    setTimeout(() => { updateCaption(); caption.classList.remove("is-swapping"); }, 180);
    layout();
    if (user) restart();
  }
  function goTo(j) {
    const d = signedOffset(j); if (d === 0) return;
    go(d, true);
  }

  function restart() {}

  function buildShelf() {
    shelf = $("lqShelf"); track = $("lqTrack"); caption = $("lqCaption"); captionMeta = $("lqCaptionMeta");
    track.innerHTML = books.map((b, j) => `<button class="lq-book is-hidden" type="button" data-j="${j}" aria-label="${esc(b.title)} by ${esc(b.author)}">${coverSVG(b)}</button>`).join("");
    els = [...track.querySelectorAll(".lq-book")];
    // Place without animating on first paint.
    els.forEach(e => e.style.transition = "none");
    layout();
    requestAnimationFrame(() => requestAnimationFrame(() => els.forEach(e => e.style.transition = "")));

    els.forEach(el => el.addEventListener("click", ev => {
      if (shelf._dragged) { ev.preventDefault(); return; }
      const j = Number(el.dataset.j);
      if (j === active) openDetail(books[j], el); else goTo(j);
    }));
    $("lqPrev").addEventListener("click", () => go(-1, true));
    $("lqNext").addEventListener("click", () => go(1, true));
    shelf.addEventListener("keydown", e => {
      if (e.key === "ArrowLeft") { e.preventDefault(); go(-1, true); }
      else if (e.key === "ArrowRight") { e.preventDefault(); go(1, true); }
    });

    // swipe / drag
    let sx = null;
    shelf.addEventListener("pointerdown", e => { if (e.target.closest(".lq-arrow")) return; sx = e.clientX; shelf._dragged = false; });
    window.addEventListener("pointerup", e => {
      if (sx === null) return;
      const dx = e.clientX - sx; sx = null;
      if (Math.abs(dx) > 45) { shelf._dragged = true; go(dx < 0 ? 1 : -1, true); setTimeout(() => shelf._dragged = false, 60); }
    });

    initCursor();
    let rz; window.addEventListener("resize", () => { clearTimeout(rz); rz = setTimeout(layout, 80); });
  }

  function initCursor() {
    if (!matchMedia("(hover: hover) and (pointer: fine)").matches) return;
    const cur = $("lqCursor"); shelf.classList.add("has-cursor");
    let tx = 0, ty = 0, x = 0, y = 0, raf = null;
    const tick = () => { x += (tx - x) * .22; y += (ty - y) * .22; cur.style.transform = `translate(${x}px,${y}px)`; raf = Math.hypot(tx-x, ty-y) > .3 ? requestAnimationFrame(tick) : null; };
    shelf.addEventListener("pointermove", e => {
      const r = shelf.getBoundingClientRect(); tx = e.clientX - r.left; ty = e.clientY - r.top;
      if (!cur.classList.contains("is-visible")) { x = tx; y = ty; cur.classList.add("is-visible"); }
      const book = e.target.closest(".lq-book");
      const on = !!book && !book.classList.contains("is-hidden");
      cur.classList.toggle("is-active", on);
      cur.textContent = on ? (book.classList.contains("is-center") ? "OPEN" : "VIEW") : "";
      if (!raf) raf = requestAnimationFrame(tick);
    });
    shelf.addEventListener("pointerleave", () => { cur.classList.remove("is-visible", "is-active"); cur.textContent = ""; });
    shelf.addEventListener("pointerdown", () => cur.classList.remove("is-active"));
  }

  /* ---------- Detail page ---------- */
  let originEl = null;
  function openDetail(book, fromEl) {
    const dlg = $("lqDetail"); if (!book || !dlg) return;
    originEl = fromEl || document.activeElement;
    overlayOpen = true;
    const copies = Number(book.available_copies) || 0, total = Number(book.total_copies) || copies;
    const siblings = (window.__lqAllBooks || []).filter(x => x.genre === book.genre && x.id !== book.id).length;
    $("lqDetailGenre").textContent = book.genre || "Library";
    $("lqDetailTitle").textContent = book.title;
    $("lqDetailAuthor").textContent = book.author ? `by ${book.author}` : "";
    $("lqDetailRating").hidden = !(Number(book.rating) > 0);
    if (Number(book.rating) > 0) $("lqDetailRating").textContent = `★ ${Number(book.rating).toFixed(1)}`;
    $("lqDetailDesc").textContent = book.description || "A title from the LibriQ collection.";
    $("lqDetailOverview").textContent = `${book.title} is a ${(book.genre || "general").toLowerCase()} title by ${book.author || "an unlisted author"}${book.year ? `, published in ${book.year}` : ""}. It is part of the LibriQ collection${siblings ? `, alongside ${siblings} other ${book.genre} ${siblings === 1 ? "title" : "titles"}` : ""}, and can be borrowed for 14 days when copies are on the shelf.`;
    $("lqFacts").innerHTML = [
      ["Category", book.genre || "—"],
      ["Published", book.year || "—"],
      ["Availability", copies > 0 ? "Available now" : "All copies out"],
      ["Copies", `${copies} of ${total} on the shelf`]
    ].map(([k, v]) => `<div><dt>${esc(k)}</dt><dd class="${k === "Availability" ? (copies > 0 ? "ok" : "out") : ""}">${esc(v)}</dd></div>`).join("");
    $("lqDetailCover").innerHTML = coverSVG(book);
    const borrow = $("lqBorrow");
    borrow.disabled = copies < 1;
    borrow.textContent = copies < 1 ? "Currently unavailable" : "Borrow this book";
    borrow.onclick = () => { const sel = $("issueBookSelect"); if (sel) sel.value = String(book.id); closeDetail(); scrollTo_("circulation"); };
    $("lqSimilar").onclick = () => {
      const g = $("genreFilter"); if (g) { g.value = book.genre || ""; g.dispatchEvent(new Event("change")); }
      closeDetail(); scrollTo_("catalog");
    };
    dlg.classList.add("is-open"); dlg.setAttribute("aria-hidden", "false");
    document.body.style.overflow = "hidden";
    $("lqDetailClose").focus({preventScroll: true});
    dlg.scrollTop = 0;
    requestAnimationFrame(() => {
      dlg.classList.add("is-in");
      flip($("lqDetailCover"), originEl, true);
    });
  }
  function closeDetail() {
    const dlg = $("lqDetail"); if (!dlg.classList.contains("is-open")) return;
    const cover = $("lqDetailCover");
    const finish = () => {
      dlg.classList.remove("is-open", "is-in"); dlg.setAttribute("aria-hidden", "true");
      document.body.style.overflow = ""; overlayOpen = false;
      if (originEl && originEl.isConnected) originEl.focus({preventScroll: true});
    };
    dlg.classList.remove("is-in");
    if (reduceMotion) return finish();
    const a = flip(cover, originEl && originEl.isConnected ? originEl : null, false);
    setTimeout(finish, a ? 380 : 320);
  }
  // Shared-element transition between the shelf book and the big cover.
  function flip(cover, from, opening) {
    if (reduceMotion || !from || !cover.animate) return null;
    const a = from.getBoundingClientRect(), b = cover.getBoundingClientRect();
    if (!a.width || !b.width) return null;
    const dx = (a.left + a.width/2) - (b.left + b.width/2), dy = (a.top + a.height/2) - (b.top + b.height/2);
    const s = a.width / b.width;
    const small = `translate(${dx}px,${dy}px) scale(${s})`;
    return cover.animate(opening ? [{transform: small, opacity: .9}, {transform: "none", opacity: 1}] : [{transform: "none", opacity: 1}, {transform: small, opacity: .6}],
      {duration: opening ? 700 : 360, easing: "cubic-bezier(.2,.8,.2,1)", fill: "both"});
  }
  function scrollTo_(id) { const el = $(id); if (el) el.scrollIntoView({behavior: reduceMotion ? "auto" : "smooth"}); }

  function initOverlay() {
    const dlg = $("lqDetail"); if (!dlg || dlg._init) return; dlg._init = true;
    $("lqDetailClose").addEventListener("click", closeDetail);
    dlg.addEventListener("keydown", e => {
      if (e.key === "Escape") { e.preventDefault(); closeDetail(); return; }
      if (e.key !== "Tab") return;
      const f = [...dlg.querySelectorAll("button:not([disabled])")];
      if (!f.length) return;
      const first = f[0], last = f[f.length-1];
      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
    });
  }

  function init(all) {
    if (ready || !Array.isArray(all) || !all.length) return;
    window.__lqAllBooks = all;
    ready = true;
    books = pickBooks(all);
    const splendid = books.findIndex(b => /splendid/i.test(b.title));
    active = splendid > -1 ? splendid : 0;
    initOverlay();
    buildShelf();
  }
  function setAll(all) { window.__lqAllBooks = all; }
  window.LibriQShowcase = { init, coverSVG, open: (book, el) => openDetail(book, el), setAll };
})();

/* Site-wide polish: book details from any card, and the active navigation tab. */
(() => {
  document.addEventListener("click", e => {
    const btn = e.target.closest("[data-detail]"); if (!btn) return;
    const book = (window.__lqAllBooks || []).find(b => String(b.id) === btn.dataset.detail);
    if (book && window.LibriQShowcase) window.LibriQShowcase.open(book, btn.closest(".book-card")?.querySelector(".book-card-cover") || btn);
  });

  const links = [...document.querySelectorAll("#mainNav a")];
  const map = new Map(links.map(a => [a.getAttribute("href").slice(1), a]));
  // Sections that belong to a nav tab even though they have their own anchor.
  const parent = {about: "home", featuredBookDay: "home", circulation: "catalog", "learning-paths": "recommendations", "neuro-symbolic": "reasoning", "ai-research-lab": "reasoning", admin: "analytics"};
  function setActive(id) {
    const key = map.has(id) ? id : parent[id];
    links.forEach(a => { const on = map.get(key) === a; a.classList.toggle("active", on); on ? a.setAttribute("aria-current", "true") : a.removeAttribute("aria-current"); });
  }
  const sections = [...document.querySelectorAll("main > section[id]")];
  function spy() {
    const y = window.scrollY + 140; let cur = sections[0]?.id;
    sections.forEach(s => { if (s.offsetTop <= y) cur = s.id; });
    setActive(cur);
  }
  let t; window.addEventListener("scroll", () => { cancelAnimationFrame(t); t = requestAnimationFrame(spy); }, {passive: true});
  spy();
})();

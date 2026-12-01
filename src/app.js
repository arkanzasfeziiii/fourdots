(() => {
  const d = document, root = d.documentElement;
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;

  // hero intro: start once fonts are in (or after 1.2s at worst)
  const ready = () => root.classList.add("is-ready");
  if (d.fonts && d.fonts.ready) Promise.race([d.fonts.ready, new Promise(r => setTimeout(r, 1200))]).then(ready);
  else ready();
  d.querySelectorAll(".hero__logo #wordmark path").forEach((p, i) => p.style.setProperty("--i", i));

  // header: solid after hero, hides on scroll-down, returns on scroll-up
  const nav = d.querySelector(".nav");
  if (nav) {
    let last = scrollY, ticking = false;
    const upd = () => {
      const y = scrollY;
      nav.classList.toggle("is-solid", y > 40);
      nav.classList.toggle("is-hidden", y > 500 && y > last + 4);
      if (y < last - 4) nav.classList.remove("is-hidden");
      last = y; ticking = false;
    };
    addEventListener("scroll", () => { if (!ticking) { requestAnimationFrame(upd); ticking = true; } }, { passive: true });
    upd();
  }

  // reveal on scroll
  const rv = d.querySelectorAll(".rv");
  if ("IntersectionObserver" in window && !reduce) {
    const io = new IntersectionObserver(es => es.forEach(e => {
      if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); }
    }), { rootMargin: "0px 0px -8% 0px", threshold: 0.08 });
    rv.forEach(el => io.observe(el));
  } else rv.forEach(el => el.classList.add("in"));

  // menu tabs: jump to category + scroll-spy
  const tabs = [...d.querySelectorAll(".tab")];
  const cats = tabs.map(t => d.getElementById(t.dataset.target)).filter(Boolean);
  const select = id => tabs.forEach(t => {
    const on = t.dataset.target === id;
    t.setAttribute("aria-selected", on);
    if (on && t.parentElement.scrollWidth > t.parentElement.clientWidth)
      t.parentElement.scrollTo({ left: t.offsetLeft - t.parentElement.clientWidth / 2 + t.clientWidth / 2, behavior: reduce ? "auto" : "smooth" });
  });
  tabs.forEach(t => t.addEventListener("click", () => {
    const el = d.getElementById(t.dataset.target);
    if (el) el.scrollIntoView({ behavior: reduce ? "auto" : "smooth" });
    select(t.dataset.target);
  }));
  if (cats.length && "IntersectionObserver" in window) {
    const spy = new IntersectionObserver(es => es.forEach(e => e.isIntersecting && select(e.target.id)),
      { rootMargin: "-45% 0px -50% 0px" });
    cats.forEach(c => spy.observe(c));
  }

  // copy address
  d.querySelectorAll("[data-copy]").forEach(b => b.addEventListener("click", async () => {
    try { await navigator.clipboard.writeText(b.dataset.copy); } catch (_) {
      const t = d.createElement("textarea"); t.value = b.dataset.copy; d.body.appendChild(t); t.select();
      try { d.execCommand("copy"); } catch (__) {} t.remove();
    }
    const label = b.querySelector("span"), old = label.textContent;
    b.classList.add("ok"); label.textContent = "کپی شد";
    setTimeout(() => { b.classList.remove("ok"); label.textContent = old; }, 1800);
  }));

  // gentle parallax on the hero pattern
  const pat = d.querySelector(".hero__pattern");
  if (pat && !reduce) addEventListener("scroll", () => {
    const y = scrollY; if (y < innerHeight * 1.2) pat.style.transform = `translate3d(0,${y * 0.25}px,0)`;
  }, { passive: true });
})();

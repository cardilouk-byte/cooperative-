// Compteurs animes + calculateur de pret + micro-interactions (leger, sans dependance)
document.addEventListener('DOMContentLoaded', () => {
  // Compteurs animes (IntersectionObserver, respectueux des perfs)
  const counters = document.querySelectorAll('.counter');
  const io = new IntersectionObserver((entries) => {
    entries.forEach(e => {
      if (!e.isIntersecting) return;
      io.unobserve(e.target);
      const el = e.target, target = parseFloat(el.dataset.target || 0);
      const t0 = performance.now(), dur = 1400;
      const fmt = n => n.toLocaleString('fr-HT', { maximumFractionDigits: 2 });
      const step = (t) => {
        const p = Math.min((t - t0) / dur, 1);
        el.textContent = fmt(target * (1 - Math.pow(1 - p, 3)));
        if (p < 1) requestAnimationFrame(step);
      };
      requestAnimationFrame(step);
    });
  }, { threshold: 0.4 });
  counters.forEach(c => io.observe(c));

  // Calculateur de pret (mensualite amortie)
  const amount = document.getElementById('calc-amount');
  if (amount) {
    const rate = document.getElementById('calc-rate'), term = document.getElementById('calc-term'),
          out = document.getElementById('calc-result');
    const update = () => {
      const P = parseFloat(amount.value) || 0, r = (parseFloat(rate.value) || 0) / 100 / 12,
            n = parseInt(term.value) || 0;
      if (!P || !n) { out.textContent = '-'; return; }
      const m = r === 0 ? P / n : P * r * Math.pow(1 + r, n) / (Math.pow(1 + r, n) - 1);
      out.textContent = m.toLocaleString('fr-HT', { maximumFractionDigits: 2 }) + ' HTG';
    };
    [amount, rate, term].forEach(i => i.addEventListener('input', update));
  }

  // Generation d'un device_id stable (device management)
  if (!document.cookie.includes('device_id=')) {
    const id = crypto.randomUUID();
    document.cookie = 'device_id=' + id + '; max-age=31536000; path=/; SameSite=Lax';
    const hid = document.querySelector('input[name=device_id]');
    if (hid) hid.value = id;
  }
});

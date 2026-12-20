// Animated contour lines on a separate layer so motion never redraws the map.
(() => {
  const canvas = document.getElementById("water");
  const ctx = canvas.getContext("2d");
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  let w, h, time = 0, last = 0, frame;
  function paint() {
    ctx.clearRect(0, 0, w, h);
    for (let band = 0; band < 3; band++) {
      const y = h * (.11 + band * .37);
      for (let line = 0; line < 29; line++) {
        const t = line / 28;
        ctx.beginPath();
        for (let x = -10; x < w + 12; x += 10) {
          const p = x / Math.max(700, w);
          const wave = Math.sin(8*p + 2*t + time + band*2.1) * (56 + 24*t)
            + Math.cos(14*p - time*.63 + t + band) * 21
            + Math.sin(4*p - 1.4*time + 3*t) * 39;
          ctx.lineTo(x, y + wave + (t-.5)*h*.31);
        }
        ctx.lineWidth = line%7 ? 1 : 1.6;
        ctx.strokeStyle = 'rgba(87,205,255,' + (.025 + .22*Math.sin(Math.PI*t)**2) + ')';
        ctx.stroke();
      }
    }
  }
  function animate(now) {
    if (now-last >= 40) {
      time += Math.min(100,now-last) * .00036;
      last = now;
      paint();
    }
    frame = requestAnimationFrame(animate);
  }
  function reset() {
    cancelAnimationFrame(frame);
    w = canvas.width = window.innerWidth;
    h = canvas.height = window.innerHeight;
    paint();
    if (!reduced.matches && !document.hidden) frame = requestAnimationFrame(animate);
  }
  window.addEventListener("resize",reset);
  document.addEventListener("visibilitychange",reset);
  reduced.addEventListener("change",reset);
  reset();
})();

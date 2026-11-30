const TAU = Math.PI * 2;

// Contours depict the instrument at rest. Only samples from Web Audio modulate it.
export class SignalInstrument {
  constructor(canvas) {
    this.canvas = canvas;
    this.context = canvas.getContext("2d");
    this.analyser = null;
    this.samples = null;
    this.reduced = matchMedia("(prefers-reduced-motion: reduce)");
    this.frame = 0;
    this.resize = new ResizeObserver(() => this.draw(0));
    this.resize.observe(canvas);
  }

  connect(analyser) {
    this.disconnect();
    this.analyser = analyser;
    this.samples = new Uint8Array(analyser.fftSize);
    const animate = (time) => {
      this.draw(time);
      if (this.analyser) this.frame = requestAnimationFrame(animate);
    };
    this.frame = requestAnimationFrame(animate);
  }

  disconnect() {
    cancelAnimationFrame(this.frame);
    this.analyser = null;
    this.samples = null;
    this.draw(0);
  }

  draw(time) {
    const { canvas, context: ctx } = this;
    if (!ctx) return;
    const rect = canvas.getBoundingClientRect();
    const w = rect.width,
      h = rect.height;
    if (!w || !h) return;
    const dpr = Math.min(devicePixelRatio || 1, 2);
    if (
      canvas.width !== Math.round(w * dpr) ||
      canvas.height !== Math.round(h * dpr)
    ) {
      canvas.width = Math.round(w * dpr);
      canvas.height = Math.round(h * dpr);
    }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);
    let level = 0;
    if (this.analyser) {
      this.analyser.getByteTimeDomainData(this.samples);
      let energy = 0;
      for (const sample of this.samples) energy += ((sample - 128) / 128) ** 2;
      level = Math.min(Math.sqrt(energy / this.samples.length) * 4, 1);
    }
    const cx = w / 2,
      cy = h * 0.51,
      radius = Math.min(h * 0.32, w * 0.21);
    ctx.save();
    ctx.translate(cx, cy);
    const halo = ctx.createRadialGradient(
      0,
      0,
      radius * 0.1,
      0,
      0,
      radius * 1.65,
    );
    halo.addColorStop(0, "rgba(57,245,181,.07)");
    halo.addColorStop(0.58, "rgba(40,170,128,.075)");
    halo.addColorStop(1, "rgba(20,62,52,0)");
    ctx.fillStyle = halo;
    ctx.fillRect(-w / 2, -h / 2, w, h);
    // Measurement rings and tangential guides stay static even while listening.
    for (const scale of [1.17, 1.36]) {
      ctx.strokeStyle =
        scale === 1.17 ? "rgba(123,196,172,.17)" : "rgba(123,196,172,.10)";
      ctx.setLineDash(scale === 1.17 ? [2, 5] : []);
      ctx.lineWidth = 0.65;
      ctx.beginPath();
      ctx.arc(0, 0, radius * scale, 0, TAU);
      ctx.stroke();
    }
    ctx.setLineDash([]);
    for (let k = 0; k < 48; k++) {
      const a = (k * TAU) / 48,
        r = radius * 1.36;
      ctx.strokeStyle =
        k % 6 === 0 ? "rgba(153,220,194,.53)" : "rgba(145,206,184,.20)";
      ctx.beginPath();
      ctx.moveTo(Math.cos(a) * r, Math.sin(a) * r);
      ctx.lineTo(
        Math.cos(a) * (r + (k % 6 === 0 ? 3.8 : 1.8)),
        Math.sin(a) * (r + (k % 6 === 0 ? 3.8 : 1.8)),
      );
      ctx.stroke();
    }
    const edge = w * 0.5 - 18,
      near = radius * 1.56;
    for (const side of [-1, 1]) {
      ctx.beginPath();
      ctx.strokeStyle = "rgba(114,179,156,.22)";
      ctx.lineWidth = 0.8;
      ctx.moveTo(side * near, 0);
      ctx.lineTo(side * edge, 0);
      ctx.stroke();
      if (this.samples) {
        ctx.beginPath();
        ctx.strokeStyle = "rgba(87,240,181,.8)";
        ctx.lineWidth = 1.25;
        for (let i = 0; i <= 70; i++) {
          const y =
            (this.samples[Math.floor((i / 71) * this.samples.length)] - 128) /
            128;
          const x = side * (near + ((edge - near) * i) / 70);
          if (i === 0) ctx.moveTo(x, y * 20);
          else ctx.lineTo(x, y * 20);
        }
        ctx.stroke();
      }
    }
    const phase = this.reduced.matches ? 0 : time * 0.00035;
    ctx.rotate(-0.48);
    const rotation = 0.29;
    // Spherical latitudes are twisted into cloth-like folds; depth sets luminance.
    for (let row = 0; row <= 73; row++) {
      const lat = -Math.PI / 2 + 0.025 + ((Math.PI - 0.05) * row) / 73;
      ctx.beginPath();
      for (let j = 0; j <= 144; j++) {
        const a = (j * TAU) / 144;
        const bend =
          0.11 * Math.sin(3 * a + lat * 2) +
          0.065 * Math.cos(4 * lat - a) +
          level * 0.055 * Math.sin(5 * a - phase * 5);
        const r = radius * (1 + bend);
        const x = r * Math.cos(lat) * Math.cos(a);
        const y = r * Math.sin(lat);
        const z = r * Math.cos(lat) * Math.sin(a);
        const yy = y * Math.cos(rotation) - z * Math.sin(rotation);
        const px = x * (1 + z / (radius * 11));
        const py = yy * (1 + z / (radius * 11));
        if (j === 0) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
      }
      const shine = (Math.sin(lat * 3 + 0.75) + 1) / 2;
      ctx.strokeStyle = `rgba(${Math.round(65 + shine * 82)},${Math.round(171 + shine * 72)},${Math.round(130 + shine * 63)},${0.34 + shine * 0.54})`;
      ctx.lineWidth = 0.65 + shine * 0.15;
      ctx.stroke();
    }
    ctx.restore();
  }
}

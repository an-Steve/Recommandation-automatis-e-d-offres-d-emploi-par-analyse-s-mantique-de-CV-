import React, { useEffect, useRef } from 'react';

// 3D Simplex noise implementation from Framer bundle
const GRAD3 = [
  [1, 1, 0], [-1, 1, 0], [1, -1, 0], [-1, -1, 0],
  [1, 0, 1], [-1, 0, 1], [1, 0, -1], [-1, 0, -1],
  [0, 1, 1], [0, -1, 1], [0, 1, -1], [0, -1, -1]
];

class SimplexNoise3D {
  constructor(seed = 1) {
    this.perm = new Uint8Array(512);
    this.permMod12 = new Uint8Array(512);
    const p = new Uint8Array(256);
    for (let i = 0; i < 256; i++) p[i] = i;
    for (let i = 255; i > 0; i--) {
      const n = ((seed = (seed * 16807) % 2147483647) / 2147483647) * (i + 1) | 0;
      const tmp = p[i];
      p[i] = p[n];
      p[n] = tmp;
    }
    for (let i = 0; i < 512; i++) {
      this.perm[i] = p[i & 255];
      this.permMod12[i] = this.perm[i] % 12;
    }
  }

  noise3D(xin, yin, zin) {
    const { perm, permMod12 } = this;
    const F3 = 1 / 3;
    const G3 = 1 / 6;

    const s = (xin + yin + zin) * F3;
    const i = Math.floor(xin + s);
    const j = Math.floor(yin + s);
    const k = Math.floor(zin + s);
    const t = (i + j + k) * G3;

    const X0 = i - t;
    const Y0 = j - t;
    const Z0 = k - t;
    const x0 = xin - X0;
    const y0 = yin - Y0;
    const z0 = zin - Z0;

    let i1, j1, k1, i2, j2, k2;
    if (x0 >= y0) {
      if (y0 >= z0) {
        i1 = 1; j1 = 0; k1 = 0; i2 = 1; j2 = 1; k2 = 0;
      } else if (x0 >= z0) {
        i1 = 1; j1 = 0; k1 = 0; i2 = 1; j2 = 0; k2 = 1;
      } else {
        i1 = 0; j1 = 0; k1 = 1; i2 = 1; j2 = 0; k2 = 1;
      }
    } else {
      if (y0 < z0) {
        i1 = 0; j1 = 0; k1 = 1; i2 = 0; j2 = 1; k2 = 1;
      } else if (x0 < z0) {
        i1 = 0; j1 = 1; k1 = 0; i2 = 0; j2 = 1; k2 = 1;
      } else {
        i1 = 0; j1 = 1; k1 = 0; i2 = 1; j2 = 1; k2 = 0;
      }
    }

    const x1 = x0 - i1 + G3;
    const y1 = y0 - j1 + G3;
    const z1 = z0 - k1 + G3;
    const x2 = x0 - i2 + 2 * G3;
    const y2 = y0 - j2 + 2 * G3;
    const z2 = z0 - k2 + 2 * G3;
    const x3 = x0 - 1 + 3 * G3;
    const y3 = y0 - 1 + 3 * G3;
    const z3 = z0 - 1 + 3 * G3;

    const ii = i & 255;
    const jj = j & 255;
    const kk = k & 255;

    let n0 = 0, n1 = 0, n2 = 0, n3 = 0;

    let t0 = 0.6 - x0 * x0 - y0 * y0 - z0 * z0;
    if (t0 >= 0) {
      const gi0 = permMod12[ii + perm[jj + perm[kk]]];
      t0 *= t0;
      n0 = t0 * t0 * (GRAD3[gi0][0] * x0 + GRAD3[gi0][1] * y0 + GRAD3[gi0][2] * z0);
    }

    let t1 = 0.6 - x1 * x1 - y1 * y1 - z1 * z1;
    if (t1 >= 0) {
      const gi1 = permMod12[ii + i1 + perm[jj + j1 + perm[kk + k1]]];
      t1 *= t1;
      n1 = t1 * t1 * (GRAD3[gi1][0] * x1 + GRAD3[gi1][1] * y1 + GRAD3[gi1][2] * z1);
    }

    let t2 = 0.6 - x2 * x2 - y2 * y2 - z2 * z2;
    if (t2 >= 0) {
      const gi2 = permMod12[ii + i2 + perm[jj + j2 + perm[kk + k2]]];
      t2 *= t2;
      n2 = t2 * t2 * (GRAD3[gi2][0] * x2 + GRAD3[gi2][1] * y2 + GRAD3[gi2][2] * z2);
    }

    let t3 = 0.6 - x3 * x3 - y3 * y3 - z3 * z3;
    if (t3 >= 0) {
      const gi3 = permMod12[ii + 1 + perm[jj + 1 + perm[kk + 1]]];
      t3 *= t3;
      n3 = t3 * t3 * (GRAD3[gi3][0] * x3 + GRAD3[gi3][1] * y3 + GRAD3[gi3][2] * z3);
    }

    return 32 * (n0 + n1 + n2 + n3);
  }
}

export default function AsciiWaveCanvas({
  characters = "●•·",
  colors = ["#00ffe1"],
  backgroundColor = "#000000",
  cellSize = 7,
  frequency = 0.027,
  speed = 0.3,
  shift = -1.87,
  contrast = 10,
  glow = true,
  glowBlur = 35,
  glowIntensity = 1.4,
  className = ""
}) {
  const containerRef = useRef(null);
  const canvasRef = useRef(null);
  const glowCanvasRef = useRef(null);
  const animTimeRef = useRef(0);
  const rafIdRef = useRef(null);
  const noiseRef = useRef(null);

  useEffect(() => {
    noiseRef.current = new SimplexNoise3D(7);
  }, []);

  useEffect(() => {
    const container = containerRef.current;
    const canvas = canvasRef.current;
    if (!container || !canvas) return;

    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    if (!glowCanvasRef.current) {
      glowCanvasRef.current = document.createElement('canvas');
    }
    const glowCanvas = glowCanvasRef.current;
    const glowCtx = glowCanvas.getContext('2d');

    const updateSize = () => {
      const dpr = Math.min(2, window.devicePixelRatio || 1);
      const w = container.clientWidth;
      const h = container.clientHeight;
      canvas.width = Math.max(1, Math.floor(w * dpr));
      canvas.height = Math.max(1, Math.floor(h * dpr));
      canvas.style.width = `${w}px`;
      canvas.style.height = `${h}px`;

      if (glowCanvas) {
        glowCanvas.width = canvas.width;
        glowCanvas.height = canvas.height;
      }
    };

    updateSize();
    const observer = new ResizeObserver(updateSize);
    observer.observe(container);

    let lastTime = performance.now();

    const render = (time) => {
      const dt = Math.min(0.1, (time - lastTime) / 1000);
      lastTime = time;
      animTimeRef.current += dt * speed;

      const dpr = Math.min(2, window.devicePixelRatio || 1);
      const w = container.clientWidth;
      const h = container.clientHeight;
      const noise = noiseRef.current;
      const animTime = animTimeRef.current;

      // Clear & fill background
      ctx.save();
      ctx.scale(dpr, dpr);
      ctx.fillStyle = backgroundColor;
      ctx.fillRect(0, 0, w, h);

      const f = Math.max(4, cellSize);
      const cols = Math.ceil(w / f);
      const rows = Math.ceil(h / f);

      ctx.font = `${f}px monospace`;
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';

      if (glow && glowCtx && glowCanvas) {
        glowCtx.save();
        glowCtx.clearRect(0, 0, glowCanvas.width, glowCanvas.height);
        glowCtx.scale(dpr, dpr);
        glowCtx.font = ctx.font;
        glowCtx.textAlign = 'center';
        glowCtx.textBaseline = 'middle';
      }

      for (let r = 0; r < rows; r++) {
        for (let c = 0; c < cols; c++) {
          const nx = c * frequency + shift;
          const ny = r * frequency + shift;
          let val = noise ? noise.noise3D(nx, ny, animTime) : 0;
          val = (val + 1) / 2;
          val = Math.min(1, Math.max(0, (val - 0.5) * contrast + 0.5));

          const charIdx = Math.min(characters.length - 1, Math.floor(val * characters.length));
          const ch = characters[charIdx];
          if (!ch || ch === ' ') continue;

          const colIdx = Math.min(colors.length - 1, Math.floor(val * colors.length));
          const col = colors[colIdx];

          const x = c * f + f / 2;
          const y = r * f + f / 2;

          ctx.fillStyle = col;
          ctx.fillText(ch, x, y);

          if (glow && glowCtx) {
            glowCtx.fillStyle = col;
            glowCtx.fillText(ch, x, y);
          }
        }
      }

      ctx.restore();

      // Draw glow layer
      if (glow && glowCtx && glowCanvas) {
        glowCtx.restore();
        ctx.save();
        ctx.filter = `blur(${glowBlur}px)`;
        ctx.globalCompositeOperation = 'lighter';
        ctx.globalAlpha = glowIntensity;
        ctx.drawImage(glowCanvas, 0, 0, w, h);
        ctx.restore();
      }

      rafIdRef.current = requestAnimationFrame(render);
    };

    rafIdRef.current = requestAnimationFrame(render);

    return () => {
      if (rafIdRef.current) cancelAnimationFrame(rafIdRef.current);
      observer.disconnect();
    };
  }, [characters, colors, backgroundColor, cellSize, frequency, speed, shift, contrast, glow, glowBlur, glowIntensity]);

  return (
    <div
      ref={containerRef}
      className={`relative w-full h-full overflow-hidden ${className}`}
      style={{ backgroundColor }}
    >
      <canvas ref={canvasRef} className="block w-full h-full" />
    </div>
  );
}

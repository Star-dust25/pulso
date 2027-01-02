<script lang="ts">
  import { onMount } from "svelte";

  let { dark = false } = $props<{ dark?: boolean }>();

  let canvasEl = $state<HTMLCanvasElement | null>(null);

  interface Drop {
    x: number;
    y: number;
    len: number;
    speed: number;
    width: number;
    alpha: number;
    wind: number;
  }

  interface BoltSegment {
    x1: number;
    y1: number;
    x2: number;
    y2: number;
    width: number;
  }

  interface Bolt {
    segments: BoltSegment[];
    originX: number;
    originY: number;
    life: number;
    maxLife: number;
  }

  function generarRayo(w: number, h: number): Bolt {
    const startX = w * (0.12 + Math.random() * 0.76);
    const startY = 0;
    const endX = startX + (Math.random() - 0.5) * w * 0.22;
    const endY = h * (0.45 + Math.random() * 0.35);

    const segments: BoltSegment[] = [];

    function subdividir(
      x1: number,
      y1: number,
      x2: number,
      y2: number,
      despl: number,
      profundidad: number,
      width: number,
    ) {
      if (profundidad === 0) {
        segments.push({ x1, y1, x2, y2, width });
        return;
      }
      const mx = (x1 + x2) / 2 + (Math.random() - 0.5) * despl;
      const my = (y1 + y2) / 2 + (Math.random() - 0.5) * (despl * 0.25);

      subdividir(x1, y1, mx, my, despl * 0.55, profundidad - 1, width);
      subdividir(mx, my, x2, y2, despl * 0.55, profundidad - 1, width);

      // Ramificación secundaria orgánica
      if (profundidad >= 2 && Math.random() < 0.42) {
        const branchLen = 0.45 + Math.random() * 0.35;
        const bx = mx + (x2 - x1) * branchLen + (Math.random() - 0.5) * despl * 1.4;
        const by = my + (y2 - y1) * branchLen + Math.random() * 35;
        subdividir(mx, my, bx, by, despl * 0.4, profundidad - 2, width * 0.55);
      }
    }

    subdividir(startX, startY, endX, endY, 75, 4, 2.1);

    return {
      segments,
      originX: startX,
      originY: startY,
      life: 0,
      maxLife: 24 + Math.floor(Math.random() * 14),
    };
  }

  onMount(() => {
    const canvas = canvasEl;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduceMotion) return;

    let width = 0;
    let height = 0;
    let dpr = 1;
    let drops: Drop[] = [];
    let bolt: Bolt | null = null;
    let cloudFlash = 0;
    let cloudFlashX = 0.5;
    let framesUntilNextStorm = 80 + Math.floor(Math.random() * 40);
    let rafId = 0;

    function crearGotas(w: number, h: number) {
      const cantidad = Math.min(130, Math.max(55, Math.floor(w / 13)));
      drops = Array.from({ length: cantidad }, () => {
        const depth = Math.random(); // 0 = fondo, 1 = primer plano
        return {
          x: Math.random() * (w + 160) - 80,
          y: Math.random() * h,
          len: 11 + depth * 18,
          speed: 6.5 + depth * 8.5,
          width: 0.55 + depth * 0.75,
          alpha: 0.14 + depth * 0.34,
          wind: -1.4 - depth * 1.4,
        };
      });
    }

    function resize() {
      if (!canvas) return;
      const rect = canvas.getBoundingClientRect();
      width = rect.width;
      height = rect.height;
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.max(1, Math.floor(width * dpr));
      canvas.height = Math.max(1, Math.floor(height * dpr));
      ctx!.setTransform(dpr, 0, 0, dpr, 0, 0);
      crearGotas(width, height);
    }

    resize();
    window.addEventListener("resize", resize);

    function tick() {
      if (document.hidden) {
        rafId = requestAnimationFrame(tick);
        return;
      }

      ctx!.clearRect(0, 0, width, height);

      // 1. Disparo orgánico de relámpagos / rayos cada ~3.5-6.5 s (punto ideal UI/UX)
      framesUntilNextStorm--;
      if (framesUntilNextStorm <= 0 && !bolt) {
        const conRayo = Math.random() < 0.82;
        if (conRayo) {
          bolt = generarRayo(width, height);
          cloudFlash = dark ? 0.34 : 0.24;
          cloudFlashX = bolt.originX / Math.max(1, width);
        } else {
          // Solo resplandor lejano entre nubes
          cloudFlash = dark ? 0.24 : 0.16;
          cloudFlashX = 0.15 + Math.random() * 0.7;
        }
        framesUntilNextStorm = 210 + Math.floor(Math.random() * 180);
      }

      // 2. Resplandor atmosférico en nubes superiores
      if (cloudFlash > 0.005) {
        const gx = cloudFlashX * width;
        const grad = ctx!.createRadialGradient(gx, 0, 10, gx, height * 0.18, width * 0.55);
        if (dark) {
          grad.addColorStop(0, `rgba(186, 224, 255, ${cloudFlash})`);
          grad.addColorStop(0.45, `rgba(125, 175, 255, ${cloudFlash * 0.38})`);
          grad.addColorStop(1, "rgba(125, 175, 255, 0)");
        } else {
          grad.addColorStop(0, `rgba(255, 255, 255, ${cloudFlash * 1.1})`);
          grad.addColorStop(0.5, `rgba(190, 218, 255, ${cloudFlash * 0.4})`);
          grad.addColorStop(1, "rgba(190, 218, 255, 0)");
        }
        ctx!.fillStyle = grad;
        ctx!.fillRect(0, 0, width, height);
        cloudFlash *= 0.86;
      } else {
        cloudFlash = 0;
      }

      // 3. Dibujo del rayo ramificado con doble parpadeo natural
      if (bolt) {
        bolt.life++;
        const p = bolt.life / bolt.maxLife;
        // Parpadeo realista: pulso inicial fuerte + segundo destello breve + desvanecimiento
        let intensity = 0;
        if (p < 0.16) intensity = 1;
        else if (p < 0.28) intensity = 0.25;
        else if (p < 0.45) intensity = 0.85;
        else intensity = Math.max(0, 1 - (p - 0.45) / 0.55);

        const baseAlpha = (dark ? 0.82 : 0.55) * intensity;

        ctx!.save();
        ctx!.lineCap = "round";
        ctx!.lineJoin = "round";
        ctx!.shadowColor = dark
          ? `rgba(147, 197, 253, ${baseAlpha})`
          : `rgba(96, 165, 250, ${baseAlpha * 0.85})`;
        ctx!.shadowBlur = 16;

        for (const seg of bolt.segments) {
          ctx!.beginPath();
          ctx!.moveTo(seg.x1, seg.y1);
          ctx!.lineTo(seg.x2, seg.y2);
          ctx!.strokeStyle = dark
            ? `rgba(224, 242, 254, ${baseAlpha})`
            : `rgba(255, 255, 255, ${baseAlpha})`;
          ctx!.lineWidth = seg.width;
          ctx!.stroke();
        }
        ctx!.restore();

        if (bolt.life >= bolt.maxLife) {
          bolt = null;
        }
      }

      // 4. Gotas de lluvia orgánicas con profundidad y degradado
      ctx!.lineCap = "round";
      const rCol = dark ? "186, 224, 255" : "51, 88, 138";
      const boost = dark ? 1.15 : 0.8;

      for (const d of drops) {
        const x2 = d.x + d.wind * (d.len / d.speed);
        const y2 = d.y + d.len;

        const g = ctx!.createLinearGradient(d.x, d.y, x2, y2);
        g.addColorStop(0, `rgba(${rCol}, 0)`);
        g.addColorStop(1, `rgba(${rCol}, ${Math.min(0.62, d.alpha * boost)})`);

        ctx!.beginPath();
        ctx!.moveTo(d.x, d.y);
        ctx!.lineTo(x2, y2);
        ctx!.strokeStyle = g;
        ctx!.lineWidth = d.width;
        ctx!.stroke();

        d.x += d.wind;
        d.y += d.speed;

        if (d.y > height + 20 || d.x < -80) {
          d.x = Math.random() * (width + 180) - 40;
          d.y = -d.len - Math.random() * 40;
        }
      }

      rafId = requestAnimationFrame(tick);
    }

    rafId = requestAnimationFrame(tick);

    return () => {
      cancelAnimationFrame(rafId);
      window.removeEventListener("resize", resize);
    };
  });
</script>

<canvas
  bind:this={canvasEl}
  aria-hidden="true"
  class="pointer-events-none absolute inset-0 w-full h-full"
></canvas>

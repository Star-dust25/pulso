<script lang="ts">
  import { onDestroy } from "svelte";
  import Chart from "chart.js/auto";

  interface SeriePoint {
    fecha: string;
    nacara: number | null;
    tambogrande: number | null;
    sanchez_cerro: number | null;
  }

  let { data, titulo = "Evolución del caudal", subtitulo = "Caudal máximo diario en Chulucanas, Tambogrande y la ciudad de Piura." } = $props<{
    data: SeriePoint[];
    titulo?: string;
    subtitulo?: string;
  }>();

  let canvasRef = $state<HTMLCanvasElement | null>(null);
  let chartInstance: Chart | null = null;

  let rangoDias = $state<14 | 30 | 60>(30);
  let hoverInfo = $state<SeriePoint | null>(null);

  let serieFiltrada = $derived<SeriePoint[]>(
    data?.length ? data.slice(-rangoDias) : []
  );

  let activo = $derived<SeriePoint | null>(
    hoverInfo ?? (serieFiltrada.length ? serieFiltrada[serieFiltrada.length - 1] : null)
  );

  const MESES = [
    "ene", "feb", "mar", "abr", "may", "jun",
    "jul", "ago", "sep", "oct", "nov", "dic",
  ];

  const FONT_FAMILY = "'IBM Plex Sans', sans-serif";

  function formatFecha(fecha: string): string {
    const [anio, mes, dia] = fecha.split("-");
    return `${parseInt(dia, 10)} ${MESES[parseInt(mes, 10) - 1]} ${anio}`;
  }

  function fmt(val: number | null): string {
    return val === null || val === undefined ? "—" : `${Math.round(val).toLocaleString("es-PE")} m³/s`;
  }

  $effect(() => {
    const puntos = serieFiltrada;
    if (!canvasRef || !puntos.length) return;

    const ctx = canvasRef.getContext("2d");
    if (!ctx) return;

    chartInstance?.destroy();
    hoverInfo = null;

    const labels = puntos.map((d) => d.fecha);
    const ultimoIdx = puntos.length - 1;

    const thresholdAndCrosshairPlugin = {
      id: "hydroThresholdsAndCrosshair",
      afterDatasetsDraw(chart: Chart) {
        const { ctx: c, chartArea, scales, tooltip } = chart;
        if (!chartArea || !scales.y) return;

        const lines = [
          { value: 900, color: "rgba(234, 179, 8, 0.8)", label: "Amarillo Piura (900)" },
          { value: 1300, color: "rgba(249, 115, 22, 0.9)", label: "Naranja Piura (1,300)" },
          { value: 1900, color: "rgba(239, 68, 68, 0.9)", label: "Rojo Piura (1,900)" },
        ];

        c.save();
        for (const ln of lines) {
          if (ln.value > scales.y.max) continue;
          const y = scales.y.getPixelForValue(ln.value);
          c.beginPath();
          c.setLineDash([5, 5]);
          c.strokeStyle = ln.color;
          c.lineWidth = 1.25;
          c.moveTo(chartArea.left, y);
          c.lineTo(chartArea.right, y);
          c.stroke();

          c.fillStyle = ln.color;
          c.font = `600 12px ${FONT_FAMILY}`;
          c.textAlign = "left";
          c.fillText(ln.label, chartArea.left + 8, y - 5);
        }

        if (tooltip && tooltip.opacity > 0 && tooltip.dataPoints?.length) {
          const x = tooltip.dataPoints[0].element.x;
          c.beginPath();
          c.setLineDash([3, 3]);
          c.strokeStyle = "rgba(148, 163, 184, 0.55)";
          c.lineWidth = 1;
          c.moveTo(x, chartArea.top);
          c.lineTo(x, chartArea.bottom);
          c.stroke();
        }
        c.restore();
      },
    };

    const radioFinal = (ctxPt: { dataIndex: number }) => (ctxPt.dataIndex === ultimoIdx ? 4.5 : 0);

    chartInstance = new Chart(ctx, {
      type: "line",
      data: {
        labels,
        datasets: [
          {
            label: "Chulucanas (Ñácara)",
            data: puntos.map((d) => d.nacara),
            borderColor: "#ef4444",
            backgroundColor: "#ef4444",
            borderWidth: 2.2,
            pointRadius: radioFinal,
            pointHoverRadius: 5.5,
            tension: 0.25,
            spanGaps: true,
          },
          {
            label: "Tambogrande",
            data: puntos.map((d) => d.tambogrande),
            borderColor: "#f59e0b",
            backgroundColor: "#f59e0b",
            borderWidth: 2.4,
            pointRadius: radioFinal,
            pointHoverRadius: 5.5,
            tension: 0.25,
            spanGaps: true,
          },
          {
            label: "Ciudad de Piura",
            data: puntos.map((d) => d.sanchez_cerro),
            borderColor: "#3b82f6",
            backgroundColor: "rgba(59, 130, 246, 0.14)",
            borderWidth: 3,
            pointRadius: radioFinal,
            pointHoverRadius: 6,
            tension: 0.25,
            fill: true,
            spanGaps: true,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: { duration: 250 },
        interaction: { mode: "index", intersect: false },
        plugins: {
          legend: { display: false },
          tooltip: {
            enabled: false,
            external: (context) => {
              const modelo = context.tooltip;
              const puntosTip = modelo?.dataPoints;
              if (!modelo || modelo.opacity === 0 || !puntosTip?.length) {
                hoverInfo = null;
                return;
              }
              const idx = puntosTip[0].dataIndex;
              hoverInfo = puntos[idx] ?? null;
            },
          },
        },
        scales: {
          x: {
            grid: { display: false },
            ticks: {
              maxTicksLimit: 7,
              color: "#86868B",
              font: { family: FONT_FAMILY, size: 13 },
              callback(_val, idx) {
                const raw = labels[idx];
                if (!raw) return "";
                const [, m, d] = raw.split("-");
                return `${parseInt(d, 10)} ${MESES[parseInt(m, 10) - 1]}`;
              },
            },
          },
          y: {
            beginAtZero: true,
            suggestedMax: 2000,
            grid: { color: "rgba(134, 134, 139, 0.14)" },
            ticks: {
              stepSize: 500,
              color: "#86868B",
              font: { family: FONT_FAMILY, size: 13 },
              callback: (v) => `${Number(v).toLocaleString("es-PE")} m³/s`,
            },
          },
        },
      },
      plugins: [thresholdAndCrosshairPlugin],
    });
  });

  onDestroy(() => {
    chartInstance?.destroy();
  });
</script>

<div class="space-y-5">
  <!-- Cabecera del gráfico + selector de días arriba a la derecha -->
  <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
    <h2 class="text-2xl sm:text-3xl font-bold tracking-tight text-[#1D1D1F] dark:text-white">
      {titulo}
    </h2>

    <div class="inline-flex self-start sm:self-auto rounded-full bg-slate-100 dark:bg-black/40 p-1 border border-slate-200/80 dark:border-white/10 shrink-0">
      {#each [14, 30, 60] as d}
        <button
          type="button"
          onclick={() => (rangoDias = d as 14 | 30 | 60)}
          class="px-4 py-1.5 text-sm font-medium rounded-full transition-colors
            {rangoDias === d
              ? 'bg-[#007AFF] text-white shadow-sm'
              : 'text-[#6E6E73] dark:text-[#98989D] hover:text-[#1D1D1F] dark:hover:text-white'}"
        >
          {d === 60 ? "2 meses" : `${d} días`}
        </button>
      {/each}
    </div>
  </div>

  <!-- Lecturas flotando sin fondo (altura fija, nunca salta) -->
  {#if activo}
    <div class="grid grid-cols-2 sm:grid-cols-4 gap-4 tabular-nums">
      <div class="flex flex-col justify-center">
        <span class="text-xs sm:text-sm text-[#86868B]">{hoverInfo ? "Día seleccionado" : "Último registro"}</span>
        <span class="text-base sm:text-lg font-bold text-[#1D1D1F] dark:text-white">{formatFecha(activo.fecha)}</span>
      </div>

      <div class="flex flex-col justify-center">
        <span class="inline-flex items-center gap-1.5 text-xs sm:text-sm text-[#86868B]">
          <span class="w-2.5 h-2.5 rounded-full bg-[#ef4444]"></span>
          Ñácara
        </span>
        <span class="text-base sm:text-lg font-bold text-[#1D1D1F] dark:text-white">{fmt(activo.nacara)}</span>
      </div>

      <div class="flex flex-col justify-center">
        <span class="inline-flex items-center gap-1.5 text-xs sm:text-sm text-[#86868B]">
          <span class="w-2.5 h-2.5 rounded-full bg-[#f59e0b]"></span>
          Tambogrande
        </span>
        <span class="text-base sm:text-lg font-bold text-[#1D1D1F] dark:text-white">{fmt(activo.tambogrande)}</span>
      </div>

      <div class="flex flex-col justify-center">
        <span class="inline-flex items-center gap-1.5 text-xs sm:text-sm text-[#86868B]">
          <span class="w-2.5 h-2.5 rounded-full bg-[#3b82f6]"></span>
          Piura
        </span>
        <span class="text-base sm:text-lg font-bold text-[#1D1D1F] dark:text-white">{fmt(activo.sanchez_cerro)}</span>
      </div>
    </div>
  {/if}

  <div class="relative h-56 sm:h-60 w-full">
    <canvas bind:this={canvasRef}></canvas>
  </div>
</div>

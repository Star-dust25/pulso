<script lang="ts">
  let {
    valor,
    minVal,
    maxVal,
    umbral,
    titulo,
    valorTexto,
    estadoActivo,
    estadoTexto,
    umbralTexto,
    fechaTexto,
    fuenteTexto = "",
    state = "normal",
    theme = "blue",
    tourIdPrefix = "",
  } = $props<{
    valor: number;
    minVal: number;
    maxVal: number;
    umbral: number;
    titulo: string;
    valorTexto: string;
    estadoActivo: boolean;
    estadoTexto: string;
    umbralTexto: string;
    fechaTexto: string;
    fuenteTexto?: string;
    state?: "normal" | "alerta";
    theme?: "red" | "green";
    tourIdPrefix?: string;
  }>();

  // Clamp value for visual representation (cappeado al 82% para que nunca se llene hasta el borde)
  let v_clamp = $derived(Math.max(minVal, Math.min(maxVal, valor)));
  let percentage = $derived(
    Math.min(82, Math.max(0, ((v_clamp - minVal) / (maxVal - minVal)) * 100))
  );
  let umbralPercentage = $derived(
    ((umbral - minVal) / (maxVal - minVal)) * 100,
  );

  let colorFill = $derived(theme === "red" ? "bg-red-500" : "bg-emerald-500");

  let colorText = $derived(
    theme === "red" ? "text-red-500" : "text-emerald-500",
  );

  let activeBadge = $derived(
    estadoActivo
      ? theme === "red"
        ? "bg-red-50 text-red-600 dark:bg-red-500/10 dark:text-red-400"
        : "bg-emerald-50 text-emerald-600 dark:bg-emerald-500/10 dark:text-emerald-400"
      : "bg-slate-50 dark:bg-white/5 text-slate-500 dark:text-slate-400",
  );
</script>

<div
  class="flex flex-col flex-1 w-full bg-white dark:bg-[#171C26] p-6 sm:p-8 rounded-3xl shadow-sm border border-slate-300/75 dark:border-white/12"
>
  <!-- Header -->
  <div class="flex items-start justify-between gap-3 mb-5">
    <div>
      <h3
        class="text-sm font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-widest mb-3"
      >
        {titulo}
      </h3>
      <div id="{tourIdPrefix ? tourIdPrefix + '-valor' : ''}" class="inline-block text-5xl font-semibold tracking-tight leading-none {colorText} tabular-nums">
        {valorTexto}
      </div>
    </div>
    <span
      class="px-3 py-1 rounded-full text-[12px] font-semibold tracking-wider uppercase shrink-0 {activeBadge}"
    >
      {estadoTexto}
    </span>
  </div>

  <!-- Threshold Bar Container -->
  <div id="{tourIdPrefix ? tourIdPrefix + '-barra' : ''}"
    class="relative w-full h-4 bg-[#F5F5F7] dark:bg-black rounded-full overflow-hidden my-4"
  >
    <!-- Progress Fill con pulso de izquierda a derecha -->
    <div
      class="absolute top-0 left-0 h-full rounded-full overflow-hidden transition-all duration-1000 ease-out {colorFill}"
      style="width: {percentage}%"
    >
      <div class="threshold-shimmer absolute inset-0"></div>
    </div>

    <!-- Threshold Marker -->
    <div
      class="absolute top-0 bottom-0 w-[2px] bg-slate-900 dark:bg-white z-10"
      style="left: {umbralPercentage}%"
    ></div>
  </div>

  <!-- Threshold Label -->
  <div
    class="relative w-full h-6 text-[11px] text-slate-500 dark:text-slate-400 font-medium tracking-wide"
  >
    <div
      class="absolute -translate-x-1/2 flex flex-col items-center"
      style="left: {umbralPercentage}%"
    >
      <div class="w-px h-2 bg-slate-300 dark:bg-slate-600 mb-1"></div>
      Umbral ({umbral > 0 ? "+" : ""}{umbral})
    </div>
  </div>

  <!-- Detalles limpios sin caja dentro de caja (con padding simétrico para el spotlight del tour) -->
  <div class="mt-5 pt-3 border-t border-slate-200/70 dark:border-white/10 flex-1 flex flex-col">
    <div
      id="{tourIdPrefix ? tourIdPrefix + '-detalles' : ''}"
      class="py-2 px-1 -mx-1 flex flex-col justify-between gap-3.5 flex-1"
    >
      <div
        class="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-1 sm:gap-4"
      >
        <span class="text-[13px] text-slate-500 dark:text-slate-400 font-medium shrink-0"
          >Criterio</span
        >
        <span
          class="text-[13px] font-semibold text-slate-900 dark:text-white text-left sm:text-right"
          >{umbralTexto}</span
        >
      </div>

      <div
        class="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-1 sm:gap-4 border-t border-slate-200/60 dark:border-white/5 pt-3.5"
      >
        <span class="text-[13px] text-slate-500 dark:text-slate-400 font-medium shrink-0"
          >Última medición</span
        >
        <span class="text-[13px] font-semibold text-slate-900 dark:text-white text-left sm:text-right"
          >{fechaTexto}</span
        >
      </div>

      {#if fuenteTexto}
        <div
          class="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-1 sm:gap-4 border-t border-slate-200/60 dark:border-white/5 pt-3.5"
        >
          <span class="text-[13px] text-slate-500 dark:text-slate-400 font-medium shrink-0"
            >Fuente</span
          >
          <span class="text-[13px] font-semibold text-slate-900 dark:text-white text-left sm:text-right"
            >{fuenteTexto}</span
          >
        </div>
      {/if}
    </div>
  </div>
</div>

<style>
  @keyframes threshold-shimmer-slide {
    0% {
      transform: translateX(-100%);
    }
    100% {
      transform: translateX(100%);
    }
  }

  .threshold-shimmer {
    background: linear-gradient(
      90deg,
      transparent 0%,
      rgba(255, 255, 255, 0.38) 50%,
      transparent 100%
    );
    animation: threshold-shimmer-slide 2.4s ease-in-out infinite;
  }
</style>

<script lang="ts">
  let {
    valor,
    minVal,
    maxVal,
    umbral,
    titulo,
    valorTexto,
    unidadTexto = "",
    estadoActivo,
    estadoTexto,
    umbralTexto,
    fechaTexto,
    fuenteTexto = "",
    bgImage = "",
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
    unidadTexto?: string;
    estadoActivo: boolean;
    estadoTexto: string;
    umbralTexto: string;
    fechaTexto: string;
    fuenteTexto?: string;
    bgImage?: string;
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
    theme === "red" ? "text-red-500 dark:text-red-400" : "text-emerald-600 dark:text-emerald-400",
  );
  let dotCls = $derived(
    estadoActivo
      ? theme === "red"
        ? "bg-red-500"
        : "bg-emerald-500"
      : "bg-slate-400",
  );
  let ringCls = $derived(
    theme === "red" ? "bg-red-400/60" : "bg-emerald-400/60",
  );
  let statusTextCls = $derived(
    estadoActivo
      ? theme === "red"
        ? "text-red-600 dark:text-red-400"
        : "text-emerald-600 dark:text-emerald-400"
      : "text-slate-500 dark:text-slate-400",
  );
</script>

<div
  class="relative overflow-hidden flex flex-col flex-1 w-full bg-white/70 dark:bg-[#111824]/65 backdrop-blur-md p-6 sm:p-8 rounded-3xl border border-white/70 dark:border-white/15 shadow-[0_10px_32px_rgba(15,23,42,0.08)] dark:shadow-[0_14px_40px_rgba(0,0,0,0.45),inset_0_1px_0_rgba(255,255,255,0.09)]"
>
  <!-- Fotografía atmosférica de Piura con mayor nitidez y brillo -->
  {#if bgImage}
    <div
      aria-hidden="true"
      class="pointer-events-none absolute inset-0 z-0 overflow-hidden"
    >
      <img
        src={bgImage}
        alt=""
        class="w-full h-full object-cover object-center scale-105 opacity-40 dark:opacity-55 brightness-110 dark:brightness-125 saturate-115"
      />
      <!-- Velo suave para mantener legibilidad total del texto sin tapar la foto -->
      <div
        class="absolute inset-0 bg-gradient-to-b from-white/60 via-white/45 to-white/75 dark:from-[#0C121D]/55 dark:via-[#0C121D]/40 dark:to-[#0C121D]/80"
      ></div>
    </div>
  {/if}

  <div class="relative z-10 flex flex-col flex-1">
    <!-- Cabecera editorial limpia: título real + indicador pulsante -->
    <div class="flex items-center justify-between gap-3 mb-4">
      <h3 class="text-xl sm:text-2xl font-bold tracking-tight text-[#1D1D1F] dark:text-white leading-tight">
        {titulo}
      </h3>
      <div class="inline-flex items-center gap-2 shrink-0">
        <span class="relative flex h-2.5 w-2.5">
          {#if estadoActivo}
            <span class="animate-ping absolute inline-flex h-full w-full rounded-full opacity-75 {ringCls}"></span>
          {/if}
          <span class="relative inline-flex rounded-full h-2.5 w-2.5 {dotCls}"></span>
        </span>
        <span class="text-sm font-semibold {statusTextCls}">
          {estadoTexto}
        </span>
      </div>
    </div>

    <!-- Cifra principal con unidad separada tipográficamente -->
    <div class="mb-4">
      <div
        id="{tourIdPrefix ? tourIdPrefix + '-valor' : ''}"
        class="inline-flex items-baseline leading-none tabular-nums"
      >
        <span class="text-5xl sm:text-[54px] font-bold tracking-tight {colorText}">
          {valorTexto}
        </span>
        {#if unidadTexto}
          <span class="text-2xl font-medium ml-1.5 {colorText} opacity-75">
            {unidadTexto}
          </span>
        {/if}
      </div>
    </div>

    <!-- Barra de progreso con barrido luminoso de izquierda a derecha -->
    <div
      id="{tourIdPrefix ? tourIdPrefix + '-barra' : ''}"
      class="relative w-full h-3.5 bg-slate-900/10 dark:bg-black/55 rounded-full overflow-hidden my-3"
    >
      <div
        class="absolute top-0 left-0 h-full rounded-full overflow-hidden transition-all duration-1000 ease-out {colorFill}"
        style="width: {percentage}%"
      >
        <div class="threshold-shimmer absolute inset-0"></div>
      </div>

      <div
        class="absolute top-0 bottom-0 w-[2.5px] bg-slate-900 dark:bg-white z-10"
        style="left: {umbralPercentage}%"
      ></div>
    </div>

    <!-- Etiqueta del umbral -->
    <div
      class="relative w-full h-6 text-xs text-slate-600 dark:text-slate-300 font-medium"
    >
      <div
        class="absolute -translate-x-1/2 flex flex-col items-center whitespace-nowrap"
        style="left: {umbralPercentage}%"
      >
        <div class="w-px h-2 bg-slate-400 dark:bg-slate-500 mb-0.5"></div>
        Umbral ({umbral > 0 ? "+" : ""}{umbral})
      </div>
    </div>

    <!-- Bloque editorial inferior: frase humana + 2 columnas limpias -->
    <div class="mt-5 pt-4 border-t border-slate-900/10 dark:border-white/10 flex-1 flex flex-col justify-between">
      <div
        id="{tourIdPrefix ? tourIdPrefix + '-detalles' : ''}"
        class="py-1.5 px-1 -mx-1 flex flex-col justify-between gap-5 flex-1"
      >
        <p class="text-[15px] text-slate-700 dark:text-slate-200 leading-relaxed font-medium">
          {umbralTexto}
        </p>

        <div class="grid grid-cols-2 gap-4 pt-3 border-t border-slate-900/8 dark:border-white/8">
          <div>
            <div class="text-xs font-medium text-slate-500 dark:text-slate-400 mb-1">
              Última medición
            </div>
            <div class="text-[15px] font-semibold text-[#1D1D1F] dark:text-white leading-snug">
              {fechaTexto}
            </div>
          </div>

          {#if fuenteTexto}
            <div class="text-right">
              <div class="text-xs font-medium text-slate-500 dark:text-slate-400 mb-1">
                Fuente
              </div>
              <div class="text-[15px] font-semibold text-[#1D1D1F] dark:text-white leading-snug">
                {fuenteTexto}
              </div>
            </div>
          {/if}
        </div>
      </div>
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

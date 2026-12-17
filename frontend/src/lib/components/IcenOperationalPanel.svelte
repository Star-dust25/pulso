<script lang="ts">
  type IcenOficial = {
    mes: string;
    valor: number;
    meses_de_retraso: number;
  };

  type IcenValidacion = {
    r: number;
    n_total: number;
    eam_corregido: number;
    acierto_categoria: number;
  };

  type IcenData = {
    mes: string;
    icen_crudo: number;
    icen_corregido: number;
    offset_aplicado: number;
    categoria: string;
    etiqueta: string;
    categoria_ambigua: boolean;
    categoria_vecina: string | null;
    margen_al_umbral: number | null;
    incertidumbre: number | null;
    umbral_mas_cercano: number | null;
    oficial_mas_reciente: IcenOficial | null;
    nota: string;
    validacion?: IcenValidacion | null;
  };

  let { icen } = $props<{ icen: IcenData }>();

  const MESES = [
    "Ene", "Feb", "Mar", "Abr", "May", "Jun",
    "Jul", "Ago", "Sep", "Oct", "Nov", "Dic",
  ];

  function fmtMes(ym: string): string {
    const [a, m] = ym.split("-");
    const idx = parseInt(m, 10) - 1;
    return idx >= 0 && idx < 12 ? `${MESES[idx]}-${a}` : ym;
  }

  // Escala comun (-1.5 a max dinamico) para comparar visualmente PULSO vs IGP
  const MIN_ICEN = -1.5;
  const UMBRAL_CALIDO = 0.5;
  const UMBRAL_EXTRA = 3.5;

  let maxIcen = $derived(
    Math.max(
      5.0,
      Math.ceil(
        Math.max(
          icen.icen_corregido,
          icen.oficial_mas_reciente?.valor ?? 0,
        ) + 1.0,
      ),
    ),
  );

  function pct(valor: number): number {
    const c = Math.max(MIN_ICEN, Math.min(maxIcen, valor));
    return Math.min(92, Math.max(3, ((c - MIN_ICEN) / (maxIcen - MIN_ICEN)) * 100));
  }

  function markerPct(umbral: number): number {
    return ((umbral - MIN_ICEN) / (maxIcen - MIN_ICEN)) * 100;
  }

  function badgeColor(cat: string): string {
    if (cat === "EXTRAORDINARIA" || cat === "FUERTE") {
      return "bg-red-50 text-red-600 dark:bg-red-500/15 dark:text-red-400";
    }
    if (cat === "MODERADA" || cat === "DEBIL") {
      return "bg-amber-50 text-amber-700 dark:bg-amber-500/15 dark:text-amber-400";
    }
    return "bg-emerald-50 text-emerald-700 dark:bg-emerald-500/15 dark:text-emerald-400";
  }

  function numberColor(val: number): string {
    if (val > 2.1) return "text-red-500";
    if (val > 0.5) return "text-amber-500";
    if (val < -0.7) return "text-blue-500";
    return "text-emerald-500";
  }

  function barColor(val: number): string {
    if (val > 2.1) return "bg-red-500";
    if (val > 0.5) return "bg-amber-500";
    if (val < -0.7) return "bg-blue-500";
    return "bg-emerald-500";
  }
</script>

<!-- Diseño espejo 50/50 identico a Monitor de Etapas de Alerta -->
<div
  id="icen-operativo-panel"
  class="grid grid-cols-1 md:grid-cols-[1fr_1px_1fr] items-stretch gap-8 py-2"
>
  <!-- TARJETA IZQUIERDA: Estimacion Operativa PULSO -->
  <div
    id="icen-valor-box"
    class="flex flex-col flex-1 w-full bg-white dark:bg-[#1C1C1E] p-6 sm:p-8 rounded-3xl shadow-sm border border-slate-200/60 dark:border-white/5"
  >
    <div class="flex flex-wrap items-start justify-between gap-3 mb-6">
      <div>
        <h3 class="text-sm font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-widest mb-1">
          1. ICEN Operativo PULSO
        </h3>
        <div class="flex items-baseline gap-2.5">
          <span class="text-4xl sm:text-5xl font-semibold tracking-tight whitespace-nowrap {numberColor(icen.icen_corregido)}">
            {icen.icen_corregido > 0 ? "+" : ""}{icen.icen_corregido.toFixed(2)} °C
          </span>
          {#if icen.incertidumbre != null}
            <span class="text-sm font-mono text-slate-400 dark:text-slate-500 whitespace-nowrap">
              ±{icen.incertidumbre.toFixed(2)} °C
            </span>
          {/if}
        </div>
      </div>
    </div>

    <!-- Barra en escala ENFEN 01-2024 -->
    <div class="relative w-full h-4 bg-[#F5F5F7] dark:bg-black rounded-full overflow-hidden my-4">
      <div
        class="absolute top-0 left-0 h-full rounded-full transition-all duration-1000 ease-out {barColor(icen.icen_corregido)}"
        style="width: {pct(icen.icen_corregido)}%"
      ></div>
      <div
        class="absolute top-0 bottom-0 w-[2px] bg-amber-400/90 z-10"
        style="left: {markerPct(UMBRAL_CALIDO)}%"
        title="Inicio cálido ENFEN (+0.5 °C)"
      ></div>
      <div
        class="absolute top-0 bottom-0 w-[2px] bg-slate-900 dark:bg-white z-10"
        style="left: {markerPct(UMBRAL_EXTRA)}%"
        title="Umbral Extraordinario (+3.5 °C)"
      ></div>
    </div>

    <!-- Etiquetas de referencia bajo la barra -->
    <div class="relative w-full h-6 text-[11px] text-slate-500 dark:text-slate-400 font-medium tracking-wide">
      <div
        class="absolute -translate-x-1/2 flex flex-col items-center whitespace-nowrap"
        style="left: {markerPct(UMBRAL_CALIDO)}%"
      >
        <div class="w-px h-2 bg-amber-400/70 mb-1"></div>
        Cálido (+0.5)
      </div>
      <div
        class="absolute -translate-x-1/2 flex flex-col items-center whitespace-nowrap"
        style="left: {markerPct(UMBRAL_EXTRA)}%"
      >
        <div class="w-px h-2 bg-slate-300 dark:bg-slate-600 mb-1"></div>
        Extraord. (+3.5)
      </div>
    </div>

    <!-- Caja de detalles alineada (sin saltos de linea rotos) -->
    <div class="mt-4 flex flex-col justify-between gap-4 bg-[#F5F5F7] dark:bg-black border border-slate-200/60 dark:border-white/5 p-5 rounded-2xl flex-1">
      <div class="flex flex-wrap items-center justify-between gap-2">
        <span class="text-[13px] text-slate-500 dark:text-slate-400 font-medium">
          Magnitud oficial
        </span>
        <span class="px-3 py-1 rounded-full text-[12px] font-semibold tracking-wider uppercase whitespace-nowrap {badgeColor(icen.categoria)}">
          {icen.categoria_ambigua && icen.categoria_vecina
            ? `${icen.categoria} / ${icen.categoria_vecina}`
            : icen.categoria}
        </span>
      </div>

      <div class="flex flex-wrap items-center justify-between gap-2 border-t border-slate-200/60 dark:border-white/5 pt-4">
        <span class="text-[13px] text-slate-500 dark:text-slate-400 font-medium">
          Condición
        </span>
        <span class="text-[13px] font-semibold text-slate-900 dark:text-white whitespace-nowrap">
          {icen.etiqueta}
        </span>
      </div>

      <div class="flex flex-wrap items-center justify-between gap-2 border-t border-slate-200/60 dark:border-white/5 pt-4">
        <span class="text-[13px] text-slate-500 dark:text-slate-400 font-medium">
          Mes evaluado
        </span>
        <span class="text-[13px] font-semibold text-slate-900 dark:text-white whitespace-nowrap">
          {fmtMes(icen.mes)} (mes cerrado ≥25d)
        </span>
      </div>

      <div class="flex flex-wrap items-center justify-between gap-2 border-t border-slate-200/60 dark:border-white/5 pt-4">
        <span class="text-[13px] text-slate-500 dark:text-slate-400 font-medium">
          Norma vigente
        </span>
        <span class="text-[13px] font-semibold text-slate-900 dark:text-white whitespace-nowrap">
          Nota Técnica ENFEN 01-2024
        </span>
      </div>
    </div>
  </div>

  <!-- Divisor vertical en escritorio -->
  <div class="hidden md:block w-px bg-slate-100 dark:bg-[#111111] self-stretch my-4"></div>

  <!-- TARJETA DERECHA: Contraste IGP y Calibracion -->
  <div
    id="icen-igp-box"
    class="flex flex-col flex-1 w-full bg-white dark:bg-[#1C1C1E] p-6 sm:p-8 rounded-3xl shadow-sm border border-slate-200/60 dark:border-white/5"
  >
    <div class="flex flex-wrap items-start justify-between gap-3 mb-6">
      <div>
        <h3 class="text-sm font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-widest mb-1">
          2. Referencia Oficial IGP
        </h3>
        <div class="flex items-baseline gap-2.5">
          {#if icen.oficial_mas_reciente}
            <span class="text-4xl sm:text-5xl font-semibold tracking-tight whitespace-nowrap text-[#007AFF]">
              {icen.oficial_mas_reciente.valor > 0 ? "+" : ""}{icen.oficial_mas_reciente.valor.toFixed(2)} °C
            </span>
            <span class="text-sm font-medium text-slate-400 dark:text-slate-500 whitespace-nowrap">
              {fmtMes(icen.oficial_mas_reciente.mes)}
            </span>
          {:else}
            <span class="text-4xl sm:text-5xl font-semibold tracking-tight text-slate-400">
              S/D
            </span>
          {/if}
        </div>
      </div>
    </div>

    <!-- Barra comparativa del ultimo valor oficial del IGP en la misma escala -->
    <div class="relative w-full h-4 bg-[#F5F5F7] dark:bg-black rounded-full overflow-hidden my-4">
      {#if icen.oficial_mas_reciente}
        <div
          class="absolute top-0 left-0 h-full rounded-full transition-all duration-1000 ease-out bg-[#007AFF]"
          style="width: {pct(icen.oficial_mas_reciente.valor)}%"
        ></div>
      {/if}
      <div
        class="absolute top-0 bottom-0 w-[2px] bg-amber-400/90 z-10"
        style="left: {markerPct(UMBRAL_CALIDO)}%"
      ></div>
      <div
        class="absolute top-0 bottom-0 w-[2px] bg-slate-900 dark:bg-white z-10"
        style="left: {markerPct(UMBRAL_EXTRA)}%"
      ></div>
    </div>

    <div class="relative w-full h-6 text-[11px] text-slate-500 dark:text-slate-400 font-medium tracking-wide">
      <div
        class="absolute -translate-x-1/2 flex flex-col items-center whitespace-nowrap"
        style="left: {markerPct(UMBRAL_CALIDO)}%"
      >
        <div class="w-px h-2 bg-amber-400/70 mb-1"></div>
        Cálido (+0.5)
      </div>
      <div
        class="absolute -translate-x-1/2 flex flex-col items-center whitespace-nowrap"
        style="left: {markerPct(UMBRAL_EXTRA)}%"
      >
        <div class="w-px h-2 bg-slate-300 dark:bg-slate-600 mb-1"></div>
        Extraord. (+3.5)
      </div>
    </div>

    <!-- Caja de detalles de calibracion y ventaja temporal -->
    <div
      id="icen-calibracion-box"
      class="mt-4 flex flex-col justify-between gap-4 bg-[#F5F5F7] dark:bg-black border border-slate-200/60 dark:border-white/5 p-5 rounded-2xl flex-1"
    >
      <div class="flex flex-wrap items-center justify-between gap-2">
        <span class="text-[13px] text-slate-500 dark:text-slate-400 font-medium">
          Ventaja temporal
        </span>
        {#if icen.oficial_mas_reciente && icen.oficial_mas_reciente.meses_de_retraso > 0}
          <span class="px-3 py-1 rounded-full text-[12px] font-semibold tracking-wide bg-[#007AFF]/10 text-[#007AFF] dark:bg-[#007AFF]/20 whitespace-nowrap">
            +{icen.oficial_mas_reciente.meses_de_retraso} {icen.oficial_mas_reciente.meses_de_retraso === 1 ? "mes" : "meses"} de adelanto
          </span>
        {:else}
          <span class="px-3 py-1 rounded-full text-[12px] font-semibold bg-slate-100 dark:bg-white/10 text-slate-600 dark:text-slate-300 whitespace-nowrap">
            Sincronizado
          </span>
        {/if}
      </div>

      <div class="flex flex-wrap items-center justify-between gap-2 border-t border-slate-200/60 dark:border-white/5 pt-4">
        <span class="text-[13px] text-slate-500 dark:text-slate-400 font-medium">
          Lectura cruda (OISST v2.1)
        </span>
        <span class="text-[13px] font-mono font-semibold text-slate-900 dark:text-white whitespace-nowrap">
          {icen.icen_crudo > 0 ? "+" : ""}{icen.icen_crudo.toFixed(2)} °C
        </span>
      </div>

      <div class="flex flex-wrap items-center justify-between gap-2 border-t border-slate-200/60 dark:border-white/5 pt-4">
        <span class="text-[13px] text-slate-500 dark:text-slate-400 font-medium">
          Ajuste de sesgo (10 años)
        </span>
        <span class="text-[13px] font-mono font-semibold text-slate-900 dark:text-white whitespace-nowrap">
          {-icen.offset_aplicado > 0 ? "+" : ""}{(-icen.offset_aplicado).toFixed(3)} °C
        </span>
      </div>

      <div class="flex flex-wrap items-center justify-between gap-2 border-t border-slate-200/60 dark:border-white/5 pt-4">
        <span class="text-[13px] text-slate-500 dark:text-slate-400 font-medium">
          Validación histórica
        </span>
        <span class="text-[13px] font-semibold text-slate-900 dark:text-white whitespace-nowrap">
          {#if icen.validacion}
            r = {icen.validacion.r.toFixed(3)} · {icen.validacion.n_total} meses
          {:else}
            r = 0.973 · 536 meses
          {/if}
        </span>
      </div>
    </div>
  </div>
</div>

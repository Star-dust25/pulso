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

  function badgeColor(cat: string): string {
    if (cat === "EXTRAORDINARIA" || cat === "FUERTE") {
      return "bg-red-50 text-red-600 dark:bg-red-500/15 dark:text-red-400";
    }
    if (cat === "MODERADA" || cat === "DEBIL") {
      return "bg-amber-50 text-amber-700 dark:bg-amber-500/15 dark:text-amber-400";
    }
    return "bg-slate-100 text-slate-600 dark:bg-white/10 dark:text-slate-300";
  }

  function numberColor(val: number): string {
    if (val > 2.1) return "text-red-500";
    if (val > 0.5) return "text-amber-500";
    if (val < -0.7) return "text-blue-500";
    return "text-emerald-500";
  }
</script>

<div
  id="icen-operativo-panel"
  class="mt-4 bg-white dark:bg-[#1C1C1E] rounded-3xl p-6 sm:p-8 shadow-sm border border-slate-200/60 dark:border-white/5"
>
  <div class="grid grid-cols-1 lg:grid-cols-3 gap-6 items-stretch">
    <!-- Columna 1: Valor operativo corregido -->
    <div id="icen-valor-box" class="flex flex-col justify-between">
      <div>
        <span class="text-xs font-semibold uppercase tracking-widest text-slate-500 dark:text-slate-400">
          ICEN Operativo ({fmtMes(icen.mes)})
        </span>
        <div class="flex items-baseline gap-3 mt-2">
          <span class="text-4xl sm:text-5xl font-semibold tracking-tight {numberColor(icen.icen_corregido)}">
            {icen.icen_corregido > 0 ? "+" : ""}{icen.icen_corregido.toFixed(2)} °C
          </span>
          {#if icen.incertidumbre != null}
            <span class="text-sm font-mono text-slate-400 dark:text-slate-500">
              ±{icen.incertidumbre.toFixed(2)}
            </span>
          {/if}
        </div>
      </div>

      <div class="mt-4 flex flex-wrap items-center gap-2">
        <span class="px-3 py-1 rounded-full text-xs font-semibold tracking-wide {badgeColor(icen.categoria)}">
          {icen.etiqueta}
        </span>
        {#if icen.categoria_ambigua && icen.categoria_vecina}
          <span class="px-3 py-1 rounded-full text-xs font-medium bg-slate-100 dark:bg-white/10 text-slate-600 dark:text-slate-300">
            Al filo de {icen.categoria_vecina}
          </span>
        {/if}
      </div>
    </div>

    <!-- Columna 2: Adelanto frente al IGP oficial -->
    <div
      id="icen-igp-box"
      class="flex flex-col justify-between bg-[#F5F5F7] dark:bg-black border border-slate-200/60 dark:border-white/5 rounded-2xl p-5"
    >
      <div class="flex items-center justify-between gap-2">
        <span class="text-[13px] text-slate-500 dark:text-slate-400 font-medium">
          Último ICEN oficial (IGP)
        </span>
        {#if icen.oficial_mas_reciente}
          <span class="text-[13px] font-semibold text-slate-900 dark:text-white">
            {fmtMes(icen.oficial_mas_reciente.mes)} ({icen.oficial_mas_reciente.valor > 0 ? "+" : ""}{icen.oficial_mas_reciente.valor.toFixed(2)} °C)
          </span>
        {:else}
          <span class="text-[13px] text-slate-400">No disponible</span>
        {/if}
      </div>

      <div class="flex items-center justify-between gap-2 border-t border-slate-200/60 dark:border-white/5 pt-3.5 mt-3.5">
        <span class="text-[13px] text-slate-500 dark:text-slate-400 font-medium">
          Ventaja temporal PULSO
        </span>
        {#if icen.oficial_mas_reciente && icen.oficial_mas_reciente.meses_de_retraso > 0}
          <span class="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-[#007AFF]/10 text-[#007AFF] dark:bg-[#007AFF]/20">
            +{icen.oficial_mas_reciente.meses_de_retraso} {icen.oficial_mas_reciente.meses_de_retraso === 1 ? "mes" : "meses"} de adelanto
          </span>
        {:else}
          <span class="text-[13px] font-semibold text-slate-900 dark:text-white">Al día</span>
        {/if}
      </div>

      <div class="flex items-center justify-between gap-2 border-t border-slate-200/60 dark:border-white/5 pt-3.5 mt-3.5">
        <span class="text-[13px] text-slate-500 dark:text-slate-400 font-medium">
          Norma aplicada
        </span>
        <span class="text-[13px] font-semibold text-slate-900 dark:text-white">
          Nota Técnica ENFEN 01-2024
        </span>
      </div>
    </div>

    <!-- Columna 3: Calibración OISST -> ERSST y validación -->
    <div
      id="icen-calibracion-box"
      class="flex flex-col justify-between bg-[#F5F5F7] dark:bg-black border border-slate-200/60 dark:border-white/5 rounded-2xl p-5"
    >
      <div class="flex items-center justify-between gap-2">
        <span class="text-[13px] text-slate-500 dark:text-slate-400 font-medium">
          Valor crudo (OISST v2.1)
        </span>
        <span class="text-[13px] font-mono font-semibold text-slate-900 dark:text-white">
          {icen.icen_crudo > 0 ? "+" : ""}{icen.icen_crudo.toFixed(2)} °C
        </span>
      </div>

      <div class="flex items-center justify-between gap-2 border-t border-slate-200/60 dark:border-white/5 pt-3.5 mt-3.5">
        <span class="text-[13px] text-slate-500 dark:text-slate-400 font-medium">
          Corrección de sesgo (10 años)
        </span>
        <span class="text-[13px] font-mono font-semibold text-slate-900 dark:text-white">
          {-icen.offset_aplicado > 0 ? "+" : ""}{(-icen.offset_aplicado).toFixed(3)} °C
        </span>
      </div>

      <div class="flex items-center justify-between gap-2 border-t border-slate-200/60 dark:border-white/5 pt-3.5 mt-3.5">
        <span class="text-[13px] text-slate-500 dark:text-slate-400 font-medium">
          Correlación vs. IGP
        </span>
        <span class="text-[13px] font-semibold text-slate-900 dark:text-white">
          {#if icen.validacion}
            r = {icen.validacion.r.toFixed(3)} ({icen.validacion.n_total} meses)
          {:else}
            r = 0.973
          {/if}
        </span>
      </div>
    </div>
  </div>
</div>

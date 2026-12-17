<script lang="ts">
  type SubzonaItem = {
    clave: string;
    nombre: string;
    sector: string;
    area_bosque_km2: number;
    z_msavi: number;
    msavi: number;
    cobertura: number;
    mes: string;
    nivel: "confirma" | "vigilancia" | "normal";
    estado: string;
  };

  type SubzonasData = {
    disponible: boolean;
    umbral_confirmacion: number;
    umbral_vigilancia: number;
    cobertura_minima: number;
    n_confirman: number;
    n_vigilancia: number;
    n_total: number;
    mes_referencia: string | null;
    items: SubzonaItem[];
  };

  let { subzonas } = $props<{ subzonas: SubzonasData }>();

  const MIN_Z = -1.5;

  function maxScale(z: number, umbral: number): number {
    return Math.max(4.0, umbral + 1.0, Math.ceil(z + 0.5));
  }

  function barPct(z: number, maxZ: number): number {
    const clamped = Math.max(MIN_Z, Math.min(maxZ, z));
    return Math.min(92, Math.max(4, ((clamped - MIN_Z) / (maxZ - MIN_Z)) * 100));
  }

  function umbralPct(umbral: number, maxZ: number): number {
    return ((umbral - MIN_Z) / (maxZ - MIN_Z)) * 100;
  }

  function badgeClass(nivel: SubzonaItem["nivel"]): string {
    if (nivel === "confirma") {
      return "bg-red-50 text-red-600 dark:bg-red-500/15 dark:text-red-400";
    }
    if (nivel === "vigilancia") {
      return "bg-amber-50 text-amber-700 dark:bg-amber-500/15 dark:text-amber-400";
    }
    return "bg-slate-100 text-slate-600 dark:bg-white/5 dark:text-slate-400";
  }

  function fillClass(nivel: SubzonaItem["nivel"]): string {
    if (nivel === "confirma") return "bg-red-500";
    if (nivel === "vigilancia") return "bg-amber-500";
    return "bg-emerald-500";
  }

  function valueClass(nivel: SubzonaItem["nivel"]): string {
    if (nivel === "confirma") return "text-red-500";
    if (nivel === "vigilancia") return "text-amber-500";
    return "text-emerald-500";
  }
</script>

<div id="subzonas-panel" class="mt-4">
  <!-- Resumen superior -->
  <div
    id="subzonas-resumen"
    class="flex flex-wrap items-center justify-between gap-3 mb-5 px-2 text-[13px] text-slate-500 dark:text-slate-400"
  >
    <div class="flex flex-wrap items-center gap-2">
      <span
        class="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-white dark:bg-[#1C1C1E] border border-slate-200/60 dark:border-white/10 font-medium text-slate-700 dark:text-slate-200"
      >
        <span class="w-2 h-2 rounded-full bg-red-500"></span>
        {subzonas.n_confirman} confirman (≥ +{subzonas.umbral_confirmacion} σ)
      </span>
      <span
        class="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-white dark:bg-[#1C1C1E] border border-slate-200/60 dark:border-white/10 font-medium text-slate-700 dark:text-slate-200"
      >
        <span class="w-2 h-2 rounded-full bg-amber-500"></span>
        {subzonas.n_vigilancia} en vigilancia (+{subzonas.umbral_vigilancia} a +{subzonas.umbral_confirmacion} σ)
      </span>
    </div>
    {#if subzonas.mes_referencia}
      <span class="font-medium">
        Corte cerrado:
        <strong class="text-slate-900 dark:text-white">{subzonas.mes_referencia}</strong>
        · Landsat 8–9
      </span>
    {/if}
  </div>

  <!-- Grilla de 8 subzonas provinciales del bosque seco -->
  <div
    id="subzonas-grid"
    class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4"
  >
    {#each subzonas.items as item (item.clave)}
      {@const maxZ = maxScale(item.z_msavi, subzonas.umbral_confirmacion)}
      <div
        class="flex flex-col justify-between bg-white dark:bg-[#1C1C1E] p-5 rounded-3xl shadow-sm border border-slate-200/60 dark:border-white/5"
      >
        <div>
          <div class="flex items-start justify-between gap-2 mb-1">
            <h3 class="text-base font-semibold text-[#1D1D1F] dark:text-white tracking-tight">
              {item.nombre}
            </h3>
            <span
              class="px-2.5 py-0.5 rounded-full text-[10px] font-semibold tracking-wider uppercase shrink-0 {badgeClass(item.nivel)}"
            >
              {item.estado}
            </span>
          </div>
          <p class="text-[12px] text-slate-500 dark:text-slate-400 leading-snug min-h-[32px]">
            {item.sector}
          </p>
        </div>

        <div class="mt-3">
          <div class="flex items-baseline justify-between mb-2">
            <span class="text-2xl font-semibold tracking-tight {valueClass(item.nivel)}">
              {item.z_msavi > 0 ? "+" : ""}{item.z_msavi.toFixed(2)} σ
            </span>
            <span class="text-[11px] font-mono text-slate-400 dark:text-slate-500">
              MSAVI {item.msavi.toFixed(2)}
            </span>
          </div>

          <!-- Mini barra con marcador del umbral +1.5 σ -->
          <div class="relative w-full h-2.5 bg-[#F5F5F7] dark:bg-black rounded-full overflow-hidden">
            <div
              class="absolute top-0 left-0 h-full rounded-full transition-all duration-700 {fillClass(item.nivel)}"
              style="width: {barPct(item.z_msavi, maxZ)}%"
            ></div>
            <div
              class="absolute top-0 bottom-0 w-[2px] bg-slate-900 dark:bg-white z-10"
              style="left: {umbralPct(subzonas.umbral_confirmacion, maxZ)}%"
              title="Umbral +{subzonas.umbral_confirmacion} σ"
            ></div>
          </div>

          <div class="flex items-center justify-between mt-3 pt-2.5 border-t border-slate-200/60 dark:border-white/5 text-[11px] text-slate-500 dark:text-slate-400">
            <span>{item.area_bosque_km2.toLocaleString("es-PE")} km² bosque</span>
            <span>{item.mes} · {Math.round(item.cobertura * 100)}% útil</span>
          </div>
        </div>
      </div>
    {/each}
  </div>
</div>

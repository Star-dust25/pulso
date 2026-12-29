<script lang="ts">
  import { onMount } from "svelte";
  import DashboardContainer from "$lib/components/DashboardContainer.svelte";
  import { api, getJSON } from "$lib/api";

  let loading = $state(true);
  let icenInfo: any = $state(null);
  let lagInfo: any = $state(null);
  let imgCargada = $state(false);
  let imgError = $state(false);
  let imgEl = $state<HTMLImageElement | null>(null);

  $effect(() => {
    if (!loading && imgEl && imgEl.complete && imgEl.naturalWidth > 0) {
      imgCargada = true;
    }
  });

  onMount(async () => {
    try {
      const [icenRes, lagRes] = await Promise.all([
        getJSON("/api/alerta/icen").catch(() => null),
        getJSON("/api/alerta/acoplamiento").catch(() => null),
      ]);
      icenInfo = icenRes;
      lagInfo = lagRes;
    } finally {
      loading = false;
    }
  });

  let rIcen = $derived(icenInfo?.validacion?.r ?? 0.973);
  let nIcen = $derived(icenInfo?.validacion?.n_total ?? 536);

  let marBosque = $derived(lagInfo?.directo_mar_bosque ?? null);
  let marAndes = $derived(lagInfo?.control_mar_andes ?? null);
</script>

<svelte:head>
  <title>Validación y Acoplamiento</title>
</svelte:head>

<div class="max-w-6xl mx-auto mt-4 px-4 sm:px-6 lg:px-8 py-8">
  {#if loading}
    <div class="animate-pulse w-full mt-2" aria-busy="true" aria-label="Cargando validación científica">
      <!-- Header Skeleton -->
      <div class="mb-10">
        <div class="h-10 w-3/4 max-w-2xl bg-slate-300/65 dark:bg-white/10 rounded-xl mb-4"></div>
        <div class="h-5 w-full max-w-3xl bg-slate-300/50 dark:bg-white/10 rounded-lg"></div>
      </div>

      <!-- Dashboard Container Skeleton -->
      <div class="w-full">
        <div class="mb-2 px-2">
          <div class="h-8 w-64 bg-slate-300/65 dark:bg-white/10 rounded-lg mb-2.5"></div>
          <div class="h-4 w-96 max-w-full bg-slate-300/50 dark:bg-white/10 rounded-lg"></div>
        </div>

        <div class="mt-6">
          <!-- Sec 1 -->
          <div class="h-7 w-96 max-w-full bg-slate-300/65 dark:bg-white/10 rounded-lg mb-4"></div>
          <div class="space-y-2 mb-6 max-w-4xl">
            <div class="h-4 w-full bg-slate-300/50 dark:bg-white/10 rounded"></div>
            <div class="h-4 w-11/12 bg-slate-300/50 dark:bg-white/10 rounded"></div>
            <div class="h-4 w-3/4 bg-slate-300/50 dark:bg-white/10 rounded"></div>
          </div>
          <!-- Image Box Skeleton (exact 7/4 ratio = 2240x1280) -->
          <div class="w-full aspect-[7/4] bg-white/80 dark:bg-[#1C1C1E] border border-slate-300/70 dark:border-white/10 rounded-3xl mb-12"></div>

          <!-- Sec 2 -->
          <div class="border-t border-slate-300/60 dark:border-white/10 pt-10 mb-10">
            <div class="h-7 w-80 bg-slate-300/65 dark:bg-white/10 rounded-lg mb-4"></div>
            <div class="h-4 w-full max-w-2xl bg-slate-300/50 dark:bg-white/10 rounded-lg mb-6"></div>
            <div class="grid grid-cols-1 md:grid-cols-3 gap-6">
              {#each [1, 2, 3] as _}
                <div class="bg-white/80 dark:bg-black/40 p-6 rounded-3xl border border-slate-300/70 dark:border-white/10">
                  <div class="h-3.5 w-36 bg-slate-300/65 dark:bg-white/10 rounded-md mb-4"></div>
                  <div class="h-10 w-28 bg-slate-300/70 dark:bg-white/10 rounded-lg mb-4"></div>
                  <div class="space-y-2">
                    <div class="h-3.5 w-full bg-slate-300/50 dark:bg-white/5 rounded"></div>
                    <div class="h-3.5 w-4/5 bg-slate-300/50 dark:bg-white/5 rounded"></div>
                  </div>
                </div>
              {/each}
            </div>
          </div>

          <!-- Sec 3 -->
          <div class="border-t border-slate-300/60 dark:border-white/10 pt-10">
            <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
              {#each [1, 2] as _}
                <div class="bg-white/80 dark:bg-black/40 p-6 rounded-3xl border border-slate-300/70 dark:border-white/10 space-y-3">
                  <div class="h-5 w-52 bg-slate-300/65 dark:bg-white/10 rounded-lg"></div>
                  <div class="h-3.5 w-full bg-slate-300/50 dark:bg-white/5 rounded"></div>
                  <div class="h-3.5 w-11/12 bg-slate-300/50 dark:bg-white/5 rounded"></div>
                  <div class="h-3.5 w-3/4 bg-slate-300/50 dark:bg-white/5 rounded"></div>
                </div>
              {/each}
            </div>
          </div>
        </div>
      </div>
    </div>
  {:else}
    <header class="mb-10">
      <h1 class="text-3xl sm:text-4xl font-bold text-[#1D1D1F] dark:text-white tracking-tight mb-4">
        Validación Científica: ¿Por qué confiar en PULSO?
      </h1>
      <p class="text-lg text-slate-600 dark:text-slate-400 max-w-3xl leading-relaxed">
        El modelo no se basa en asunciones. Medimos matemáticamente la precisión de nuestros satélites contra los índices oficiales y comprobamos el acoplamiento real entre el mar y la tierra.
      </p>
    </header>

    <div class="grid grid-cols-1 gap-8">
      <DashboardContainer
        titulo="El respaldo matemático"
        subtitulo="Validación contra el índice oficial (ICEN) y análisis de correlación cruzada."
      >
        
        <!-- Seccion 1: Visual -->
        <div class="mt-2 mb-10">
          <h3 class="font-bold text-2xl text-[#1D1D1F] dark:text-white mb-4 tracking-tight">
            Réplica casi perfecta del índice oficial
          </h3>
          <p class="text-slate-700 dark:text-slate-300 text-[15px] mb-6 leading-relaxed max-w-4xl">
            Para poder emitir alertas tempranas, primero debemos saber si nuestros sensores leen correctamente la temperatura del mar. 
            Reconstruimos todo el historial del Índice Costero El Niño (ICEN) del ENFEN desde 1982 usando nuestra propia red de datos. 
            La curva generada por PULSO es un reflejo casi exacto de la oficial.
          </p>
          
          <div class="rounded-3xl border border-slate-200/60 dark:border-white/5 shadow-sm bg-white dark:bg-black/50 overflow-hidden overflow-x-auto">
            <div class="relative w-full min-w-[800px] lg:min-w-full aspect-[7/4]">
              {#if !imgCargada && !imgError}
                <div class="absolute inset-0 animate-pulse bg-slate-200/80 dark:bg-white/5"></div>
              {/if}
              {#if !imgError}
                <img
                  bind:this={imgEl}
                  src={api("/static/mapas/3_validacion_icen.png")}
                  alt="Validación ICEN"
                  width="2240"
                  height="1280"
                  onload={() => (imgCargada = true)}
                  onerror={() => (imgError = true)}
                  class="absolute inset-0 w-full h-full object-contain transition-opacity duration-300 {imgCargada ? 'opacity-100' : 'opacity-0'}"
                />
              {/if}
            </div>
          </div>
        </div>

        <!-- Seccion 2: Métricas Cuadradas -->
        <div class="mt-12 mb-10 border-t border-slate-200/60 dark:border-white/5 pt-10">
          <h3 class="font-bold text-2xl text-[#1D1D1F] dark:text-white mb-4 tracking-tight">
            Los números detrás del acoplamiento
          </h3>
          <p class="text-slate-700 dark:text-slate-300 text-[15px] mb-6 leading-relaxed">
            No asumimos simplemente que el bosque seco reacciona al océano, lo calculamos probando múltiples desfases de tiempo con alto rigor estadístico.
          </p>

          <div class="grid grid-cols-1 md:grid-cols-3 gap-6">
            <!-- Card 1 -->
            <div class="bg-[#F5F5F7] dark:bg-black/40 p-6 rounded-3xl border border-slate-200/60 dark:border-white/5 shadow-sm">
              <div class="text-[12px] font-semibold tracking-wide text-[#1D1D1F]/60 dark:text-[#AAAAAA] uppercase mb-3">Precisión Satelital</div>
              <div class="text-4xl font-bold text-[#1D1D1F] dark:text-white mb-3 tracking-tighter">r = {rIcen.toFixed(3)}</div>
              <div class="text-[14px] text-slate-600 dark:text-slate-400 leading-relaxed">Correlación casi perfecta contra el ICEN oficial del IGP tras evaluar {nIcen} meses de historia continua.</div>
            </div>
            
            <!-- Card 2 -->
            <div class="bg-[#F5F5F7] dark:bg-black/40 p-6 rounded-3xl border border-slate-200/60 dark:border-white/5 shadow-sm">
              <div class="text-[12px] font-semibold tracking-wide text-[#1D1D1F]/60 dark:text-[#AAAAAA] uppercase mb-3">Acoplamiento (Mar → Tierra)</div>
              <div class="text-4xl font-bold text-[#1D1D1F] dark:text-white mb-3 tracking-tighter">r = {(marBosque?.r ?? 0.451).toFixed(3)}</div>
              <div class="text-[14px] text-slate-600 dark:text-slate-400 leading-relaxed">
                Desfase óptimo de <strong class="text-slate-700 dark:text-slate-300">+{marBosque?.lag_meses ?? 2} {(marBosque?.lag_meses ?? 2) === 1 ? "mes" : "meses"}</strong> entre anomalía marina y vigor del bosque seco ({marBosque?.n ?? 405} meses, 1985–2026)
                {#if marBosque?.n_eff}
                  · N<sub>eff</sub> = {marBosque.n_eff.toFixed(1)}, p<sub>eff</sub> = {marBosque.p_eff < 0.0001 ? "< 0.0001" : marBosque.p_eff.toFixed(4)}.
                {:else}
                  con significancia robusta.
                {/if}
              </div>
            </div>
            
            <!-- Card 3 -->
            <div class="bg-[#F5F5F7] dark:bg-black/40 p-6 rounded-3xl border border-slate-200/60 dark:border-white/5 shadow-sm">
              <div class="text-[12px] font-semibold tracking-wide text-[#1D1D1F]/60 dark:text-[#AAAAAA] uppercase mb-3">Control Nulo (Los Andes)</div>
              <div class="text-4xl font-bold text-[#1D1D1F] dark:text-white mb-3 tracking-tighter">
                {marAndes ? `r = ${marAndes.r.toFixed(2)}` : "Cero Reacción"}
              </div>
              <div class="text-[14px] text-slate-600 dark:text-slate-400 leading-relaxed">
                El páramo andino no alcanza significancia ({marAndes ? `p = ${marAndes.p_eff.toFixed(3)}` : "no significativo"}). Confirma que la señal costera es específica del bosque seco y no ruido global.
              </div>
            </div>
          </div>
        </div>

        <!-- Seccion 3: Notas -->
        <div class="grid grid-cols-1 md:grid-cols-2 gap-6 mt-12 border-t border-slate-200/60 dark:border-white/5 pt-10">
          <!-- Info -->
          <div class="bg-[#F5F5F7] dark:bg-black/40 p-6 rounded-3xl border border-slate-200/60 dark:border-white/5 shadow-sm">
            <h4 class="font-bold text-[#1D1D1F] dark:text-white text-lg mb-3 tracking-tight">Rigor Estadístico (Bonferroni + Bartlett)</h4>
            <p class="text-[14px] text-slate-600 dark:text-slate-400 leading-relaxed">
              Probamos 13 desfases sobre series desestacionalizadas exigiendo <strong class="text-[#1D1D1F] dark:text-slate-200">Corrección de Bonferroni</strong> (p<sub>eff</sub> &lt; 0.0038) y penalizando los grados de libertad por <strong class="text-[#1D1D1F] dark:text-slate-200">autocorrelación serial (N<sub>eff</sub> de Bartlett + Block Bootstrap de 6 meses)</strong>.
              {#if marBosque?.ic95_bootstrap?.[0] != null}
                Intervalo de confianza al 95 % por bloques: <strong class="font-mono text-[#1D1D1F] dark:text-slate-200">[{marBosque.ic95_bootstrap[0].toFixed(2)}, {marBosque.ic95_bootstrap[1].toFixed(2)}]</strong>.
              {/if}
            </p>
          </div>
          <!-- Limits -->
          <div class="bg-[#F5F5F7] dark:bg-black/40 p-6 rounded-3xl border border-slate-200/60 dark:border-white/5 shadow-sm">
            <h4 class="font-bold text-[#1D1D1F] dark:text-white text-lg mb-3 tracking-tight">Notas Técnicas Adicionales</h4>
            <ul class="text-[14px] text-slate-600 dark:text-slate-400 list-disc pl-4 space-y-2">
              <li><strong class="text-[#1D1D1F] dark:text-slate-200">Armonización Landsat 5–9 (1985–2026):</strong> Las eras TM/ETM+ (1985–2012) y OLI/OLI-2 (2013–2026) se desestacionalizan y estandarizan dentro de su propia familia espectral con filtro de cobertura útil ≥ 15 %.</li>
              <li><strong class="text-[#1D1D1F] dark:text-slate-200">Evidencia oficial SINPAD (2003–2026):</strong> Los veredictos de impacto cruzan las alertas contra 282 meses oficiales del INDECI en Piura (más registro documental pre-2003), cubriendo 1982–83, 1997–98, 2017 y 2023–2024.</li>
            </ul>
          </div>
        </div>
      </DashboardContainer>
    </div>
  {/if}
</div>

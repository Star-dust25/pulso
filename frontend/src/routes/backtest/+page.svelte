<script lang="ts">
  import { onMount } from "svelte";
  import DashboardContainer from "$lib/components/DashboardContainer.svelte";
  import { api } from "$lib/api";

  let loading = $state(true);
  let laminaActiva = $state<"2017" | "1998" | "1983">("2017");

  const LAMINAS = {
    "2017": {
      etiqueta: "2015–16 vs. 2017",
      tituloContenedor: "Contraste Dosis–Respuesta (2015–16 vs. 2017)",
      subtituloContenedor: "Desborde del Río Piura, 27 de marzo de 2017 (3,468 m³/s · 72,965 damnificados)",
      encabezado: "El problema: Un mar caliente no equivale a desastre",
      descripcion:
        "El Niño de 2015–16 calentó el mar mucho más (+2.51 °C) que el evento de 2017 (+2.03 °C). Los indicadores oceánicos catalogaron a 2015 como \"FUERTE\" y a 2017 como \"MODERADO\", pero 2017 dejó 12 veces más damnificados. La Etapa 2 en el bosque seco (z = +3.21 σ en feb-2017) confirmó la catástrofe 26 días antes del desborde.",
      archivo: "/static/mapas/5_dos_etapas_2015_vs_2017.png",
      alt: "Comparación de dos etapas: El Niño 2015-16 vs Niño Costero 2017",
    },
    "1998": {
      etiqueta: "Mega-Niño 1997–98 vs. 2023–24",
      tituloContenedor: "Validación Multi-Evento (1997–98 y 2023–24)",
      subtituloContenedor: "Constelación histórica Landsat 5–7 (1998) y constelación moderna Landsat 8–9 (2023–24)",
      encabezado: "La hipótesis se sostiene décadas atrás: 1997–98 (+28 días) y 2023–24",
      descripcion:
        "En el Mega-Niño 1997–98, Landsat 5/7 detectó un salto extraordinario del bosque seco en enero de 1998 (z = +4.29 σ, llegando a +4.64 σ en febrero), confirmando la Alerta Roja +28 días antes del desastre del 1 de marzo de 1998. En 2023–24, aunque el ciclón súbito Yaku golpeó antes del cierre mensual, la Etapa 2 confirmó toda la fase cálida del Niño Costero (z = +3.35 σ).",
      archivo: "/static/mapas/7_dos_etapas_1997_vs_2023.png",
      alt: "Validación de dos etapas: Mega-Niño 1997-98 vs Yaku y Niño Costero 2023-24",
    },
    "1983": {
      etiqueta: "FEN 1982–83 vs. Filtro 2006–07",
      tituloContenedor: "Alcance desde 1982 y Filtro de Falsas Alarmas",
      subtituloContenedor: "Precursor oceánico en el Mega-Niño 1982–83 (+244 días) y descarte territorial en 2006–07",
      encabezado: "Límite instrumental pre-1985 y rechazo de 25 falsas alarmas marinas",
      descripcion:
        "En el Mega-Niño 1982–83 aún no existían capturas Landsat a 30 m sobre Piura (inician en 1985), pero la Etapa 1 (OISST diario) anticipó la anomalía extrema (+4.23 °C) con +244 días. Desde 1985, cada calentamiento marino sin lluvias severas en tierra —como los 176 días de alerta oceánica de 2006–07 (+1.62 °C, z = +0.18 σ)— fue filtrado por el bosque seco sin falsos positivos.",
      archivo: "/static/mapas/8_dos_etapas_1983_vs_2006.png",
      alt: "Alcance histórico: Mega-Niño 1982-83 vs Falsa alarma oceánica 2006-07",
    },
  } as const;

  let actual = $derived(LAMINAS[laminaActiva]);
  let imgCargada = $state(false);
  let imgError = $state(false);
  let imgEl = $state<HTMLImageElement | null>(null);

  $effect(() => {
    actual.archivo;
    imgError = false;
    if (imgEl && imgEl.complete && imgEl.naturalWidth > 0) {
      imgCargada = true;
    } else {
      imgCargada = false;
    }
  });

  onMount(() => {
    loading = false;
  });
</script>

<svelte:head>
  <title>Backtest Histórico — PULSO</title>
</svelte:head>

<div class="max-w-6xl mx-auto mt-4 px-4 sm:px-6 lg:px-8 py-8">
  {#if loading}
    <div class="animate-pulse w-full mt-2" aria-busy="true" aria-label="Cargando backtest histórico">
      <!-- Header Skeleton -->
      <div class="mb-8">
        <div class="h-10 w-3/4 max-w-2xl bg-slate-300/65 dark:bg-white/10 rounded-xl mb-4"></div>
        <div class="h-5 w-full max-w-3xl bg-slate-300/50 dark:bg-white/10 rounded-lg"></div>
      </div>

      <!-- Selector de láminas Skeleton -->
      <div class="mb-8">
        <div class="inline-flex bg-[#AAAAAA]/20 dark:bg-white/10 rounded-full p-1.5 shadow-inner gap-1">
          <div class="h-10 w-36 bg-slate-300/65 dark:bg-white/15 rounded-full"></div>
          <div class="h-10 w-52 bg-slate-300/45 dark:bg-white/5 rounded-full"></div>
          <div class="h-10 w-48 bg-slate-300/45 dark:bg-white/5 rounded-full"></div>
        </div>
      </div>

      <!-- Dashboard Container Skeleton -->
      <div class="w-full">
        <div class="mb-2 px-2">
          <div class="h-8 w-80 bg-slate-300/65 dark:bg-white/10 rounded-lg mb-2.5"></div>
          <div class="h-4 w-full max-w-xl bg-slate-300/50 dark:bg-white/10 rounded-lg"></div>
        </div>

        <div class="mt-6">
          <div class="h-7 w-96 max-w-full bg-slate-300/65 dark:bg-white/10 rounded-lg mb-4"></div>
          <div class="space-y-2 mb-6 max-w-4xl">
            <div class="h-4 w-full bg-slate-300/50 dark:bg-white/10 rounded"></div>
            <div class="h-4 w-11/12 bg-slate-300/50 dark:bg-white/10 rounded"></div>
            <div class="h-4 w-2/3 bg-slate-300/50 dark:bg-white/10 rounded"></div>
          </div>

          <!-- Image Box Skeleton (exact 15/8 ratio = 2400x1280) -->
          <div class="w-full aspect-[15/8] bg-white/80 dark:bg-[#1C1C1E] border border-slate-300/70 dark:border-white/10 rounded-3xl mb-12"></div>

          <div class="border-t border-slate-300/60 dark:border-white/10 pt-10 mb-10">
            <div class="h-7 w-80 bg-slate-300/65 dark:bg-white/10 rounded-lg mb-4"></div>
            <div class="h-4 w-full max-w-2xl bg-slate-300/50 dark:bg-white/10 rounded-lg mb-6"></div>

            <!-- 3 Cards Skeleton -->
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

            <!-- Tabla resumen multi-evento Skeleton -->
            <div class="mt-6 bg-white/80 dark:bg-black/40 p-6 rounded-3xl border border-slate-300/70 dark:border-white/10 space-y-4">
              <div class="h-3.5 w-80 max-w-full bg-slate-300/65 dark:bg-white/10 rounded"></div>
              {#each [1, 2, 3, 4] as _}
                <div class="grid grid-cols-4 gap-4 pt-3 border-t border-slate-200/70 dark:border-white/5">
                  <div class="h-4 w-4/5 bg-slate-300/60 dark:bg-white/10 rounded"></div>
                  <div class="h-4 w-16 bg-slate-300/55 dark:bg-white/10 rounded"></div>
                  <div class="h-4 w-11/12 bg-slate-300/50 dark:bg-white/5 rounded"></div>
                  <div class="h-4 w-24 ml-auto bg-slate-300/60 dark:bg-white/10 rounded"></div>
                </div>
              {/each}
            </div>
          </div>

          <div class="border-t border-slate-300/60 dark:border-white/10 pt-10">
            <!-- 2 Notes Skeleton -->
            <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
              {#each [1, 2] as _}
                <div class="bg-white/80 dark:bg-black/40 p-6 rounded-3xl border border-slate-300/70 dark:border-white/10 space-y-3">
                  <div class="h-5 w-48 bg-slate-300/65 dark:bg-white/10 rounded-lg"></div>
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
    <header class="mb-8">
      <h1 class="text-3xl sm:text-4xl font-bold text-[#1D1D1F] dark:text-white tracking-tight mb-4">
        Backtest Histórico (1982–2026): Cuando el océano engaña y el territorio confirma
      </h1>
      <p class="text-lg text-slate-600 dark:text-slate-400 max-w-3xl leading-relaxed">
        Evaluación retrospectiva de 44 años de océano (NOAA OISST) y 42 años de bosque seco a 30 m (Landsat 5–9) sobre los grandes eventos El Niño en Piura.
      </p>
    </header>

    <!-- Selector de laminas comparativas Clean Minimalism -->
    <div class="mb-8 overflow-x-auto pb-1">
      <div class="inline-flex bg-[#AAAAAA]/20 dark:bg-white/10 rounded-full p-1.5 shadow-inner min-w-max">
        {#each Object.entries(LAMINAS) as [id, item]}
          <button
            type="button"
            onclick={() => (laminaActiva = id as "2017" | "1998" | "1983")}
            class="px-5 py-2.5 font-medium text-sm transition-all rounded-full whitespace-nowrap
              {laminaActiva === id
                ? 'bg-[#007AFF] text-white shadow-sm'
                : 'text-[#1D1D1F]/60 hover:text-[#1D1D1F] dark:text-[#AAAAAA] dark:hover:text-white'}"
          >
            {item.etiqueta}
          </button>
        {/each}
      </div>
    </div>

    <div class="grid grid-cols-1 gap-8">
      <DashboardContainer
        titulo={actual.tituloContenedor}
        subtitulo={actual.subtituloContenedor}
      >
        
        <!-- Seccion 1: El Problema Visual -->
        <div class="mt-2 mb-10">
          <h3 class="font-bold text-2xl text-[#1D1D1F] dark:text-white mb-4 tracking-tight">
            {actual.encabezado}
          </h3>
          <p class="text-slate-700 dark:text-slate-300 text-[15px] mb-6 leading-relaxed max-w-4xl">
            {actual.descripcion}
          </p>
          
          <!-- Image con espacio reservado (15:8 exacto) y skeleton hasta que termine de cargar -->
          <div class="rounded-3xl border border-slate-200/60 dark:border-white/5 shadow-sm bg-white dark:bg-black/50 overflow-hidden overflow-x-auto">
            {#key actual.archivo}
              <div class="relative w-full min-w-[780px] lg:min-w-full aspect-[15/8]">
                {#if !imgCargada && !imgError}
                  <div class="absolute inset-0 animate-pulse bg-slate-200/80 dark:bg-white/5"></div>
                {/if}
                {#if !imgError}
                  <img
                    bind:this={imgEl}
                    src={api(actual.archivo)}
                    alt={actual.alt}
                    width="2400"
                    height="1280"
                    onload={() => (imgCargada = true)}
                    onerror={() => (imgError = true)}
                    class="absolute inset-0 w-full h-full object-contain transition-opacity duration-300 {imgCargada ? 'opacity-100' : 'opacity-0'}"
                  />
                {/if}
              </div>
            {/key}
          </div>
        </div>

        <!-- Seccion 2: La Ventaja PULSO -->
        <div class="mt-12 mb-10 border-t border-slate-200/60 dark:border-white/5 pt-10">
          <h3 class="font-bold text-2xl text-[#1D1D1F] dark:text-white mb-4 tracking-tight">
            La Solución: Anticipación en dos etapas
          </h3>
          <p class="text-slate-700 dark:text-slate-300 text-[15px] mb-6 leading-relaxed">
            Mientras que los índices oficiales declararon el evento <em>después</em> del desborde, el monitoreo satelital diario de PULSO nos habría dado semanas vitales para actuar.
          </p>

          <div class="grid grid-cols-1 md:grid-cols-3 gap-6">
            <!-- Card 1 -->
            <div class="bg-[#F5F5F7] dark:bg-black/40 p-6 rounded-3xl border border-slate-200/60 dark:border-white/5 shadow-sm">
              <div class="text-[12px] font-semibold tracking-wide text-[#1D1D1F]/60 dark:text-[#AAAAAA] uppercase mb-3">Método Tradicional (ICEN)</div>
              <div class="text-4xl font-bold text-[#1D1D1F] dark:text-white mb-3 tracking-tighter">−5 días</div>
              <div class="text-[14px] text-slate-600 dark:text-slate-400 leading-relaxed">El diagnóstico oficial por 3 medias móviles habría llegado 5 días <strong class="text-slate-700 dark:text-slate-300">después</strong> del desborde de 2017.</div>
            </div>
            <!-- Card 2 -->
            <div class="bg-[#F5F5F7] dark:bg-black/40 p-6 rounded-3xl border border-slate-200/60 dark:border-white/5 shadow-sm">
              <div class="text-[12px] font-semibold tracking-wide text-[#1D1D1F]/60 dark:text-[#AAAAAA] uppercase mb-3">PULSO Etapa 1 (Océano)</div>
              <div class="text-4xl font-bold text-[#1D1D1F] dark:text-white mb-3 tracking-tighter">+68 días</div>
              <div class="text-[14px] text-slate-600 dark:text-slate-400 leading-relaxed">En 2017 se activó el 18 de enero (y en 1997–98 con <strong class="text-slate-700 dark:text-slate-300">+320 días</strong>). Da margen temprano, pero sola tiene 22 % de precisión.</div>
            </div>
            <!-- Card 3 -->
            <div class="bg-[#F5F5F7] dark:bg-black/40 p-6 rounded-3xl border border-slate-200/60 dark:border-white/5 shadow-sm">
              <div class="text-[12px] font-semibold tracking-wide text-[#1D1D1F]/60 dark:text-[#AAAAAA] uppercase mb-3">PULSO Etapa 2 (Territorio)</div>
              <div class="text-4xl font-bold text-[#1D1D1F] dark:text-white mb-3 tracking-tighter">+26 a +28 d</div>
              <div class="text-[14px] text-slate-600 dark:text-slate-400 leading-relaxed">Confirmó <strong class="text-slate-700 dark:text-slate-300">+26 días antes</strong> en 2017 (z = +3.21 σ) y <strong class="text-slate-700 dark:text-slate-300">+28 días antes</strong> en el Mega-Niño 1997–98 (z = +4.29 σ).</div>
            </div>
          </div>

          <!-- Tabla resumen multi-evento 1982-2026 -->
          <div class="mt-6 bg-[#F5F5F7] dark:bg-black/40 p-6 rounded-3xl border border-slate-200/60 dark:border-white/5 shadow-sm overflow-x-auto">
            <div class="text-[12px] font-semibold tracking-wide text-[#1D1D1F]/60 dark:text-[#AAAAAA] uppercase mb-4">
              Validación retrospectiva sobre grandes eventos (1982–2026 · 32 episodios cerrados evaluables)
            </div>
            <table class="w-full text-left text-[13.5px] border-collapse min-w-[560px]">
              <thead>
                <tr class="border-b border-slate-200/80 dark:border-white/10 text-slate-500 dark:text-slate-400">
                  <th class="pb-2.5 font-semibold">Evento histórico</th>
                  <th class="pb-2.5 font-semibold">Etapa 1 (OISST)</th>
                  <th class="pb-2.5 font-semibold">Etapa 2 (Landsat 5–9, 30 m)</th>
                  <th class="pb-2.5 font-semibold text-right">Resultado</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-slate-200/60 dark:divide-white/5 text-slate-700 dark:text-slate-300">
                <tr>
                  <td class="py-3 font-medium text-[#1D1D1F] dark:text-white">FEN 1982–83 (01-may-1983)</td>
                  <td class="py-3 font-mono">+244 días</td>
                  <td class="py-3 text-slate-500 dark:text-slate-400">Sin cobertura 30 m (previo a Landsat 5 en Piura)</td>
                  <td class="py-3 text-right font-semibold text-emerald-600 dark:text-emerald-400">Detectado (Etapa 1)</td>
                </tr>
                <tr>
                  <td class="py-3 font-medium text-[#1D1D1F] dark:text-white">Mega-Niño 1997–98 (01-mar-1998)</td>
                  <td class="py-3 font-mono">+320 días</td>
                  <td class="py-3"><span class="font-mono font-semibold text-[#1D1D1F] dark:text-white">+28 días</span> (ene-1998, z = +4.29 σ)</td>
                  <td class="py-3 text-right font-semibold text-emerald-600 dark:text-emerald-400">Confirmado a tiempo</td>
                </tr>
                <tr>
                  <td class="py-3 font-medium text-[#1D1D1F] dark:text-white">Niño Costero 2017 (27-mar-2017)</td>
                  <td class="py-3 font-mono">+68 días</td>
                  <td class="py-3"><span class="font-mono font-semibold text-[#1D1D1F] dark:text-white">+26 días</span> (feb-2017, z = +3.21 σ)</td>
                  <td class="py-3 text-right font-semibold text-emerald-600 dark:text-emerald-400">Confirmado a tiempo</td>
                </tr>
                <tr>
                  <td class="py-3 font-medium text-[#1D1D1F] dark:text-white">Yaku / Niño Costero 2023–24</td>
                  <td class="py-3 font-mono">+12 días</td>
                  <td class="py-3"><span class="font-mono">−47 días</span> vs. Yaku (abr-2023, z = +3.05 σ)</td>
                  <td class="py-3 text-right font-semibold text-amber-600 dark:text-amber-400">Tardío ante ciclón súbito</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        <!-- Seccion 3: Notas Adicionales -->
        <div class="grid grid-cols-1 md:grid-cols-2 gap-6 mt-12 border-t border-slate-200/60 dark:border-white/5 pt-10">
          <!-- Info -->
          <div class="bg-[#F5F5F7] dark:bg-black/40 p-6 rounded-3xl border border-slate-200/60 dark:border-white/5 shadow-sm">
            <h4 class="font-bold text-[#1D1D1F] dark:text-white text-lg mb-3 tracking-tight">Complemento, no reemplazo</h4>
            <p class="text-[14px] text-slate-600 dark:text-slate-400 leading-relaxed">
              PULSO no compite con el ENFEN. Los índices oficiales están diseñados para <strong class="text-[#1D1D1F] dark:text-slate-200">diagnosticar</strong> el clima oceánico con rigor retrospectivo. PULSO acopla 42 años de respuesta territorial en el bosque seco para <strong class="text-[#1D1D1F] dark:text-slate-200">filtrar falsas alarmas marinas</strong> (25 descartadas, 0 falsos positivos en Alerta Roja).
            </p>
          </div>
          <!-- Limits -->
          <div class="bg-[#F5F5F7] dark:bg-black/40 p-6 rounded-3xl border border-slate-200/60 dark:border-white/5 shadow-sm">
            <h4 class="font-bold text-[#1D1D1F] dark:text-white text-lg mb-3 tracking-tight">Limitaciones declaradas</h4>
            <ul class="text-[14px] text-slate-600 dark:text-slate-400 list-disc pl-4 space-y-2">
              <li><strong class="text-[#1D1D1F] dark:text-slate-200">Cobertura satelital desde 1985:</strong> La constelación armonizada Landsat 5/7/8/9 cubre 6 de los 7 episodios con daño (incluyendo 1997–98, 2017 y 2023–24); solo 1982–83 es previo a Landsat 5 en Piura.</li>
              <li><strong class="text-[#1D1D1F] dark:text-slate-200">Intercambio precisión vs. sensibilidad:</strong> PULSO detecta el 100 % de los desastres mayores (4/4), pero no emite Alerta Roja en 3 desastres menores (2008, 2015–16 y 2025) ni anticipa ciclones sinópticos rápidos como Yaku.</li>
            </ul>
          </div>
        </div>

      </DashboardContainer>
    </div>
  {/if}
</div>

<script lang="ts">
  import { onMount } from "svelte";
  import { getJSON } from "$lib/api";
  import DashboardContainer from "$lib/components/DashboardContainer.svelte";
  import ThresholdBar from "$lib/components/ThresholdBar.svelte";
  import EvolutionChart from "$lib/components/EvolutionChart.svelte";
  import MsaviBarChart from "$lib/components/MsaviBarChart.svelte";
  import SubzonesPanel from "$lib/components/SubzonesPanel.svelte";
  import IcenOperationalPanel from "$lib/components/IcenOperationalPanel.svelte";
  import UpdateModal from "$lib/components/UpdateModal.svelte";
  import SubscribeAlerts from "$lib/components/SubscribeAlerts.svelte";
  import { fade } from "svelte/transition";

  let data: any = $state(null);
  let loading = $state(true);
  let error = $state("");
  let activeTab = $state("estado"); // 'estado', 'graficos'

  onMount(async () => {
    try {
      data = await getJSON("/api/alerta/estado");
    } catch (err) {
      // getJSON ya distingue entre backend caido, 500 y CORS.
      // Reemplazarlo por un mensaje generico seria perder esa informacion.
      error = err instanceof Error ? err.message : String(err);
      console.error(err);
    } finally {
      loading = false;
    }
  });

  let nivel = $derived(
    data?.etapa1_activa && data?.etapa2_activa
      ? "rojo"
      : data?.etapa1_activa
        ? "ambar"
        : "verde",
  );

  const MESES_EN_ES: Record<string, string> = {
    Jan: "ene", Feb: "feb", Mar: "mar", Apr: "abr", May: "may", Jun: "jun",
    Jul: "jul", Aug: "ago", Sep: "sep", Oct: "oct", Nov: "nov", Dec: "dic",
  };

  function formatFechaEs(raw: string | null | undefined): string {
    if (!raw) return "—";
    const mDia = raw.match(/^(\d{1,2})-([A-Za-z]{3})-(\d{4})$/);
    if (mDia) {
      const mes = MESES_EN_ES[mDia[2]] ?? mDia[2].toLowerCase();
      return `${parseInt(mDia[1], 10)} ${mes} ${mDia[3]}`;
    }
    const mMes = raw.match(/^([A-Za-z]{3})-(\d{4})$/);
    if (mMes) {
      const mes = MESES_EN_ES[mMes[1]] ?? mMes[1].toLowerCase();
      return `${mes[0].toUpperCase()}${mes.slice(1)} ${mMes[2]}`;
    }
    return raw;
  }
</script>

<svelte:head>
  <title>PULSO</title>
</svelte:head>

<div class="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
  <!-- Modal de actualización (solo aparece una vez) -->
  <UpdateModal />
  
  <!-- Header -->

  {#if loading}
    <div class="animate-pulse w-full mt-2">
      <!-- Dashboard Container Skeleton -->
      <div class="w-full">
        <!-- Header Minimalista + Pastillas alineadas a la derecha -->
        <div class="mb-2 px-2">
          <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div class="flex items-center">
              <div class="h-8 w-64 bg-slate-300/60 dark:bg-white/10 rounded-lg"></div>
              <div class="ml-4 h-8 w-8 bg-[#007AFF]/10 dark:bg-[#007AFF]/20 rounded-full shrink-0"></div>
            </div>
            <div class="inline-flex bg-[#AAAAAA]/20 dark:bg-white/10 rounded-full p-1 shadow-inner self-start sm:self-center">
              <div class="h-8 w-20 bg-slate-300/60 dark:bg-white/15 rounded-full"></div>
              <div class="h-8 w-24 bg-slate-300/40 dark:bg-white/5 rounded-full ml-1"></div>
            </div>
          </div>
          <div class="h-4 w-full max-w-xl bg-slate-300/50 dark:bg-white/5 rounded-lg mt-2.5"></div>
        </div>
        
        <!-- Grid -->
        <div class="flex flex-col md:flex-row justify-between gap-8 py-2 mt-4">
          <!-- Col 1 -->
          <div class="flex-1 bg-white dark:bg-[#1C1C1E] rounded-3xl p-8 border border-slate-200/60 dark:border-white/5 shadow-sm">
            <div class="space-y-6">
              <div class="h-4 w-40 bg-slate-200/60 dark:bg-white/10 rounded-md"></div>
              <div class="h-12 w-32 bg-slate-200/60 dark:bg-white/10 rounded-lg"></div>
              <div class="h-3 w-full bg-slate-200/50 dark:bg-white/5 rounded-full mt-8"></div>
              <div class="flex justify-center mt-2">
                <div class="h-3 w-16 bg-slate-200/50 dark:bg-white/5 rounded-md"></div>
              </div>
              <div class="bg-[#F5F5F7] dark:bg-black/40 border border-slate-200/60 dark:border-white/5 rounded-2xl p-5 space-y-4 mt-8">
                <div class="flex justify-between">
                  <div class="h-4 w-20 bg-slate-200/60 dark:bg-white/10 rounded-md"></div>
                  <div class="h-4 w-16 bg-slate-200/60 dark:bg-white/10 rounded-md"></div>
                </div>
                <div class="flex justify-between pt-4 border-t border-slate-200/60 dark:border-white/5">
                  <div class="h-4 w-16 bg-slate-200/60 dark:bg-white/10 rounded-md"></div>
                  <div class="h-4 w-48 bg-slate-200/60 dark:bg-white/10 rounded-md"></div>
                </div>
                <div class="flex justify-between pt-4 border-t border-slate-200/60 dark:border-white/5">
                  <div class="h-4 w-24 bg-slate-200/60 dark:bg-white/10 rounded-md"></div>
                  <div class="h-4 w-20 bg-slate-200/60 dark:bg-white/10 rounded-md"></div>
                </div>
              </div>
            </div>
          </div>
          <!-- Divider -->
          <div class="hidden md:block w-px bg-slate-100 dark:bg-[#111111] self-stretch my-4"></div>
          <!-- Col 2 -->
          <div class="flex-1 bg-white dark:bg-[#1C1C1E] rounded-3xl p-8 border border-slate-200/60 dark:border-white/5 shadow-sm">
            <div class="space-y-6">
              <div class="h-4 w-48 bg-slate-200/60 dark:bg-white/10 rounded-md"></div>
              <div class="h-12 w-32 bg-slate-200/60 dark:bg-white/10 rounded-lg"></div>
              <div class="h-3 w-full bg-slate-200/50 dark:bg-white/5 rounded-full mt-8"></div>
              <div class="flex justify-center mt-2">
                <div class="h-3 w-16 bg-slate-200/50 dark:bg-white/5 rounded-md"></div>
              </div>
              <div class="bg-[#F5F5F7] dark:bg-black/40 border border-slate-200/60 dark:border-white/5 rounded-2xl p-5 space-y-4 mt-8">
                <div class="flex justify-between">
                  <div class="h-4 w-20 bg-slate-200/60 dark:bg-white/10 rounded-md"></div>
                  <div class="h-4 w-24 bg-slate-200/60 dark:bg-white/10 rounded-md"></div>
                </div>
                <div class="flex justify-between pt-4 border-t border-slate-200/60 dark:border-white/5">
                  <div class="h-4 w-16 bg-slate-200/60 dark:bg-white/10 rounded-md"></div>
                  <div class="h-4 w-32 bg-slate-200/60 dark:bg-white/10 rounded-md"></div>
                </div>
                <div class="flex justify-between pt-4 border-t border-slate-200/60 dark:border-white/5">
                  <div class="h-4 w-24 bg-slate-200/60 dark:bg-white/10 rounded-md"></div>
                  <div class="h-4 w-16 bg-slate-200/60 dark:bg-white/10 rounded-md"></div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Alert Banner Skeleton -->
      <div class="h-32 w-full bg-slate-200/60 dark:bg-white/5 rounded-3xl mt-10"></div>
    </div>
  {:else if error}
    <div
      class="bg-red-50 dark:bg-red-900/20 text-red-600 dark:text-red-400 p-5 rounded-xl border border-red-100 dark:border-red-800/50 shadow-sm dark:shadow-none"
    >
      {error}
    </div>
  {:else if data}
    {#snippet selectorVista()}
      <div class="inline-flex bg-[#AAAAAA]/20 dark:bg-white/10 rounded-full p-1 shadow-inner">
        <button
          type="button"
          onclick={() => (activeTab = "estado")}
          class="px-4 py-1.5 font-semibold text-sm transition-all rounded-full
            {activeTab === 'estado'
              ? 'bg-[#007AFF] text-white shadow-sm'
              : 'text-[#1D1D1F]/65 hover:text-[#1D1D1F] dark:text-[#AAAAAA] dark:hover:text-white'}"
        >
          Inicio
        </button>
        <button
          type="button"
          onclick={() => (activeTab = "graficos")}
          class="px-4 py-1.5 font-semibold text-sm transition-all rounded-full
            {activeTab === 'graficos'
              ? 'bg-[#007AFF] text-white shadow-sm'
              : 'text-[#1D1D1F]/65 hover:text-[#1D1D1F] dark:text-[#AAAAAA] dark:hover:text-white'}"
        >
          Gráficos
        </button>
      </div>
    {/snippet}

    <!-- Dashboard Content -->
    {#if activeTab === "estado"}
    <DashboardContainer
      titulo="Monitor de Etapas de Alerta"
      headerRight={selectorVista}
      tourSteps={[
        { element: '#precursor-valor', popover: { title: 'Precursor Oceánico', description: 'Calentamiento diario del mar frente a Piura. Es la primera señal de alerta.' } },
        { element: '#precursor-barra', popover: { title: 'Umbral del mar', description: 'Muestra qué tanto supera el límite de alerta (+0.4 °C).' } },
        { element: '#precursor-detalles', popover: { title: 'Criterio y fecha', description: 'Regla de 15 días seguidos y última lectura de NOAA.' } },
        { element: '#msavi-valor', popover: { title: 'Confirmación Territorial', description: 'Verdor del bosque seco. Si sube fuerte, confirma lluvias reales en tierra.' } },
        { element: '#msavi-barra', popover: { title: 'Umbral en tierra', description: 'La línea marca el punto crítico (+1.5 σ) que confirma el evento.' } },
        { element: '#msavi-detalles', popover: { title: 'Respaldo satelital', description: 'Último mes evaluado con satélites Landsat 8–9.' } }
      ]}
    >
      <div class="grid grid-cols-1 md:grid-cols-2 items-stretch gap-6 py-2">
        <!-- Threshold 1: Precursor Oceánico -->
        <!--
          maxVal=5.0, no 4.0. En agosto de 2026 el precursor llego a +3.84 °C
          con anomalias diarias por encima de +4.2: con el techo en 4.0 la
          barra se satura y parece averiada justo cuando el episodio es mas
          intenso. El rango es solo escala visual, no afecta a ningun calculo.
        -->
        <ThresholdBar
          valor={data.precursor}
          minVal={-1.0}
          maxVal={Math.max(6.0, Math.ceil(data.precursor * 1.35))}
          umbral={data.umbral_precursor}
          titulo="Temperatura del mar"
          valorTexto="{data.precursor > 0 ? '+' : ''}{data.precursor.toFixed(2)}"
          unidadTexto="°C"
          estadoActivo={data.etapa1_activa}
          estadoTexto={data.etapa1_activa ? "Activa" : "Normal"}
          umbralTexto={data.etapa1_activa
            ? `Supera el umbral de +${data.umbral_precursor} °C por más de 15 días seguidos.`
            : `Se activa si el mar supera +${data.umbral_precursor} °C por 15 días seguidos.`}
          fechaTexto={formatFechaEs(data.fecha_precursor)}
          fuenteTexto="NOAA OISST v2.1"
          bgImage="/bg/panel-mar.jpg"
          state={data.etapa1_activa ? "alerta" : "normal"}
          theme="red"
          tourIdPrefix="precursor"
        />

        <!-- Threshold 2: Confirmación Territorial -->
        <!--
          maxVal base 4.0 (2017 llego a ~3.36 y 2023 a ~3.64), autoescalable
          si un episodio extraordinario supera ese techo.
        -->
        <ThresholdBar
          valor={data.z_msavi}
          minVal={-1.5}
          maxVal={Math.max(4.0, Math.ceil(data.z_msavi * 1.35))}
          umbral={data.umbral_msavi}
          titulo="Bosque seco"
          valorTexto="{data.z_msavi > 0 ? '+' : ''}{data.z_msavi.toFixed(2)}"
          unidadTexto="σ"
          estadoActivo={data.etapa2_activa}
          estadoTexto={data.etapa2_activa ? "Confirmada" : "Sin confirmar"}
          umbralTexto={data.etapa2_activa
            ? `El bosque seco reverdeció por encima de +${data.umbral_msavi} σ en el último mes cerrado.`
            : `Confirma lluvias en tierra al superar +${data.umbral_msavi} σ en mes cerrado.`}
          fechaTexto="{formatFechaEs(data.fecha_msavi)}{data.cobertura_msavi != null ? ` (${Math.round(data.cobertura_msavi * 100)}% útil)` : ''}"
          fuenteTexto="Landsat 8–9"
          bgImage="/bg/panel-bosque.jpg"
          state={data.etapa2_activa ? "alerta" : "normal"}
          theme="green"
          tourIdPrefix="msavi"
        />
      </div>

      <!-- Conector visual de cadena: Etapa 1 (Mar) -> Etapa 2 (Tierra) -> Etapa 3 (Río Piura) -->
      <a
        href="/hidrologia"
        class="mt-6 group flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-white/75 dark:bg-[#111824]/72 backdrop-blur-xl hover:border-blue-400/70 dark:hover:border-blue-400/50 rounded-2xl px-5 py-4 border border-white/70 dark:border-white/14 shadow-[0_8px_24px_rgba(15,23,42,0.06)] dark:shadow-[0_10px_30px_rgba(0,0,0,0.35),inset_0_1px_0_rgba(255,255,255,0.07)] transition-all"
      >
        <div class="flex flex-wrap items-center gap-2 sm:gap-3 text-sm font-semibold">
          <span class="inline-flex items-center gap-1.5 text-[#1D1D1F] dark:text-white">
            <span class="w-2.5 h-2.5 rounded-full {data.etapa1_activa ? 'bg-red-500' : 'bg-slate-400'}"></span>
            1. Mar
          </span>
          <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="2.2" stroke="currentColor" class="w-4 h-4 text-slate-400 shrink-0" aria-hidden="true">
            <path stroke-linecap="round" stroke-linejoin="round" d="m8.25 4.5 7.5 7.5-7.5 7.5" />
          </svg>
          <span class="inline-flex items-center gap-1.5 text-[#1D1D1F] dark:text-white">
            <span class="w-2.5 h-2.5 rounded-full {data.etapa2_activa ? 'bg-emerald-500' : 'bg-slate-400'}"></span>
            2. Bosque seco
          </span>
          <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="2.2" stroke="currentColor" class="w-4 h-4 text-slate-400 shrink-0" aria-hidden="true">
            <path stroke-linecap="round" stroke-linejoin="round" d="m8.25 4.5 7.5 7.5-7.5 7.5" />
          </svg>
          <span class="inline-flex items-center gap-1.5 text-blue-600 dark:text-blue-400">
            <span class="relative flex h-2.5 w-2.5">
              <span class="animate-ping absolute inline-flex h-full w-full rounded-full bg-blue-400 opacity-75"></span>
              <span class="relative inline-flex rounded-full h-2.5 w-2.5 bg-blue-500"></span>
            </span>
            3. Río Piura
          </span>
        </div>

        <span class="inline-flex items-center gap-1.5 text-sm font-semibold text-blue-600 dark:text-blue-400 group-hover:translate-x-0.5 transition-transform shrink-0">
          Ver caudal en vivo
          <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="2.2" stroke="currentColor" class="w-4 h-4" aria-hidden="true">
            <path stroke-linecap="round" stroke-linejoin="round" d="M13.5 4.5 21 12m0 0-7.5 7.5M21 12H3" />
          </svg>
        </span>
      </a>
    </DashboardContainer>

    {#if data.subzonas?.disponible}
      <div class="mt-12">
        <DashboardContainer
          titulo="Desagregación Territorial del Bosque Seco"
          subtitulo="Respuesta z(MSAVI) por provincia de Piura sobre su fracción de bosque seco, evitando que el litoral árido diluya las lluvias tempranas del piedemonte."
          tourSteps={[
            { element: '#subzonas-resumen', popover: { title: 'Conteo Provincial', description: 'Resume cuántas de las 8 provincias de Piura ya superan el umbral de confirmación (+1.5 σ) o entraron en vigilancia (+0.75 σ).' } },
            { element: '#subzonas-grid', popover: { title: 'Gradiente Costa–Piedemonte', description: 'Cada tarjeta compara el bosque seco de una provincia contra su propia climatología 2013–2025 usando la constelación Landsat 8–9.' } }
          ]}
        >
          <SubzonesPanel subzonas={data.subzonas} />
        </DashboardContainer>
      </div>
    {/if}

    {#if data.icen}
      <div class="mt-12">
        <DashboardContainer
          titulo="Índice Costero El Niño (ICEN Operativo)"
          subtitulo="Estimación anticipada de la media móvil trimestral en Niño 1+2 corregida por deriva OISST–ERSST, contrastada contra el último boletín oficial del IGP."
          tourSteps={[
            { element: '#icen-valor-box', popover: { title: 'ICEN Corregido por Sesgo', description: 'Media móvil retrasada de 3 meses completos (≥ 25 días observados), calibrada y clasificada según la Nota Técnica ENFEN 01-2024.' } },
            { element: '#icen-igp-box', popover: { title: 'Adelanto Editorial', description: 'El IGP publica el ICEN oficial con 1 a 2 meses de latencia. PULSO anticipa la magnitud con meses cerrados de OISST.' } },
            { element: '#icen-calibracion-box', popover: { title: 'Transparencia de Calibración', description: 'Muestra el valor satelital crudo y el ajuste de sesgo móvil de 10 años aplicado para alinearlo con ERSST v5.' } }
          ]}
        >
          <IcenOperationalPanel icen={data.icen} />
        </DashboardContainer>
      </div>
    {/if}
    {/if}

    {#if activeTab === "graficos"}
      <div class="space-y-8" in:fade={{ duration: 300 }}>
        {#if data.msavi_mensual && data.msavi_mensual.length > 0}
      <!-- Dashboard Content: serie mensual de z(MSAVI), version "en vivo" del
           panel Etapa 2 que ya existe en el backtest historico. Va justo
           debajo del Monitor de Etapas de Alerta, a pedido explicito, para
           que la Etapa 2 no dependa solo del numero suelto de la barra. -->
      <DashboardContainer
        titulo="Confirmación Territorial — Serie Mensual"
        subtitulo="Anomalía z(MSAVI) del bosque seco, últimos meses. El mismo indicador que confirmó el desastre de 2017."
        headerRight={selectorVista}
        tourSteps={[
          { element: '#msavi-chart-canvas', popover: { title: 'Compuestos Mensuales', description: 'Cada barra representa el nivel de verdor promedio (Landsat 8) durante ese mes entero en la región.' } },
          { element: '#msavi-chart-legend', popover: { title: 'Línea de Confirmación', description: 'La línea roja marca el umbral operativo. Si una barra cruza esta línea, confirma el inicio del Niño Costero en tierra.' } }
        ]}
      >
        <div class="pt-2">
          <MsaviBarChart
            data={data.msavi_mensual}
            umbral_msavi={data.umbral_msavi}
          />
        </div>
      </DashboardContainer>
    {/if}

    {#if data.historico && data.historico.length > 0}
      <!-- Dashboard Content: Evolución Histórica -->
      <DashboardContainer
        titulo="Evolución Diaria del Precursor"
        subtitulo="Tendencia térmica en la región Niño 1+2 durante los últimos meses."
        tourSteps={[
          { element: '#evo-chart-canvas', popover: { title: 'Temperaturas en Vivo', description: 'Visualiza la evolución de la anomalía diaria (línea violeta) frente a la tendencia de 30 días (línea azul).' } },
          { element: '#evo-chart-legend', popover: { title: 'Umbrales Críticos', description: 'Las líneas naranja y roja indican los puntos de alerta temprana y riesgo inminente respectivamente.' } }
        ]}
      >
        <div class="pt-2">
          <EvolutionChart
            data={data.historico}
            umbral_precursor={data.umbral_precursor}
            umbral_magnitud={data.umbral_magnitud}
          />
        </div>
      </DashboardContainer>
    {/if}
      </div>
    {/if}
    <!-- Alerta general (Banda principal) Clean Minimalism (Movida abajo) -->
    <div
      class="rounded-3xl p-8 mt-10 shadow-sm border transition-colors
                {nivel === 'ambar'
        ? 'bg-amber-50 text-amber-900 border-amber-200 dark:bg-amber-500/10 dark:border-amber-500/20'
        : nivel === 'rojo'
          ? 'bg-red-50 text-red-900 border-red-200 dark:bg-red-500/10 dark:border-red-500/20'
          : 'bg-emerald-50 text-emerald-900 border-emerald-200 dark:bg-emerald-500/10 dark:border-emerald-500/20'}"
    >
      <div class="flex items-center gap-3 mb-4">
        <span
          class="text-[12px] font-semibold tracking-widest uppercase
                        {nivel === 'ambar'
            ? 'text-amber-700 dark:text-amber-400'
            : nivel === 'rojo'
              ? 'text-red-700 dark:text-red-400'
              : 'text-emerald-700 dark:text-emerald-400'}"
        >
          {nivel === 'ambar'
            ? 'Vigilancia Activa'
            : nivel === 'rojo'
              ? 'Alerta Crítica'
              : 'Condiciones Normales'}
        </span>
      </div>

      <div
        class="text-2xl sm:text-3xl font-semibold mb-4 tracking-tight leading-tight
          {nivel === 'rojo' ? 'text-red-900 dark:text-red-100' : 'text-slate-900 dark:text-slate-100'}"
      >
        {nivel === 'ambar'
          ? 'Precursor oceánico activo: Sin confirmación.'
          : nivel === 'rojo'
            ? 'Alerta Roja: Mar y Territorio coinciden.'
            : 'Litoral y bosque seco en balance estacional.'}
      </div>

      <div class="text-[16px] max-w-4xl leading-relaxed
        {nivel === 'rojo' ? 'text-red-800 dark:text-red-200/80' : 'text-slate-700 dark:text-slate-300'}">
        {nivel === 'ambar'
          ? 'El mar presenta una anomalía térmica sostenida, pero el bosque seco aún no responde. Seguimos monitoreando de cerca la propagación del impacto.'
          : nivel === 'rojo'
            ? 'El precursor oceánico ha sido confirmado por la reacción anómala de la vegetación en la costa norte. Riesgo de lluvias extremas.'
            : 'Tanto el litoral oceánico como la vegetación del bosque seco mantienen un comportamiento habitual para la temporada. Sin anomalías detectadas.'}
      </div>
    </div>
    
    <!-- Módulo de Suscripción a Alertas -->
    <SubscribeAlerts />
  {/if}
</div>

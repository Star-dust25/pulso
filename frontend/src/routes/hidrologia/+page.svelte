<script lang="ts">
  import { onMount } from "svelte";
  import { getJSON } from "$lib/api";
  import HydrologyChart from "$lib/components/HydrologyChart.svelte";

  interface Estacion {
    id: string;
    nombre: string;
    ubicacion: string;
    orden: number;
    amarillo: number;
    naranja: number;
    rojo: number;
    transito_siguiente: string;
    fuente: string;
    ultimo_valor: number | null;
    caudal_07h: number | null;
    promedio_24h: number | null;
    precip_24h: number | null;
    delta_dia: number | null;
    fecha: string | null;
    nivel: string;
  }

  interface PicoEstacion {
    pico: number | null;
    fecha: string | null;
  }

  interface EpisodioComp {
    nombre: string;
    ventana: string;
    nacara: PicoEstacion;
    tambogrande: PicoEstacion;
    sanchez_cerro: PicoEstacion;
    aporte_nacara_tambogrande: number | null;
    aporte_tambogrande_piura: number | null;
  }

  interface AvisoSenamhi {
    id: number;
    estacion?: string;
    rio?: string;
    nivel_codigo?: number;
    nivel_nombre?: string;
    nivel_color?: string;
    ultimo_valor?: number | null;
    ultima_hora?: string | null;
    unidad?: string;
  }

  interface HidrologiaResponse {
    disponible: boolean;
    motivo?: string;
    ultima_fecha_pechp: string;
    nivel_global: string;
    estaciones: Estacion[];
    contexto_sistema: Record<string, { valor: number; fecha: string; unidad: string }>;
    serie_reciente: Array<{
      fecha: string;
      nacara: number | null;
      tambogrande: number | null;
      sanchez_cerro: number | null;
    }>;
    comparativa_historica: EpisodioComp[];
    senamhi: {
      disponible: boolean;
      actualizado?: string;
      avisos: AvisoSenamhi[];
      nivel_nacara?: { nivel_m: number; fecha_hora: string } | null;
    };
    brecha_bajo_piura: {
      estacion_faltante: string;
      transito_estimado: string;
      nota: string;
    };
    nota_metodologica: string;
  }

  let loading = $state(true);
  let error = $state<string | null>(null);
  let datos = $state<HidrologiaResponse | null>(null);
  let mostrarInfoNiveles = $state(false);

  const MESES = [
    "ene", "feb", "mar", "abr", "may", "jun",
    "jul", "ago", "sep", "oct", "nov", "dic",
  ];

  function formatFecha(iso: string | null | undefined): string {
    if (!iso) return "—";
    const [anio, mes, dia] = iso.split("-");
    if (!anio || !mes || !dia) return iso;
    return `${parseInt(dia, 10)} ${MESES[parseInt(mes, 10) - 1]} ${anio}`;
  }

  onMount(async () => {
    try {
      datos = await getJSON<HidrologiaResponse>("/api/hidrologia/cuenca");
    } catch (e) {
      error = e instanceof Error ? e.message : "No se pudieron cargar los datos del río.";
    } finally {
      loading = false;
    }
  });

  function estiloNivel(nivel: string): {
    label: string;
    textCls: string;
    barCls: string;
    dotCls: string;
    ringCls: string;
    pulsa: boolean;
  } {
    switch (nivel) {
      case "rojo":
        return {
          label: "Nivel rojo",
          textCls: "text-red-500",
          barCls: "bg-red-500",
          dotCls: "bg-red-500",
          ringCls: "bg-red-500/50",
          pulsa: true,
        };
      case "naranja":
        return {
          label: "Riesgo alto",
          textCls: "text-orange-500",
          barCls: "bg-orange-500",
          dotCls: "bg-orange-500",
          ringCls: "bg-orange-500/50",
          pulsa: true,
        };
      case "amarillo":
        return {
          label: "Preventivo",
          textCls: "text-amber-500",
          barCls: "bg-amber-400",
          dotCls: "bg-amber-400",
          ringCls: "bg-amber-400/40",
          pulsa: false,
        };
      case "normal":
        return {
          label: "Normal",
          textCls: "text-emerald-500",
          barCls: "bg-emerald-500",
          dotCls: "bg-emerald-500",
          ringCls: "bg-emerald-500/30",
          pulsa: false,
        };
      default:
        return {
          label: "Sin dato",
          textCls: "text-slate-400",
          barCls: "bg-slate-400",
          dotCls: "bg-slate-400",
          ringCls: "bg-slate-400/30",
          pulsa: false,
        };
    }
  }

  function textoMargen(est: Estacion): string {
    const v = est.ultimo_valor;
    if (v === null || v === undefined) return "Sin medición reciente";
    if (v >= est.rojo) {
      return `+${Math.round(v - est.rojo).toLocaleString("es-PE")} m³/s sobre el nivel rojo`;
    }
    if (v >= est.naranja) {
      return `Faltan ${Math.round(est.rojo - v).toLocaleString("es-PE")} m³/s para nivel rojo`;
    }
    if (v >= est.amarillo) {
      return `Faltan ${Math.round(est.naranja - v).toLocaleString("es-PE")} m³/s para riesgo alto`;
    }
    return `Faltan ${Math.round(est.amarillo - v).toLocaleString("es-PE")} m³/s para alerta amarilla`;
  }

  function textoBajada(est: Estacion): string {
    if (est.id === "nacara") return "El agua baja hacia Tambogrande en 6 a 10 horas";
    if (est.id === "tambogrande") return "El agua baja hacia la ciudad de Piura en 14 a 20 horas";
    if (est.id === "sanchez_cerro") return "El agua baja hacia el Bajo Piura en 7 a 8 horas";
    return est.transito_siguiente;
  }

  function nombreVisible(est: Estacion): string {
    if (est.id === "sanchez_cerro") return "Pte. Sánchez Cerro";
    return est.nombre;
  }

  function lugarCorto(est: Estacion): string {
    if (est.id === "nacara") return "Chulucanas (parte alta)";
    if (est.id === "tambogrande") return "Tramo medio";
    if (est.id === "sanchez_cerro") return "Ciudad de Piura";
    return est.ubicacion;
  }

  function pctBarra(valor: number | null, maxEscala: number): number {
    if (valor === null || valor === undefined || maxEscala <= 0) return 0;
    return Math.min(100, Math.max(2, (valor / maxEscala) * 100));
  }

  function formatFechaHora(iso: string | null | undefined): string {
    if (!iso) return "";
    const [fechaPart, horaPart] = iso.split("T");
    const f = formatFecha(fechaPart);
    if (!horaPart) return f;
    const [hh, mm] = horaPart.split(":");
    const h = parseInt(hh, 10);
    if (Number.isNaN(h)) return f;
    const suf = h >= 12 ? "p. m." : "a. m.";
    const h12 = h % 12 === 0 ? 12 : h % 12;
    return `${f}, ${h12}:${mm} ${suf}`;
  }

  function colorAvisoSenamhi(code: number | undefined): {
    dot: string;
    ring: string;
    text: string;
    border: string;
    label: string;
  } {
    if (code === 4) {
      return {
        dot: "bg-red-500",
        ring: "bg-red-500/45",
        text: "text-red-600 dark:text-red-400",
        border: "border-red-300/80 dark:border-red-500/30",
        label: "Nivel rojo",
      };
    }
    if (code === 3) {
      return {
        dot: "bg-orange-500",
        ring: "bg-orange-500/45",
        text: "text-orange-600 dark:text-orange-400",
        border: "border-orange-300/80 dark:border-orange-500/30",
        label: "Riesgo alto",
      };
    }
    if (code === 2) {
      return {
        dot: "bg-amber-400",
        ring: "bg-amber-400/40",
        text: "text-amber-600 dark:text-amber-400",
        border: "border-amber-300/80 dark:border-amber-500/30",
        label: "Preventivo",
      };
    }
    return {
      dot: "bg-emerald-500",
      ring: "bg-emerald-500/35",
      text: "text-emerald-600 dark:text-emerald-400",
      border: "border-slate-300/75 dark:border-white/10",
      label: "Normal",
    };
  }

  function tituloEstacionSenamhi(nombre: string | undefined): string {
    if (!nombre) return "Estación SENAMHI";
    return nombre
      .toLowerCase()
      .split(" ")
      .map((w) => (w ? w[0].toUpperCase() + w.slice(1) : ""))
      .join(" ");
  }

  function fmtNum(v: number | null | undefined, sufijo = " m³/s"): string {
    if (v === null || v === undefined) return "—";
    return `${Math.round(v).toLocaleString("es-PE")}${sufijo}`;
  }
</script>

<svelte:head>
  <title>PULSO · Río Piura</title>
</svelte:head>

<div class="max-w-5xl mx-auto px-4 sm:px-6 pb-20 space-y-5">
  {#if loading}
    <div class="animate-pulse space-y-5" aria-busy="true" aria-label="Cargando datos del río Piura">
      <!-- Skeleton 1: Avisos en vivo del SENAMHI -->
      <div class="space-y-4 pb-6">
        <div class="flex flex-col sm:flex-row sm:items-end justify-between gap-3">
          <div class="flex items-center gap-2.5">
            <div class="h-3 w-3 rounded-full bg-slate-300/80 dark:bg-white/15 shrink-0"></div>
            <div class="h-9 sm:h-10 w-72 sm:w-96 rounded-xl bg-slate-300/60 dark:bg-white/10"></div>
          </div>
          <div class="sm:text-right shrink-0 space-y-1.5">
            <div class="h-3 w-36 sm:ml-auto rounded bg-slate-300/50 dark:bg-white/10"></div>
            <div class="h-6 w-52 sm:ml-auto rounded-lg bg-slate-300/60 dark:bg-white/10"></div>
          </div>
        </div>

        <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
          {#each [0, 1, 2] as _}
            <div class="bg-white dark:bg-[#1A1D24] rounded-2xl p-5 border border-slate-300/75 dark:border-white/10 shadow-xs flex flex-col justify-between gap-4">
              <div>
                <div class="flex items-center gap-2">
                  <div class="h-2.5 w-2.5 rounded-full bg-slate-200 dark:bg-white/15 shrink-0"></div>
                  <div class="h-4 w-20 rounded bg-slate-200/80 dark:bg-white/10"></div>
                </div>
                <div class="h-6 w-40 rounded-lg bg-slate-200/90 dark:bg-white/10 mt-2"></div>
              </div>
              <div class="flex items-baseline justify-between gap-2 pt-3 border-t border-slate-100 dark:border-white/10">
                <div class="flex items-baseline gap-1.5">
                  <div class="h-8 w-20 rounded-lg bg-slate-200/90 dark:bg-white/10"></div>
                  <div class="h-4 w-8 rounded bg-slate-200/70 dark:bg-white/5"></div>
                </div>
                <div class="h-3.5 w-28 rounded bg-slate-200/70 dark:bg-white/5"></div>
              </div>
            </div>
          {/each}
        </div>
      </div>

      <!-- Skeleton 2: Estado del río Piura (PECHP) -->
      <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div class="flex items-center gap-2.5">
          <div class="h-9 sm:h-10 w-64 sm:w-80 rounded-xl bg-slate-300/60 dark:bg-white/10"></div>
          <div class="w-7 h-7 rounded-full bg-blue-500/15 shrink-0"></div>
        </div>
        <div class="sm:text-right shrink-0 space-y-1.5">
          <div class="h-3 w-32 sm:ml-auto rounded bg-slate-300/50 dark:bg-white/10"></div>
          <div class="h-6 w-48 sm:ml-auto rounded-lg bg-slate-300/60 dark:bg-white/10"></div>
        </div>
      </div>

      <!-- Leyenda flotante skeleton -->
      <div class="flex flex-wrap items-center gap-x-6 gap-y-2">
        {#each [0, 1, 2, 3] as _}
          <div class="inline-flex items-center gap-2">
            <div class="w-2.5 h-2.5 rounded-full bg-slate-300/70 dark:bg-white/15"></div>
            <div class="h-4 w-16 rounded bg-slate-300/55 dark:bg-white/10"></div>
          </div>
        {/each}
      </div>

      <!-- Cascada vertical skeleton (3 estaciones + conectores + Bajo Piura) -->
      <div>
        {#each [0, 1, 2] as idx}
          <div class="grid grid-cols-[24px_1fr] sm:grid-cols-[32px_1fr] gap-3 sm:gap-4 items-stretch">
            <div class="relative flex items-center justify-center">
              {#if idx > 0}
                <div class="absolute top-0 bottom-1/2 left-1/2 -translate-x-1/2 w-0.5 bg-slate-300/60 dark:bg-white/10"></div>
              {/if}
              <div class="absolute top-1/2 bottom-0 left-1/2 -translate-x-1/2 w-0.5 bg-slate-300/60 dark:bg-white/10"></div>
              <div class="relative z-10 h-3.5 w-3.5 rounded-full bg-slate-300/80 dark:bg-white/15"></div>
            </div>

            <div class="min-w-0 bg-white dark:bg-[#1A1D24] rounded-2xl px-4 sm:px-5 py-3 border border-slate-300/75 dark:border-white/10 shadow-xs">
              <div class="flex flex-col lg:flex-row lg:items-center justify-between gap-3 lg:gap-8">
                <div class="lg:w-56 shrink-0 space-y-2">
                  <div class="h-6 w-44 rounded-lg bg-slate-200/90 dark:bg-white/10"></div>
                  <div class="h-4 w-32 rounded bg-slate-200/70 dark:bg-white/5"></div>
                </div>
                <div class="flex-1 min-w-0 w-full space-y-2">
                  <div class="h-4 w-20 rounded bg-slate-200/80 dark:bg-white/10"></div>
                  <div class="h-3.5 w-full rounded-full bg-slate-200/80 dark:bg-white/10"></div>
                  <div class="flex justify-between">
                    <div class="h-3.5 w-4 rounded bg-slate-200/70 dark:bg-white/5"></div>
                    <div class="h-3.5 w-20 rounded bg-slate-200/70 dark:bg-white/5"></div>
                    <div class="h-3.5 w-16 rounded bg-slate-200/70 dark:bg-white/5"></div>
                  </div>
                </div>
                <div class="lg:w-40 shrink-0 flex items-baseline lg:justify-end gap-1.5">
                  <div class="h-7 w-20 rounded-lg bg-slate-200/90 dark:bg-white/10"></div>
                  <div class="h-4 w-8 rounded bg-slate-200/70 dark:bg-white/5"></div>
                </div>
              </div>
            </div>
          </div>

          <div class="grid grid-cols-[24px_1fr] sm:grid-cols-[32px_1fr] gap-3 sm:gap-4 min-h-8 items-center">
            <div class="flex justify-center h-full">
              <div class="w-0.5 h-full bg-slate-300/60 dark:bg-white/10"></div>
            </div>
            <div class="py-1.5">
              <div class="h-3.5 w-56 sm:w-72 rounded bg-slate-300/50 dark:bg-white/10"></div>
            </div>
          </div>
        {/each}

        <!-- Bajo Piura skeleton -->
        <div class="grid grid-cols-[24px_1fr] sm:grid-cols-[32px_1fr] gap-3 sm:gap-4 items-stretch">
          <div class="relative flex items-center justify-center">
            <div class="absolute top-0 bottom-1/2 left-1/2 -translate-x-1/2 w-0.5 bg-slate-300/60 dark:bg-white/10"></div>
            <div class="relative z-10 h-3.5 w-3.5 rounded-full border-2 border-dashed border-slate-300/80 dark:border-white/20"></div>
          </div>
          <div class="bg-white/60 dark:bg-[#1A1D24]/60 rounded-2xl px-5 py-3 border border-dashed border-slate-400/60 dark:border-white/15 flex flex-wrap items-center justify-between gap-2">
            <div class="h-4 w-48 rounded bg-slate-300/60 dark:bg-white/10"></div>
            <div class="h-4 w-64 rounded bg-slate-300/50 dark:bg-white/10"></div>
          </div>
        </div>
      </div>

      <!-- Skeleton 3: Evolución del caudal -->
      <div class="mt-12 bg-white dark:bg-[#1A1D24] rounded-3xl p-6 sm:p-7 border border-slate-300/75 dark:border-white/10 shadow-xs space-y-5">
        <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div class="h-8 w-56 rounded-lg bg-slate-200/90 dark:bg-white/10"></div>
          <div class="h-9 w-56 rounded-full bg-slate-200/70 dark:bg-white/10"></div>
        </div>
        <div class="h-60 w-full rounded-2xl bg-slate-200/55 dark:bg-white/5"></div>
      </div>
    </div>
  {:else if error}
    <div class="bg-red-50 dark:bg-red-950/30 border border-red-200 dark:border-red-500/30 rounded-3xl p-6 text-red-700 dark:text-red-300 text-sm">
      {error}
    </div>
  {:else if datos && !datos.disponible}
    <div class="bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-500/30 rounded-3xl p-6 text-amber-800 dark:text-amber-200 text-sm">
      {datos.motivo}
    </div>
  {:else if datos}
  <!-- 1. Avisos en vivo del SENAMHI (arriba del todo cuando hay alertas o lectura horaria activa) -->
  {#if datos.senamhi?.disponible && (datos.senamhi.avisos?.length || datos.senamhi.nivel_nacara)}
    <section class="space-y-4 pb-6" aria-label="Avisos en vivo del SENAMHI">
      <div class="flex flex-col sm:flex-row sm:items-end justify-between gap-3">
        <div class="flex items-center gap-2.5">
          <span class="relative flex h-3 w-3 shrink-0">
            <span class="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
            <span class="relative inline-flex rounded-full h-3 w-3 bg-emerald-500"></span>
          </span>
          <h1 class="text-3xl sm:text-4xl font-bold tracking-tight text-[#1D1D1F] dark:text-white">
            Avisos en vivo del SENAMHI
          </h1>
        </div>

        {#if datos.senamhi.nivel_nacara}
          <div class="sm:text-right shrink-0">
            <div class="text-xs font-medium uppercase tracking-wider text-[#6E6E73] dark:text-[#98989D]">
              Nivel del río en Ñácara
            </div>
            <div class="text-lg sm:text-xl font-bold text-[#1D1D1F] dark:text-white tabular-nums">
              {datos.senamhi.nivel_nacara.nivel_m} m
              <span class="text-sm font-medium text-[#6E6E73] dark:text-[#98989D] ml-1.5">
                {formatFechaHora(datos.senamhi.nivel_nacara.fecha_hora)}
              </span>
            </div>
          </div>
        {/if}
      </div>

      {#if datos.senamhi.avisos?.length}
        <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
          {#each datos.senamhi.avisos as av}
            {@const c = colorAvisoSenamhi(av.nivel_codigo)}
            <div class="bg-white dark:bg-[#1A1D24] rounded-2xl p-5 border {c.border} shadow-xs flex flex-col justify-between gap-4">
              <div class="flex items-start justify-between gap-3">
                <div class="min-w-0">
                  <div class="flex items-center gap-2">
                    <span class="relative flex h-2.5 w-2.5 shrink-0">
                      <span class="animate-ping absolute inline-flex h-full w-full rounded-full opacity-75 {c.ring}"></span>
                      <span class="relative inline-flex rounded-full h-2.5 w-2.5 {c.dot}"></span>
                    </span>
                    <span class="text-sm font-bold {c.text}">{c.label}</span>
                  </div>
                  <h2 class="text-xl font-bold text-[#1D1D1F] dark:text-white leading-snug mt-1">
                    {tituloEstacionSenamhi(av.estacion)}
                  </h2>
                </div>
              </div>

              <div class="flex items-baseline justify-between gap-2 pt-3 border-t border-slate-100 dark:border-white/10">
                {#if av.ultimo_valor !== null && av.ultimo_valor !== undefined}
                  <div class="flex items-baseline gap-1.5 tabular-nums">
                    <span class="text-3xl font-bold tracking-tight text-[#1D1D1F] dark:text-white leading-none">
                      {Math.round(av.ultimo_valor).toLocaleString("es-PE")}
                    </span>
                    <span class="text-sm font-medium text-[#86868B]">m³/s</span>
                  </div>
                {/if}
                {#if av.ultima_hora}
                  <span class="text-xs text-[#6E6E73] dark:text-[#98989D] text-right">
                    {formatFechaHora(av.ultima_hora)}
                  </span>
                {/if}
              </div>
            </div>
          {/each}
        </div>
      {/if}
    </section>
  {/if}

  <!-- 2. Encabezado Estado del río Piura (PECHP) -->
  <header class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
    <div class="flex items-center gap-2.5">
      <h1 class="text-3xl sm:text-4xl font-bold tracking-tight text-[#1D1D1F] dark:text-white">
        Estado del río Piura
      </h1>
      <!-- Tooltip informativo sobre los niveles de alerta -->
      <div
        class="relative group"
        onmouseleave={() => (mostrarInfoNiveles = false)}
        role="group"
      >
        <button
          type="button"
          onclick={() => (mostrarInfoNiveles = !mostrarInfoNiveles)}
          aria-label="¿Cómo se definen los niveles de alerta?"
          aria-expanded={mostrarInfoNiveles}
          class="w-7 h-7 rounded-full bg-blue-500/15 hover:bg-blue-500/25 text-blue-600 dark:text-blue-400 font-bold text-sm flex items-center justify-center transition-colors focus:outline-none focus:ring-2 focus:ring-blue-500/40"
        >
          ?
        </button>

        <div
          class="absolute right-0 sm:left-1/2 sm:right-auto sm:-translate-x-1/2 top-full mt-2.5 w-64 sm:w-80 max-w-[calc(100vw-2rem)] p-4 rounded-2xl bg-white dark:bg-[#1E222B] border border-slate-300/80 dark:border-white/15 shadow-xl z-50 text-left transition-all duration-150
            {mostrarInfoNiveles
              ? 'opacity-100 pointer-events-auto translate-y-0'
              : 'opacity-0 pointer-events-none -translate-y-1 group-hover:opacity-100 group-hover:pointer-events-auto group-hover:translate-y-0'}"
        >
          <div class="text-sm font-bold text-[#1D1D1F] dark:text-white mb-1.5">
            ¿Cómo se miden los niveles?
          </div>
          <p class="text-xs text-[#6E6E73] dark:text-[#A1A1A6] leading-relaxed">
            Se miden comparando el caudal máximo diario (m³/s) con la capacidad del cauce en cada punto, según los umbrales oficiales del PECHP y SENAMHI.
          </p>
        </div>
      </div>
    </div>
    <div class="sm:text-right shrink-0">
      <div class="text-xs font-medium uppercase tracking-wider text-[#6E6E73] dark:text-[#98989D]">
        Último reporte PECHP
      </div>
      <div class="text-lg sm:text-xl font-bold text-[#1D1D1F] dark:text-white mt-0.5 tabular-nums">
        {formatFecha(datos.ultima_fecha_pechp)}, 7:00 a. m.
      </div>
    </div>
  </header>

    <!-- Leyenda flotante de niveles arriba del recorrido -->
    <div class="flex flex-wrap items-center gap-x-6 gap-y-2 text-sm font-semibold text-[#1D1D1F] dark:text-[#E5E5EA]">
      <span class="inline-flex items-center gap-2">
        <span class="w-2.5 h-2.5 rounded-full bg-emerald-500"></span>
        Normal
      </span>
      <span class="inline-flex items-center gap-2">
        <span class="w-2.5 h-2.5 rounded-full bg-amber-400"></span>
        Preventivo
      </span>
      <span class="inline-flex items-center gap-2">
        <span class="w-2.5 h-2.5 rounded-full bg-orange-500"></span>
        Riesgo alto
      </span>
      <span class="inline-flex items-center gap-2">
        <span class="w-2.5 h-2.5 rounded-full bg-red-500"></span>
        Nivel rojo
      </span>
    </div>

    <!-- 1. Cascada vertical compacta (arriba hacia abajo, caben las 3 en pantalla) -->
    <section aria-label="Recorrido del río de arriba hacia abajo">
      {#each datos.estaciones as est, i}
        {@const st = estiloNivel(est.nivel)}
        {@const escalaMax = Math.round(est.rojo * 1.15)}
        {@const pctVal = pctBarra(est.ultimo_valor, escalaMax)}
        {@const pctAmarillo = (est.amarillo / escalaMax) * 100}
        {@const pctNaranja = (est.naranja / escalaMax) * 100}
        {@const pctRojo = (est.rojo / escalaMax) * 100}

        <!-- Fila de estación -->
        <div class="grid grid-cols-[24px_1fr] sm:grid-cols-[32px_1fr] gap-3 sm:gap-4 items-stretch">
          <!-- Riel izquierdo: posicionado en absoluto para no estirar la tarjeta -->
          <div class="relative flex items-center justify-center">
            <!-- Línea entrante desde arriba (excepto el primero) -->
            {#if i > 0}
              <div class="absolute top-0 bottom-1/2 left-1/2 -translate-x-1/2 w-0.5 bg-blue-500/30"></div>
            {/if}
            <!-- Línea saliente hacia abajo -->
            <div class="absolute top-1/2 bottom-0 left-1/2 -translate-x-1/2 w-0.5 {est.id === 'sanchez_cerro' ? 'bg-amber-500/35' : 'bg-blue-500/35'}"></div>
            <!-- Nodo con pulso centrado verticalmente -->
            <div class="relative z-10 flex items-center justify-center w-5 h-5">
              {#if st.pulsa}
                <span class="absolute inline-flex h-full w-full rounded-full opacity-75 animate-ping {st.ringCls}"></span>
              {/if}
              <span class="relative inline-flex rounded-full h-3.5 w-3.5 {st.dotCls}"></span>
            </div>
          </div>

          <!-- Tarjeta horizontal ultra limpia: Nombre | Barra multicolor por zonas | Caudal -->
          <div class="min-w-0 bg-white dark:bg-[#1A1D24] rounded-2xl px-4 sm:px-5 py-3 border border-slate-300/75 dark:border-white/10 shadow-xs">
            <div class="flex flex-col lg:flex-row lg:items-center justify-between gap-3 lg:gap-8">
              <!-- 1. Identidad del punto -->
              <div class="lg:w-56 shrink-0 min-w-0">
                <h2 class="text-xl sm:text-[24px] font-bold text-[#1D1D1F] dark:text-white leading-none sm:whitespace-nowrap">
                  {nombreVisible(est)}
                </h2>
                <p class="text-sm text-[#6E6E73] dark:text-[#98989D] mt-1 leading-snug">
                  {lugarCorto(est)}
                </p>
              </div>

              <!-- 2. Estado y barra multicolor por zonas (Verde -> Amarillo -> Naranja -> Rojo) -->
              <div class="flex-1 min-w-0 w-full space-y-1.5">
                <div class="text-sm font-bold {st.textCls}">
                  {st.label}
                </div>
                <div class="relative h-3.5 w-full rounded-full bg-slate-200/90 dark:bg-white/10 overflow-hidden">
                  <!-- Relleno multicolor recortado exactamente al porcentaje actual -->
                  <div
                    class="absolute inset-0 transition-all duration-500 overflow-hidden"
                    style="
                      clip-path: inset(0 {100 - pctVal}% 0 0 round 9999px);
                      background: linear-gradient(
                        90deg,
                        #10b981 0%,
                        #10b981 {pctAmarillo}%,
                        #f59e0b {pctAmarillo}%,
                        #f59e0b {pctNaranja}%,
                        #f97316 {pctNaranja}%,
                        #f97316 {pctRojo}%,
                        #ef4444 {pctRojo}%,
                        #ef4444 100%
                      );
                    "
                  >
                    <div class="bar-shimmer absolute inset-0"></div>
                  </div>
                  <!-- Marcas verticales siempre visibles -->
                  <div
                    class="absolute top-0 bottom-0 z-10 w-[3px] -translate-x-1/2 {pctVal >= pctAmarillo ? 'bg-white dark:bg-[#111318]' : 'bg-amber-500'}"
                    style="left: {pctAmarillo}%"
                    title="Amarillo: {est.amarillo} m³/s"
                  ></div>
                  <div
                    class="absolute top-0 bottom-0 z-10 w-[3px] -translate-x-1/2 {pctVal >= pctNaranja ? 'bg-white dark:bg-[#111318]' : 'bg-orange-500'}"
                    style="left: {pctNaranja}%"
                    title="Naranja: {est.naranja} m³/s"
                  ></div>
                  <div
                    class="absolute top-0 bottom-0 z-10 w-[3px] -translate-x-1/2 {pctVal >= pctRojo ? 'bg-white dark:bg-[#111318]' : 'bg-red-500'}"
                    style="left: {pctRojo}%"
                    title="Rojo: {est.rojo} m³/s"
                  ></div>
                </div>
                <div class="flex justify-between text-xs sm:text-sm font-medium tabular-nums text-[#6E6E73] dark:text-[#98989D]">
                  <span>0</span>
                  <span class="text-amber-600 dark:text-amber-400">Amarillo {est.amarillo.toLocaleString("es-PE")}</span>
                  <span class="text-red-600 dark:text-red-400">Rojo {est.rojo.toLocaleString("es-PE")}</span>
                </div>
              </div>

              <!-- 3. Número a la derecha -->
              <div class="lg:w-40 shrink-0 flex items-baseline lg:justify-end gap-1.5 leading-none">
                <span class="text-[28px] font-bold tracking-tight text-[#1D1D1F] dark:text-white tabular-nums leading-none">
                  {est.ultimo_valor !== null ? Math.round(est.ultimo_valor).toLocaleString("es-PE") : "—"}
                </span>
                <span class="text-sm font-medium text-[#86868B]">m³/s</span>
              </div>
            </div>
          </div>
        </div>

        <!-- Conector intermedio compacto con corriente animada hacia abajo (crece si el texto salta en móvil) -->
        <div class="grid grid-cols-[24px_1fr] sm:grid-cols-[32px_1fr] gap-3 sm:gap-4 min-h-8 items-stretch">
          <div class="flex justify-center">
            <svg class="w-4 h-full min-h-[32px]" viewBox="0 0 16 32" preserveAspectRatio="none" aria-hidden="true">
              <line
                x1="8" y1="0" x2="8" y2="26"
                stroke="currentColor"
                class="{est.id === 'sanchez_cerro' ? 'text-amber-500/20' : 'text-blue-500/20'}"
                stroke-width="3"
              />
              <line
                x1="8" y1="0" x2="8" y2="26"
                stroke="currentColor"
                class="river-flow-vertical {est.id === 'sanchez_cerro' ? 'text-amber-500/75' : 'text-blue-500'}"
                stroke-width="2.5"
                stroke-dasharray="4 6"
              />
              <path
                d="M4.5 22 L8 28 L11.5 22"
                fill="none"
                stroke="currentColor"
                class="{est.id === 'sanchez_cerro' ? 'text-amber-500/80' : 'text-blue-500'}"
                stroke-width="2"
                stroke-linecap="round"
                stroke-linejoin="round"
              />
            </svg>
          </div>
          <div class="py-1.5 text-sm leading-snug text-[#6E6E73] dark:text-[#98989D] flex items-center">
            {textoBajada(est)}
          </div>
        </div>
      {/each}

      <!-- Nodo final: Bajo Piura (sin medidor oficial) -->
      <div class="grid grid-cols-[24px_1fr] sm:grid-cols-[32px_1fr] gap-3 sm:gap-4 items-stretch">
        <div class="relative flex items-center justify-center">
          <div class="absolute top-0 bottom-1/2 left-1/2 -translate-x-1/2 w-0.5 bg-amber-500/35"></div>
          <div class="relative z-10 flex items-center justify-center w-5 h-5">
            <span class="inline-flex rounded-full h-3.5 w-3.5 border-2 border-dashed border-amber-500/80 bg-[#DCE7F4] dark:bg-[#0D1624]"></span>
          </div>
        </div>
        <div class="bg-white/60 dark:bg-[#1A1D24]/60 rounded-2xl px-5 py-2.5 border border-dashed border-slate-400/70 dark:border-white/15 flex flex-wrap items-center justify-between gap-2">
          <span class="text-sm font-semibold text-amber-700 dark:text-amber-400">
            Bajo Piura (Catacaos y Cura Mori)
          </span>
          <span class="text-sm text-[#6E6E73] dark:text-[#A1A1A6]">
            Sin medidor público oficial en Puente Independencia
          </span>
        </div>
      </div>
    </section>

    <!-- 3. Gráfico de evolución -->
    <section class="mt-12 bg-white dark:bg-[#1A1D24] rounded-3xl p-6 sm:p-7 border border-slate-300/75 dark:border-white/10 shadow-xs">
      <HydrologyChart data={datos.serie_reciente} />
    </section>

    <!-- 3. Comparativa histórica compacta con la crecida actual arriba -->
    {@const maxHistoricoPiura = Math.max(
      ...datos.comparativa_historica.map((e) => e.sanchez_cerro.pico ?? 0),
      1
    )}
    {@const comparativaOrdenada = [...datos.comparativa_historica].reverse()}
    <section class="bg-white dark:bg-[#1A1D24] rounded-3xl p-5 sm:p-6 border border-slate-300/75 dark:border-white/10 shadow-xs space-y-4">
      <h2 class="text-2xl sm:text-3xl font-bold tracking-tight text-[#1D1D1F] dark:text-white">
        Comparación con 2017 y 2023
      </h2>

      <div class="space-y-2.5">
        {#each comparativaOrdenada as ep}
          {@const picoPiura = ep.sanchez_cerro.pico ?? 0}
          {@const pctPiura = Math.min(100, Math.max(4, (picoPiura / maxHistoricoPiura) * 100))}
          {@const pctRedondo = Math.round((picoPiura / maxHistoricoPiura) * 100)}
          {@const esActual = ep.nombre.includes("actual")}

          <div
            class="rounded-2xl px-4 py-3.5 border transition-colors space-y-2.5
              {esActual
                ? 'bg-blue-50/75 dark:bg-blue-500/10 border-blue-300/80 dark:border-blue-400/30'
                : 'bg-[#F4F6F9] dark:bg-[#111318] border-slate-200/80 dark:border-white/5'}"
          >
            <!-- Fila superior alineada verticalmente -->
            <div class="flex items-center justify-between gap-4">
              <div>
                <h3 class="text-base sm:text-lg font-bold text-[#1D1D1F] dark:text-white leading-tight">
                  {esActual ? "Crecida actual (2026)" : ep.nombre}
                </h3>
                {#if ep.sanchez_cerro.fecha}
                  <p class="text-xs sm:text-sm text-[#6E6E73] dark:text-[#98989D]">
                    {formatFecha(ep.sanchez_cerro.fecha)}
                  </p>
                {/if}
              </div>

              <div class="text-right tabular-nums shrink-0">
                <div class="flex items-baseline justify-end gap-1.5 leading-none">
                  <span class="text-2xl font-bold {esActual ? 'text-blue-600 dark:text-blue-400' : 'text-[#1D1D1F] dark:text-white'}">
                    {fmtNum(ep.sanchez_cerro.pico, "")}
                  </span>
                  <span class="text-sm font-medium text-[#86868B]">m³/s</span>
                </div>
                <p class="text-xs text-[#6E6E73] dark:text-[#98989D] mt-0.5">
                  {pctRedondo === 100 ? "Máximo histórico en Piura" : `${pctRedondo}% del pico de 2017`}
                </p>
              </div>
            </div>

            <!-- Barra proporcional comparativa -->
            <div class="relative h-3 w-full rounded-full bg-slate-200/90 dark:bg-white/10 overflow-hidden">
              <div
                class="relative h-full rounded-full overflow-hidden transition-all duration-500
                  {esActual ? 'bg-blue-500' : ep.nombre.includes('2017') ? 'bg-red-500/90' : 'bg-amber-500/90'}"
                style="width: {pctPiura}%"
              >
                {#if esActual}
                  <div class="bar-shimmer absolute inset-0"></div>
                {/if}
              </div>
            </div>

            <!-- Columnas fijas y alineadas en una sola línea en móvil -->
            <div class="grid grid-cols-3 gap-2 sm:gap-4 items-end text-sm tabular-nums">
              <div>
                <span class="text-xs text-[#86868B] block">Chulucanas</span>
                <span class="font-bold text-[#1D1D1F] dark:text-white">{fmtNum(ep.nacara.pico)}</span>
              </div>
              <div>
                <span class="text-xs text-[#86868B] block">Tambogrande</span>
                <span class="font-bold text-[#1D1D1F] dark:text-white">{fmtNum(ep.tambogrande.pico)}</span>
              </div>
              <div class="text-right">
                <span class="text-xs text-[#86868B] block">Piura</span>
                <span class="font-bold {esActual ? 'text-blue-600 dark:text-blue-400' : 'text-[#1D1D1F] dark:text-white'}">
                  {fmtNum(ep.sanchez_cerro.pico)}
                </span>
              </div>
            </div>
          </div>
        {/each}
      </div>
    </section>

    <!-- 4. Embalse Poechos y río Chira (ancho completo) -->
    <section class="bg-white dark:bg-[#1A1D24] rounded-3xl p-6 border border-slate-300/75 dark:border-white/10 shadow-xs space-y-4">
      <div class="flex items-baseline justify-between gap-3">
        <h2 class="text-xl sm:text-2xl font-bold tracking-tight text-[#1D1D1F] dark:text-white">
          Embalse Poechos y río Chira
        </h2>
        <span class="text-xs font-medium text-[#86868B] shrink-0 whitespace-nowrap">Cuenca vecina</span>
      </div>

      <div class="grid grid-cols-1 sm:grid-cols-3 gap-5 sm:gap-0 sm:divide-x divide-slate-200 dark:divide-white/10 tabular-nums">
        <div class="sm:pr-6">
          <div class="text-sm font-medium text-[#6E6E73] dark:text-[#98989D]">Volumen Poechos</div>
          <div class="flex items-baseline gap-1.5 mt-1.5">
            <span class="text-3xl font-bold text-[#1D1D1F] dark:text-white leading-none">
              {datos.contexto_sistema.poechos_volumen_mmc?.valor !== undefined
                ? datos.contexto_sistema.poechos_volumen_mmc.valor.toLocaleString("es-PE", { maximumFractionDigits: 1 })
                : "—"}
            </span>
            <span class="text-sm font-medium text-[#86868B]">mill. m³</span>
          </div>
        </div>

        <div class="sm:px-6">
          <div class="text-sm font-medium text-[#6E6E73] dark:text-[#98989D]">Entrada a Poechos</div>
          <div class="flex items-baseline gap-1.5 mt-1.5">
            <span class="text-3xl font-bold text-[#1D1D1F] dark:text-white leading-none">
              {datos.contexto_sistema.poechos_entrada_m3s?.valor !== undefined
                ? Math.round(datos.contexto_sistema.poechos_entrada_m3s.valor).toLocaleString("es-PE")
                : "—"}
            </span>
            <span class="text-sm font-medium text-[#86868B]">m³/s</span>
          </div>
        </div>

        <div class="sm:pl-6">
          <div class="text-sm font-medium text-[#6E6E73] dark:text-[#98989D]">Río Chira (Sullana)</div>
          <div class="flex items-baseline gap-1.5 mt-1.5">
            <span class="text-3xl font-bold text-[#1D1D1F] dark:text-white leading-none">
              {datos.contexto_sistema.chira_sullana_m3s?.valor !== undefined
                ? Math.round(datos.contexto_sistema.chira_sullana_m3s.valor).toLocaleString("es-PE")
                : "—"}
            </span>
            <span class="text-sm font-medium text-[#86868B]">m³/s</span>
          </div>
        </div>
      </div>
    </section>

    <!-- 5. Fuentes oficiales (ancho completo, debajo, con espacio reservado para no mover el footer) -->
    <section class="bg-white dark:bg-[#1A1D24] rounded-3xl p-6 border border-slate-300/75 dark:border-white/10 shadow-xs space-y-4">
      <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <h2 class="text-xl sm:text-2xl font-bold tracking-tight text-[#1D1D1F] dark:text-white">
          Fuentes oficiales
        </h2>

        <div class="flex flex-wrap items-center gap-6 text-sm">
          <a
            href="https://servicios.regionpiura.gob.pe/datosh/"
            target="_blank"
            rel="noopener noreferrer"
            class="inline-flex items-center gap-1.5 font-semibold text-blue-600 dark:text-blue-400 hover:underline"
          >
            <span>PECHP (reporte diario 7:00 a. m.)</span>
          </a>
          <a
            href="https://observatorio.senamhi.gob.pe/investigadores/agua/monitoreo-hidrologico"
            target="_blank"
            rel="noopener noreferrer"
            class="inline-flex items-center gap-1.5 font-semibold text-blue-600 dark:text-blue-400 hover:underline"
          >
            <span>SENAMHI (red hidrológica)</span>
          </a>
        </div>
      </div>

      <div class="pt-3 border-t border-slate-200/80 dark:border-white/10 space-y-1.5">
        <div class="text-sm font-semibold text-[#1D1D1F] dark:text-[#E5E5EA]">
          ¿Por qué difieren PECHP y SENAMHI?
        </div>
        <p class="text-sm text-[#6E6E73] dark:text-[#98989D] leading-relaxed">
          PECHP mide en Puente Sánchez Cerro y SENAMHI en Puente Eguiguren, con equipos y calibraciones distintas; por eso sus cifras pueden diferir ligeramente en una misma crecida. En los reportes públicos del PECHP la estación El Papayo (Medio Piura) figura sin lecturas publicadas.
        </p>
      </div>
    </section>
  {/if}
</div>

<style>
  @keyframes riverFlowVertical {
    from {
      stroke-dashoffset: 36;
    }
    to {
      stroke-dashoffset: 0;
    }
  }

  .river-flow-vertical {
    animation: riverFlowVertical 1.5s linear infinite;
  }

  @keyframes barShimmer {
    0% {
      transform: translateX(-100%);
    }
    100% {
      transform: translateX(220%);
    }
  }

  .bar-shimmer {
    width: 45%;
    background: linear-gradient(
      90deg,
      rgba(255, 255, 255, 0) 0%,
      rgba(255, 255, 255, 0.45) 50%,
      rgba(255, 255, 255, 0) 100%
    );
    animation: barShimmer 2.1s ease-in-out infinite;
  }
</style>

<script lang="ts">
  import "./layout.css";
  import { page } from "$app/stores";
  import { fly } from "svelte/transition";
  import { onMount } from "svelte";
  import type { Snippet } from "svelte";

  let { children } = $props<{ children: Snippet }>();

  let isMobileMenuOpen = $state(false);
  let isDarkMode = $state(false);

  onMount(() => {
    isDarkMode = document.documentElement.classList.contains('dark');
  });

  function toggleDarkMode() {
    isDarkMode = !isDarkMode;
    if (isDarkMode) {
      document.documentElement.classList.add('dark');
      localStorage.theme = 'dark';
    } else {
      document.documentElement.classList.remove('dark');
      localStorage.theme = 'light';
    }
  }

  $effect(() => {
    // Cerrar el menú al cambiar de ruta
    $page.url.pathname;
    isMobileMenuOpen = false;
  });

  // Navigation routes
  const navItems = [
    { path: "/", label: "Inicio", nuevo: false },
    { path: "/hidrologia", label: "Río Piura", nuevo: true },
    { path: "/monitoreo", label: "Monitoreo Satelital", nuevo: false },
    { path: "/backtest", label: "Backtest", nuevo: false },
    { path: "/impacto", label: "Validación", nuevo: false },
  ];

  // Fondo sutil por sección (modo claro y oscuro) para dar identidad visual sin perder contraste
  let sectionBg = $derived.by(() => {
    const p = $page.url.pathname;
    if (p.startsWith("/hidrologia")) return "bg-[#DCE7F4] dark:bg-[#0D1624]";
    if (p.startsWith("/monitoreo")) return "bg-[#DFECE6] dark:bg-[#0E1815]";
    if (p.startsWith("/backtest")) return "bg-[#EEEAE2] dark:bg-[#181511]";
    if (p.startsWith("/impacto")) return "bg-[#E4E6F2] dark:bg-[#131420]";
    return "bg-[#E6EAF0] dark:bg-[#0B0E14]";
  });
  // Fondo fotográfico atmosférico de Piura en el tercio superior (se funde suavemente con sectionBg)
  let heroBgImage = $derived.by(() => {
    const p = $page.url.pathname;
    if (p.startsWith("/hidrologia")) return "/bg/piura-rio.jpg";
    return "/bg/piura-lluvia.jpg";
  });
</script>

<div class="relative min-h-screen flex flex-col overflow-x-clip {sectionBg} font-sans selection:bg-blue-500 selection:text-white transition-colors duration-500">
  <!-- Fondo fotográfico atmosférico difuminado de Piura + lluvia sutil en el tercio superior -->
  <div
    aria-hidden="true"
    class="pointer-events-none absolute top-0 inset-x-0 h-[480px] z-0 overflow-hidden"
    style="-webkit-mask-image: linear-gradient(to bottom, rgba(0,0,0,1) 0%, rgba(0,0,0,0.55) 55%, rgba(0,0,0,0) 100%); mask-image: linear-gradient(to bottom, rgba(0,0,0,1) 0%, rgba(0,0,0,0.55) 55%, rgba(0,0,0,0) 100%);"
  >
    <img
      src={heroBgImage}
      alt=""
      class="w-full h-full object-cover object-center blur-[3px] scale-105 opacity-35 dark:opacity-35 saturate-90 transition-opacity duration-500"
    />
    <!-- Capas sutiles de lluvia diagonal animada (GPU, sin afectar legibilidad) -->
    <div class="rain-layer rain-layer-back"></div>
    <div class="rain-layer rain-layer-front"></div>
  </div>

  <!-- Navbar Floating Pill -->
  <nav class="sticky top-4 z-50 mx-4 lg:mx-auto max-w-5xl mt-4 mb-8 transition-all duration-300">
    <div class="bg-white/90 dark:bg-[#1A1D24]/90 backdrop-blur-xl border border-slate-300/70 dark:border-white/12 rounded-full shadow-sm px-4 sm:px-6 lg:px-8">
      <div class="flex justify-between items-center h-16 gap-6">
        
        <!-- Logo Clean -->
        <div class="flex items-center shrink-0">
          <span class="font-display font-extrabold text-2xl tracking-tight text-[#1D1D1F] dark:text-white">
            PULSO
          </span>
        </div>

        <div class="flex items-center gap-4">
          <!-- Desktop Nav -->
          <div class="hidden lg:flex items-center gap-1 h-full">
            {#each navItems as item}
              <a
                href={item.path}
                class="inline-flex items-center gap-1.5 px-4 py-2 text-[14px] font-medium transition-all rounded-full
                  {$page.url.pathname === item.path
                  ? 'bg-[#007AFF] text-white shadow-sm'
                  : 'text-[#1D1D1F]/60 hover:text-[#1D1D1F] dark:text-[#AAAAAA] dark:hover:text-white hover:bg-slate-100 dark:hover:bg-white/10'}"
              >
                <span>{item.label}</span>
                {#if item.nuevo}
                  <span
                    class="text-[10px] font-bold uppercase tracking-wide px-1.5 py-0.5 rounded-full leading-none
                      {$page.url.pathname === item.path
                      ? 'bg-white/25 text-white'
                      : 'bg-blue-500/15 text-blue-600 dark:bg-blue-400/20 dark:text-blue-300'}"
                  >
                    Nuevo
                  </span>
                {/if}
              </a>
            {/each}
          </div>

          <!-- Dark Mode Toggle -->
          <button
            onclick={toggleDarkMode}
            class="p-2 rounded-full shrink-0 text-slate-500 hover:text-slate-900 dark:text-slate-400 dark:hover:text-white hover:bg-slate-100 dark:hover:bg-white/10 transition-all focus:outline-none"
            aria-label="Toggle dark mode"
          >
            {#if isDarkMode}
              <!-- Sun icon -->
              <svg xmlns="http://www.w3.org/2000/svg" fill="currentColor" viewBox="0 0 24 24" class="w-5 h-5"><path d="M12 2.25a.75.75 0 0 1 .75.75v2.25a.75.75 0 0 1-1.5 0V3a.75.75 0 0 1 .75-.75ZM7.5 12a4.5 4.5 0 1 1 9 0 4.5 4.5 0 0 1-9 0ZM18.894 6.166a.75.75 0 0 0-1.06-1.06l-1.591 1.59a.75.75 0 1 0 1.06 1.061l1.591-1.59ZM21.75 12a.75.75 0 0 1-.75.75h-2.25a.75.75 0 0 1 0-1.5H21a.75.75 0 0 1 .75.75ZM17.834 18.894a.75.75 0 0 0 1.06-1.06l-1.59-1.591a.75.75 0 1 0-1.061 1.06l1.59 1.591ZM12 18a.75.75 0 0 1 .75.75V21a.75.75 0 0 1-1.5 0v-2.25A.75.75 0 0 1 12 18ZM7.758 17.303a.75.75 0 0 0-1.061-1.06l-1.591 1.59a.75.75 0 0 0 1.06 1.061l1.591-1.59ZM6 12a.75.75 0 0 1-.75.75H3a.75.75 0 0 1 0-1.5h2.25A.75.75 0 0 1 6 12ZM6.697 7.757a.75.75 0 0 0 1.06-1.06l-1.59-1.591a.75.75 0 0 0-1.061 1.06l1.59 1.591Z" /></svg>
            {:else}
              <!-- Moon icon -->
              <svg xmlns="http://www.w3.org/2000/svg" fill="currentColor" viewBox="0 0 24 24" class="w-5 h-5"><path fill-rule="evenodd" d="M9.528 1.718a.75.75 0 0 1 .162.819A8.97 8.97 0 0 0 9 6a9 9 0 0 0 9 9 8.97 8.97 0 0 0 3.463-.69.75.75 0 0 1 .981.98 10.503 10.503 0 0 1-9.694 6.46c-5.799 0-10.5-4.701-10.5-10.5 0-4.368 2.667-8.112 6.46-9.694a.75.75 0 0 1 .818.162Z" clip-rule="evenodd" /></svg>
            {/if}
          </button>

          <!-- Mobile Menu Button -->
          <div class="flex items-center lg:hidden">
            <button
              type="button"
              class="inline-flex items-center justify-center p-2 rounded-full text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-100 hover:bg-slate-100 dark:hover:bg-white/10 focus:outline-none transition-colors"
              onclick={() => (isMobileMenuOpen = !isMobileMenuOpen)}
              aria-expanded={isMobileMenuOpen}
            >
              <span class="sr-only">Open main menu</span>
              {#if isMobileMenuOpen}
                <svg
                  class="block h-6 w-6"
                  xmlns="http://www.w3.org/2000/svg"
                  fill="none"
                  viewBox="0 0 24 24"
                  stroke="currentColor"
                  aria-hidden="true"
                >
                  <path
                    stroke-linecap="round"
                    stroke-linejoin="round"
                    stroke-width="2"
                    d="M6 18L18 6M6 6l12 12"
                  />
                </svg>
              {:else}
                <svg
                  class="block h-6 w-6"
                  xmlns="http://www.w3.org/2000/svg"
                  fill="none"
                  viewBox="0 0 24 24"
                  stroke="currentColor"
                  aria-hidden="true"
                >
                  <path
                    stroke-linecap="round"
                    stroke-linejoin="round"
                    stroke-width="2"
                    d="M4 6h16M4 12h16M4 18h16"
                  />
                </svg>
              {/if}
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- Mobile Menu Panel -->
    {#if isMobileMenuOpen}
      <div
        class="lg:hidden mt-2 bg-white/95 dark:bg-[#1C1C1E]/95 backdrop-blur-xl rounded-3xl border border-slate-200/60 dark:border-white/10 shadow-lg overflow-hidden"
        transition:fly={{ y: -10, duration: 150 }}
      >
        <div class="px-3 py-4 flex flex-col gap-1">
          {#each navItems as item}
            <a
              href={item.path}
              class="flex items-center justify-between px-5 py-3 text-[15px] font-medium rounded-2xl transition-all
                {$page.url.pathname === item.path
                ? 'bg-[#007AFF] text-white'
                : 'text-[#1D1D1F]/70 dark:text-[#AAAAAA] hover:bg-slate-100 dark:hover:bg-white/5'}"
              onclick={() => (isMobileMenuOpen = false)}
            >
              <span>{item.label}</span>
              {#if item.nuevo}
                <span
                  class="text-[11px] font-bold uppercase tracking-wide px-2 py-0.5 rounded-full leading-none
                    {$page.url.pathname === item.path
                    ? 'bg-white/25 text-white'
                    : 'bg-blue-500/15 text-blue-600 dark:bg-blue-400/20 dark:text-blue-300'}"
                >
                  Nuevo
                </span>
              {/if}
            </a>
          {/each}
        </div>
      </div>
    {/if}
  </nav>

  <!-- Main Content -->
  <main class="relative z-10 flex-grow">
    {@render children()}
  </main>

  <!-- Footer Clean Minimalism -->
  <footer class="relative z-10 bg-transparent mt-16 py-12 transition-colors duration-300 border-t border-slate-200/50 dark:border-white/5">
    <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
      <div class="flex flex-col md:flex-row items-start md:items-center justify-between gap-6">
        <div class="max-w-md">
          <span class="font-display inline-block text-slate-900 dark:text-white font-extrabold text-lg tracking-tight mb-2">PULSO</span>
          <p class="text-[13px] text-slate-500 dark:text-slate-400 leading-relaxed">
            Sistema satelital de alerta temprana ante El Niño Costero.
          </p>
        </div>

        <div class="flex flex-col sm:flex-row gap-8 md:gap-12 md:text-right">
          <div class="flex flex-col gap-1">
            <span class="text-[11px] font-medium text-slate-400 uppercase tracking-wide">Investigación</span>
            <p class="text-[14px] font-medium text-slate-800 dark:text-slate-200">
              Diego Alexander Garcia Espinoza<br>
              Jaime José Saenz Dedios
            </p>
            <a href="mailto:stardust.alx25@gmail.com" class="text-[13px] text-blue-500 hover:text-blue-600 dark:text-blue-400 dark:hover:text-blue-300 transition-colors mt-1">
              stardust.alx25@gmail.com
            </a>
          </div>
          <div class="flex flex-col gap-1 md:text-right">
            <span class="text-[11px] font-medium text-slate-400 uppercase tracking-wide">Comité Asesor</span>
            <p class="text-[13px] text-slate-600 dark:text-slate-400 leading-relaxed">
              María Laura Muro Zúñiga<br>
              Maria Sofia Dunin Borkowski Goluchowska<br>
              Stephanie Nicole Verde Zárate
            </p>
          </div>
        </div>
      </div>
    </div>
  </footer>
</div>

<style>
  @keyframes rain-fall {
    0% {
      background-position: 0 0;
    }
    100% {
      background-position: -90px 420px;
    }
  }

  .rain-layer {
    position: absolute;
    inset: -40px;
    pointer-events: none;
    background-repeat: repeat;
    will-change: background-position;
  }

  .rain-layer-back {
    background-image:
      radial-gradient(1px 18px at 18% 20%, rgba(148, 197, 255, 0.28) 0%, transparent 100%),
      radial-gradient(1px 22px at 46% 65%, rgba(148, 197, 255, 0.22) 0%, transparent 100%),
      radial-gradient(1px 16px at 78% 35%, rgba(148, 197, 255, 0.26) 0%, transparent 100%),
      radial-gradient(1px 20px at 90% 80%, rgba(148, 197, 255, 0.2) 0%, transparent 100%);
    background-size: 260px 210px;
    transform: rotate(10deg);
    opacity: 0.75;
    animation: rain-fall 2.6s linear infinite;
  }

  .rain-layer-front {
    background-image:
      radial-gradient(1.2px 26px at 12% 30%, rgba(203, 229, 255, 0.34) 0%, transparent 100%),
      radial-gradient(1.2px 30px at 38% 12%, rgba(203, 229, 255, 0.28) 0%, transparent 100%),
      radial-gradient(1.2px 24px at 66% 58%, rgba(203, 229, 255, 0.32) 0%, transparent 100%),
      radial-gradient(1.2px 28px at 88% 42%, rgba(203, 229, 255, 0.26) 0%, transparent 100%);
    background-size: 320px 210px;
    transform: rotate(10deg);
    opacity: 0.8;
    animation: rain-fall 1.65s linear infinite;
  }

  :global(:not(.dark)) .rain-layer-back {
    background-image:
      radial-gradient(1px 18px at 18% 20%, rgba(51, 88, 138, 0.24) 0%, transparent 100%),
      radial-gradient(1px 22px at 46% 65%, rgba(51, 88, 138, 0.2) 0%, transparent 100%),
      radial-gradient(1px 16px at 78% 35%, rgba(51, 88, 138, 0.22) 0%, transparent 100%),
      radial-gradient(1px 20px at 90% 80%, rgba(51, 88, 138, 0.18) 0%, transparent 100%);
  }

  :global(:not(.dark)) .rain-layer-front {
    background-image:
      radial-gradient(1.2px 26px at 12% 30%, rgba(37, 74, 126, 0.28) 0%, transparent 100%),
      radial-gradient(1.2px 30px at 38% 12%, rgba(37, 74, 126, 0.24) 0%, transparent 100%),
      radial-gradient(1.2px 24px at 66% 58%, rgba(37, 74, 126, 0.26) 0%, transparent 100%),
      radial-gradient(1.2px 28px at 88% 42%, rgba(37, 74, 126, 0.22) 0%, transparent 100%);
  }

  @media (prefers-reduced-motion: reduce) {
    .rain-layer-back,
    .rain-layer-front {
      animation: none;
    }
  }
</style>

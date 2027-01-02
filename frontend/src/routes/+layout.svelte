<script lang="ts">
  import "./layout.css";
  import { page } from "$app/stores";
  import { fly } from "svelte/transition";
  import { onMount } from "svelte";
  import type { Snippet } from "svelte";
  import StormCanvas from "$lib/components/StormCanvas.svelte";

  let { children } = $props<{ children: Snippet }>();

  let isMobileMenuOpen = $state(false);
  let isDarkMode = $state(false);
  let isScrolled = $state(false);

  onMount(() => {
    isDarkMode = document.documentElement.classList.contains('dark');

    const handleScroll = () => {
      const y = window.scrollY;
      if (!isScrolled && y > 24) isScrolled = true;
      else if (isScrolled && y < 8) isScrolled = false;
    };

    handleScroll();
    window.addEventListener("scroll", handleScroll, { passive: true });
    return () => window.removeEventListener("scroll", handleScroll);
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
  <!-- Fondo fotográfico atmosférico fijo de Piura + lluvia y relámpagos en toda la pantalla -->
  <div
    aria-hidden="true"
    class="pointer-events-none fixed inset-0 z-0 overflow-hidden"
  >
    <img
      src={heroBgImage}
      alt=""
      class="w-full h-full object-cover object-center blur-[4px] scale-105 opacity-25 dark:opacity-28 saturate-90 transition-opacity duration-500"
    />
    <!-- Velo suave inferior para garantizar legibilidad en todo el scroll -->
    <div
      class="absolute inset-0 bg-gradient-to-b from-transparent via-transparent to-[#E6EAF0]/80 dark:to-[#0B0E14]/85"
    ></div>
    <!-- Lluvia y relámpagos orgánicos en Canvas HTML5 (estilo Apple Weather) -->
    <StormCanvas dark={isDarkMode} />
  </div>

  <!-- Navbar Glassmorphism: pegado arriba al tope, cápsula flotante suave al bajar -->
  <nav
    class="sticky top-0 z-50 w-full mb-8 transition-[padding] duration-500 ease-[cubic-bezier(0.22,1,0.36,1)]
      {isScrolled ? 'pt-3.5 px-4' : 'pt-0 px-0'}"
  >
    <div
      class="mx-auto transition-all duration-500 ease-[cubic-bezier(0.22,1,0.36,1)]
        {isScrolled
        ? 'max-w-5xl rounded-full border border-white/65 dark:border-white/16 bg-white/70 dark:bg-[#111824]/70 backdrop-blur-2xl shadow-[0_12px_32px_rgba(15,23,42,0.12)] dark:shadow-[0_14px_36px_rgba(0,0,0,0.45),inset_0_1px_0_rgba(255,255,255,0.09)]'
        : 'max-w-full rounded-none border-b border-white/40 dark:border-white/10 bg-white/55 dark:bg-[#0D1320]/55 backdrop-blur-xl shadow-none'}"
    >
      <div class="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 flex justify-between items-center h-16 gap-6">
        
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

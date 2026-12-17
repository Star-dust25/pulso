<script lang="ts">
  import { api } from "$lib/api";

  let email = $state("");
  let status = $state<"idle" | "loading" | "success" | "error">("idle");
  let feedback = $state("");

  async function handleSubmit(e: Event) {
    e.preventDefault();
    const limpio = email.trim();
    if (!limpio) return;

    status = "loading";
    feedback = "";

    try {
      const res = await fetch(api("/api/suscripciones"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: limpio }),
      });

      const payload = await res.json().catch(() => ({}));
      if (!res.ok) {
        throw new Error(
          payload?.detail || "No se pudo completar la suscripción.",
        );
      }

      status = "success";
      feedback =
        payload?.mensaje ||
        "¡Suscripción activada! Te notificaremos ante cambios de fase.";
      email = "";
      setTimeout(() => {
        if (status === "success") {
          status = "idle";
          feedback = "";
        }
      }, 6000);
    } catch (err) {
      status = "error";
      feedback =
        err instanceof Error
          ? err.message
          : "No se pudo conectar con el servicio de alertas.";
    }
  }
</script>

<div class="bg-white dark:bg-[#1C1C1E] rounded-3xl p-6 sm:p-8 border border-slate-200/60 dark:border-white/5 shadow-sm mt-8 flex flex-col md:flex-row items-center justify-between gap-6 overflow-hidden relative">
  <!-- Decorative background blob -->
  <div class="absolute -right-20 -top-20 w-64 h-64 bg-[#007AFF]/5 dark:bg-[#007AFF]/10 rounded-full blur-3xl pointer-events-none"></div>

  <div class="flex-1 text-center md:text-left z-10">
    <div class="flex items-center justify-center md:justify-start gap-2 mb-2">
      <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="2" stroke="currentColor" class="w-5 h-5 text-[#007AFF]">
        <path stroke-linecap="round" stroke-linejoin="round" d="M14.857 17.082a23.848 23.848 0 005.454-1.31A8.967 8.967 0 0118 9.75v-.7V9A6 6 0 006 9v.75a8.967 8.967 0 01-2.312 6.022c1.733.64 3.56 1.085 5.455 1.31m5.714 0a24.255 24.255 0 01-5.714 0m5.714 0a3 3 0 11-5.714 0M3.124 7.5A8.969 8.969 0 015.292 3m13.416 0a8.969 8.969 0 012.168 4.5" />
      </svg>
      <h3 class="text-xl font-semibold text-[#1D1D1F] dark:text-white tracking-tight">Alertas Tempranas por Correo</h3>
    </div>
    <p class="text-[#1D1D1F]/60 dark:text-[#AAAAAA] text-sm max-w-md mx-auto md:mx-0">
      Recibe un boletín automático cuando el sistema escale de fase o nuevas provincias de Piura confirmen impacto en el bosque seco.
    </p>
  </div>

  <div class="w-full md:w-[420px] z-10">
    <form onsubmit={handleSubmit} class="flex items-center w-full relative">
      <input
        type="email"
        bind:value={email}
        placeholder="Ingresa tu correo electrónico"
        aria-label="Correo electrónico para alertas"
        class="w-full bg-[#F5F5F7] dark:bg-black/40 border border-slate-200/60 dark:border-white/10 text-[#1D1D1F] dark:text-white rounded-full pl-5 pr-36 py-3.5 outline-none focus:border-[#007AFF] dark:focus:border-[#007AFF] transition-all text-sm placeholder:text-[#1D1D1F]/40 dark:placeholder:text-white/30"
        required
        disabled={status === "loading"}
      />
      <button
        type="submit"
        disabled={status === "loading"}
        class="absolute right-1.5 top-1.5 bottom-1.5 bg-[#007AFF] text-white rounded-full px-5 font-medium text-sm hover:bg-[#005bb5] transition-colors disabled:opacity-50 disabled:hover:bg-[#007AFF] flex items-center justify-center min-w-[116px]"
      >
        {#if status === "loading"}
          <svg class="animate-spin h-4 w-4 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24"><circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle><path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path></svg>
        {:else if status === "success"}
          <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="2.5" stroke="currentColor" class="w-4 h-4"><path stroke-linecap="round" stroke-linejoin="round" d="M4.5 12.75l6 6 9-13.5" /></svg>
        {:else}
          Suscribirme
        {/if}
      </button>
    </form>

    {#if feedback && status === "success"}
      <p class="text-emerald-600 dark:text-emerald-400 text-xs mt-3 text-center md:text-left transition-all">
        {feedback}
      </p>
    {:else if feedback && status === "error"}
      <p class="text-red-600 dark:text-red-400 text-xs mt-3 text-center md:text-left transition-all">
        {feedback}
      </p>
    {/if}
  </div>
</div>

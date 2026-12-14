<script setup>
defineProps({
  titleId: { type: String, required: true },
  title: { type: String, required: true },
  subtitle: { type: String, default: '' }
})
</script>

<template>
  <main class="auth-shell container min-vh-100 d-flex align-items-center justify-content-center py-4">
    <section class="auth-card" :aria-labelledby="titleId">
      <header class="text-center mb-4">
        <div class="auth-brand" aria-hidden="true">绩</div>
        <h1 class="h3 fw-bold mb-2" :id="titleId">{{ title }}</h1>
        <p v-if="subtitle" class="auth-subtitle mb-0">{{ subtitle }}</p>
      </header>
      <slot />
      <footer v-if="$slots.footer" class="auth-footer text-center mt-4">
        <slot name="footer" />
      </footer>
    </section>
  </main>
</template>

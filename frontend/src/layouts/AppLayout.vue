<script setup>
import AppSidebar from '../components/AppSidebar.vue'
</script>

<template>
  <div id="appSidebar">
    <AppSidebar />
  </div>
  <RouterView />
</template>

<style scoped>
:deep(.data-page.app-main) {
    height: 100vh;
    height: 100dvh;
    margin: 0;
    overflow: hidden;
}
</style>

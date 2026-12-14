<script setup>
import { computed } from 'vue'

const props = defineProps({
  modelValue: { type: String, default: '' },
  idPrefix: { type: String, required: true },
  entityName: { type: String, required: true },
  placeholder: { type: String, required: true },
  maxlength: { type: Number, default: 100 }
})
const emit = defineEmits(['update:modelValue', 'search', 'reset', 'refresh'])

const idSuffix = computed(() => props.idPrefix.charAt(0).toUpperCase() + props.idPrefix.slice(1))
</script>

<template>
  <div class="toolbar d-flex flex-wrap justify-content-between align-items-center gap-3 mb-4">
    <div class="search-group d-flex flex-wrap align-items-center gap-2">
      <form class="search-form" :id="`${idPrefix}SearchForm`" role="search" @submit.prevent="emit('search')">
        <label :for="`${idPrefix}Keyword`" class="visually-hidden">搜索{{ entityName }}</label>
        <input
          :value="modelValue"
          type="search"
          class="form-control form-control-sm search-input"
          :id="`${idPrefix}Keyword`"
          :placeholder="placeholder"
          :maxlength="maxlength"
          autocomplete="off"
          @input="emit('update:modelValue', $event.target.value)"
        >
        <button type="submit" class="btn btn-primary btn-sm text-nowrap">搜索</button>
      </form>
      <button type="button" class="btn btn-light text-secondary btn-sm" :id="`reset${idSuffix}Search`" @click="emit('reset')">重置</button>
      <button type="button" class="btn btn-light text-secondary btn-sm" :id="`refresh${idSuffix}`" @click="emit('refresh')">刷新</button>
    </div>
    <div class="toolbar-actions d-flex flex-wrap align-items-center gap-2">
      <slot />
    </div>
  </div>
</template>

<style scoped>
.search-group {
    min-width: 0;
}

.search-form {
    align-items: center;
    gap: 0.5rem;
}

.search-input {
    width: 200px;
    min-width: 0;
}

.toolbar-actions {
    margin-left: auto;
}

.toolbar .btn-light {
    border-color: transparent;
    color: #475569 !important;
    background: #f1f5f9;
    box-shadow: none;
}

.toolbar .btn-light:hover {
    color: #1e293b !important;
    background: #e2e8f0;
}

@media (max-width: 767.98px) {
    .search-group,
    .toolbar-actions {
        width: 100%;
    }

    .search-form {
        flex: 1 1 220px;
    }

    .search-input {
        flex: 1 1 auto;
        width: auto;
    }

    .toolbar-actions {
        justify-content: flex-end;
        margin-left: 0;
    }
}
</style>

<template>
  <div class="offer-search" ref="wrapper">
    <input
      v-model="query"
      @input="search"
      @focus="showDropdown = true"
      :placeholder="selectedName || 'Search offers...'"
      class="search-input"
    />
    <ul v-if="showDropdown && results.length" class="dropdown">
      <li v-for="o in results" :key="o.id" @mousedown.prevent="select(o)">
        <span class="offer-id">#{{ o.id }}</span> {{ o.name }}
        <span class="offer-group">{{ o.group }}</span>
      </li>
    </ul>
  </div>
</template>

<script setup>
import { ref, watch, onMounted, onUnmounted } from 'vue'
import api from '../api'

const props = defineProps({ modelValue: Number })
const emit = defineEmits(['update:modelValue'])

const query = ref('')
const results = ref([])
const showDropdown = ref(false)
const selectedName = ref('')
const wrapper = ref(null)
let timer = null

function search() {
  clearTimeout(timer)
  timer = setTimeout(async () => {
    if (query.value.length < 1) { results.value = []; return }
    const { data } = await api.get('/offers/search', { params: { q: query.value } })
    results.value = data
  }, 250)
}

function select(offer) {
  emit('update:modelValue', offer.id)
  selectedName.value = `#${offer.id} ${offer.name}`
  query.value = ''
  results.value = []
  showDropdown.value = false
}

function handleClickOutside(e) {
  if (wrapper.value && !wrapper.value.contains(e.target)) {
    showDropdown.value = false
  }
}

onMounted(() => document.addEventListener('click', handleClickOutside))
onUnmounted(() => document.removeEventListener('click', handleClickOutside))
</script>

<style scoped>
.offer-search { position: relative; }
.search-input { width: 100%; padding: 8px 10px; border: 1px solid #ccc; border-radius: 4px; font-size: 14px; }
.dropdown {
  position: absolute; top: 100%; left: 0; right: 0; z-index: 10;
  background: #fff; border: 1px solid #ccc; border-top: none; border-radius: 0 0 4px 4px;
  max-height: 250px; overflow-y: auto; list-style: none;
}
.dropdown li { padding: 8px 10px; cursor: pointer; font-size: 13px; border-bottom: 1px solid #f0f0f0; }
.dropdown li:hover { background: #e8f4fd; }
.offer-id { color: #888; margin-right: 4px; }
.offer-group { color: #aaa; font-size: 11px; margin-left: 6px; }
</style>

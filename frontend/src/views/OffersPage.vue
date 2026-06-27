<template>
  <div class="offers-page">
    <h2>Offers</h2>
    <input
      v-model="searchQuery"
      class="search-input"
      placeholder="Search offers..."
    />
    <table class="offers-table">
      <thead>
        <tr>
          <th>ID</th>
          <th>Name</th>
          <th>Group</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="o in offers" :key="o.id">
          <td>{{ o.id }}</td>
          <td>{{ o.name }}</td>
          <td>{{ o.group }}</td>
        </tr>
        <tr v-if="!offers.length && !loading">
          <td colspan="3" class="empty">No offers found</td>
        </tr>
      </tbody>
    </table>
    <div v-if="loading" class="loading">Loading...</div>
  </div>
</template>

<script setup>
import { ref, watch, onMounted } from 'vue'
import api from '../api'

const searchQuery = ref('')
const offers = ref([])
const loading = ref(false)
let timer = null

async function fetchOffers() {
  loading.value = true
  try {
    const { data } = await api.get('/offers/search', { params: { q: searchQuery.value } })
    offers.value = data
  } finally {
    loading.value = false
  }
}

onMounted(fetchOffers)

watch(searchQuery, () => {
  clearTimeout(timer)
  timer = setTimeout(fetchOffers, 250)
})
</script>

<style scoped>
.search-input { width: 100%; padding: 8px 12px; border: 1px solid #ccc; border-radius: 4px; font-size: 14px; margin-bottom: 12px; }
.offers-table { width: 100%; border-collapse: collapse; background: #fff; border: 1px solid #ddd; border-radius: 6px; overflow: hidden; }
.offers-table th { text-align: left; padding: 10px 14px; background: #fafafa; font-size: 13px; font-weight: 600; color: #555; border-bottom: 1px solid #eee; }
.offers-table td { padding: 10px 14px; font-size: 13px; border-bottom: 1px solid #f0f0f0; }
.offers-table tr:hover td { background: #f8f9fa; }
.empty { color: #aaa; text-align: center; padding: 20px; }
.loading { padding: 20px; color: #888; }
</style>

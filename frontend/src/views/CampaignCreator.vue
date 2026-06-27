<template>
  <div class="creator">
    <h2>New Campaign</h2>
    <div class="form-card">
      <div class="field">
        <label>Name</label>
        <input v-model="form.name" placeholder="Campaign name" />
      </div>
      <div class="field">
        <label>Geo</label>
        <input v-model="geoInput" placeholder="AU,MX,RO" />
      </div>
      <div class="field">
        <label>Offer</label>
        <OfferSearch v-model="form.offer_id" />
      </div>
      <button class="btn btn-primary" @click="create" :disabled="loading">
        {{ loading ? 'Creating...' : 'Create' }}
      </button>
      <div v-if="result" class="result success">
        Campaign <b>{{ result.campaign_name }}</b> created (ID: {{ result.campaign_id }})
        <br />URL: <a :href="result.campaign_url" target="_blank">{{ result.campaign_url }}</a>
      </div>
      <div v-if="error" class="result error">{{ error }}</div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import api from '../api'
import OfferSearch from '../components/OfferSearch.vue'

const form = ref({ name: '', offer_id: null })
const geoInput = ref('')
const loading = ref(false)
const result = ref(null)
const error = ref('')

const geo = computed(() =>
  geoInput.value.split(',').map(s => s.trim().toUpperCase()).filter(Boolean)
)

async function create() {
  if (!form.value.name || !geo.value.length || !form.value.offer_id) {
    error.value = 'Fill in all fields'
    return
  }
  loading.value = true
  error.value = ''
  result.value = null
  try {
    const { data } = await api.post('/campaigns', {
      name: form.value.name,
      geo: geo.value,
      offer_id: form.value.offer_id,
    })
    result.value = data
  } catch (e) {
    error.value = e.response?.data?.detail || e.message
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.creator { max-width: 500px; }
.form-card { background: #fff; border: 1px solid #ddd; border-radius: 6px; padding: 20px; }
.field { margin-bottom: 14px; }
.field label { display: block; font-size: 13px; font-weight: 600; margin-bottom: 4px; color: #555; }
.field input { width: 100%; padding: 8px 10px; border: 1px solid #ccc; border-radius: 4px; font-size: 14px; }
.btn { padding: 8px 20px; border: none; border-radius: 4px; cursor: pointer; font-size: 14px; font-weight: 600; }
.btn-primary { background: #3498db; color: #fff; }
.btn-primary:hover { background: #2980b9; }
.btn:disabled { opacity: .5; cursor: not-allowed; }
.result { margin-top: 14px; padding: 10px; border-radius: 4px; font-size: 13px; }
.success { background: #d4edda; color: #155724; }
.error { background: #f8d7da; color: #721c24; }
</style>

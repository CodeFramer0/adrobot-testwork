<template>
  <div class="editor">
    <div class="campaigns-list">
      <div class="campaigns-header">
        <h2>Campaigns</h2>
        <button class="btn btn-primary" @click="showCreateForm = !showCreateForm">
          {{ showCreateForm ? '&times; Close' : '+ New Campaign' }}
        </button>
      </div>

      <div v-if="showCreateForm" class="create-form">
        <div class="form-row">
          <input v-model="createForm.name" placeholder="Campaign name" class="form-input" />
          <input v-model="createGeoInput" placeholder="AU,MX,RO" class="form-input form-geo" />
          <OfferSearch v-model="createForm.offer_id" />
          <button class="btn btn-primary" @click="createCampaign" :disabled="creating">
            {{ creating ? '...' : 'Create' }}
          </button>
        </div>
        <div v-if="createResult" class="result success">
          Created <b>{{ createResult.campaign_name }}</b> (ID: {{ createResult.campaign_id }})
        </div>
        <div v-if="createError" class="result error">{{ createError }}</div>
      </div>

      <input
        v-model="searchQuery"
        class="search-input"
        placeholder="Search campaigns..."
      />
      <table class="campaigns-table">
        <thead>
          <tr>
            <th>ID</th>
            <th>Name</th>
            <th>Group</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="c in filteredCampaigns"
            :key="c.id"
            :class="{ selected: selectedCampaignId === c.id }"
          >
            <td>{{ c.id }}</td>
            <td>{{ c.name }}</td>
            <td>{{ c.group }}</td>
            <td>
              <button class="btn btn-sm" @click="selectCampaign(c.id)">
                &#8615; Streams
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <div v-if="selectedCampaignId" class="streams-section">
      <div class="toolbar">
        <div class="breadcrumb">
          <a href="#" @click.prevent="selectedCampaignId = null; streamsData = null">Campaigns</a>
          / <b>{{ streamsData?.campaign_name }}</b> / Keitaro Streams
        </div>
        <div class="toolbar-actions">
          <button class="btn" @click="fetchStreams" :disabled="loading">
            &#8615; FETCH STREAMS FROM KT
          </button>
          <a v-if="streamsData" :href="streamsData.keitaro_url" target="_blank" class="btn">
            VIEW IN KT &#8599;
          </a>
        </div>
      </div>

      <div v-if="loading" class="loading">Loading...</div>
      <div v-if="error" class="error">{{ error }}</div>

      <StreamCard
        v-for="s in streamsData?.streams"
        :key="s.stream_id"
        :stream="s"
        @addOffer="offerId => addOffer(s.stream_id, offerId)"
        @removeOffer="offerId => removeOffer(s.stream_id, offerId)"
        @restoreOffer="offerId => restoreOffer(s.stream_id, offerId)"
        @pinOffer="(offerId, share) => pinOffer(s.stream_id, offerId, share)"
        @unpinOffer="offerId => unpinOffer(s.stream_id, offerId)"
        @publish="publish(s.stream_id)"
        @cancel="cancel(s.stream_id)"
      />
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import api from '../api'
import StreamCard from '../components/StreamCard.vue'
import OfferSearch from '../components/OfferSearch.vue'

const campaigns = ref([])
const searchQuery = ref('')
const selectedCampaignId = ref(null)

const showCreateForm = ref(false)
const createForm = ref({ name: '', offer_id: null })
const createGeoInput = ref('')
const creating = ref(false)
const createResult = ref(null)
const createError = ref('')

async function createCampaign() {
  const geo = createGeoInput.value.split(',').map(s => s.trim().toUpperCase()).filter(Boolean)
  if (!createForm.value.name || !geo.length || !createForm.value.offer_id) {
    createError.value = 'Fill in all fields'
    return
  }
  creating.value = true
  createError.value = ''
  createResult.value = null
  try {
    const { data } = await api.post('/campaigns', {
      name: createForm.value.name,
      geo,
      offer_id: createForm.value.offer_id,
    })
    createResult.value = data
    createForm.value = { name: '', offer_id: null }
    createGeoInput.value = ''
    const { data: updated } = await api.get('/editor/campaigns')
    campaigns.value = updated
  } catch (e) {
    createError.value = e.response?.data?.detail || e.message
  } finally {
    creating.value = false
  }
}

const filteredCampaigns = computed(() => {
  const q = searchQuery.value.toLowerCase().trim()
  if (!q) return campaigns.value
  return campaigns.value.filter(c =>
    c.name.toLowerCase().includes(q) ||
    String(c.id).includes(q) ||
    (c.group || '').toLowerCase().includes(q)
  )
})
const streamsData = ref(null)
const loading = ref(false)
const error = ref('')

onMounted(async () => {
  const { data } = await api.get('/editor/campaigns')
  campaigns.value = data
})

function selectCampaign(id) {
  selectedCampaignId.value = id
  fetchStreams()
}

async function fetchStreams() {
  if (!selectedCampaignId.value) return
  loading.value = true
  error.value = ''
  try {
    const { data } = await api.get(`/editor/campaigns/${selectedCampaignId.value}/streams`)
    streamsData.value = data
  } catch (e) {
    error.value = e.response?.data?.detail || e.message
  } finally {
    loading.value = false
  }
}

async function addOffer(streamId, offerId) {
  try {
    const { data } = await api.post(`/editor/streams/${streamId}/offers`, { offer_id: offerId })
    updateStream(streamId, data)
  } catch (e) { error.value = e.response?.data?.detail || e.message }
}

async function removeOffer(streamId, offerId) {
  try {
    const { data } = await api.delete(`/editor/streams/${streamId}/offers/${offerId}`)
    updateStream(streamId, data)
  } catch (e) { error.value = e.response?.data?.detail || e.message }
}

async function restoreOffer(streamId, offerId) {
  try {
    const { data } = await api.post(`/editor/streams/${streamId}/offers/${offerId}/restore`)
    updateStream(streamId, data)
  } catch (e) { error.value = e.response?.data?.detail || e.message }
}

async function pinOffer(streamId, offerId, share) {
  try {
    const { data } = await api.put(`/editor/streams/${streamId}/offers/${offerId}`, { share })
    updateStream(streamId, data)
  } catch (e) { error.value = e.response?.data?.detail || e.message }
}

async function unpinOffer(streamId, offerId) {
  try {
    const { data } = await api.delete(`/editor/streams/${streamId}/offers/${offerId}/pin`)
    updateStream(streamId, data)
  } catch (e) { error.value = e.response?.data?.detail || e.message }
}

async function publish(streamId) {
  try {
    const { data } = await api.post(`/editor/streams/${streamId}/publish`)
    updateStream(streamId, data)
  } catch (e) { error.value = e.response?.data?.detail || e.message }
}

async function cancel(streamId) {
  try {
    const { data } = await api.post(`/editor/streams/${streamId}/cancel`)
    updateStream(streamId, data)
  } catch (e) { error.value = e.response?.data?.detail || e.message }
}

function updateStream(streamId, streamData) {
  if (!streamsData.value) return
  const idx = streamsData.value.streams.findIndex(s => s.stream_id === streamId)
  if (idx >= 0) streamsData.value.streams[idx] = streamData
}
</script>

<style scoped>
.campaigns-table { width: 100%; border-collapse: collapse; background: #fff; border: 1px solid #ddd; border-radius: 6px; overflow: hidden; }
.campaigns-table th { text-align: left; padding: 10px 14px; background: #fafafa; font-size: 13px; font-weight: 600; color: #555; border-bottom: 1px solid #eee; }
.campaigns-table td { padding: 10px 14px; font-size: 13px; border-bottom: 1px solid #f0f0f0; }
.campaigns-table tr:hover td { background: #f8f9fa; }
.campaigns-table tr.selected td { background: #e8f4fd; }
.campaigns-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; }
.campaigns-header h2 { margin: 0; }
.create-form { background: #fff; border: 1px solid #ddd; border-radius: 6px; padding: 14px; margin-bottom: 12px; }
.form-row { display: flex; gap: 8px; align-items: flex-start; flex-wrap: wrap; }
.form-input { padding: 8px 10px; border: 1px solid #ccc; border-radius: 4px; font-size: 14px; flex: 1; min-width: 140px; }
.form-geo { max-width: 120px; }
.result { margin-top: 10px; padding: 8px 10px; border-radius: 4px; font-size: 13px; }
.success { background: #d4edda; color: #155724; }
.btn-primary { background: #3498db; color: #fff; border-color: #3498db; }
.btn-primary:hover { background: #2980b9; }
.search-input { width: 100%; padding: 8px 12px; border: 1px solid #ccc; border-radius: 4px; font-size: 14px; margin-bottom: 12px; }
.btn { padding: 6px 14px; border: 1px solid #ccc; border-radius: 4px; background: #fff; cursor: pointer; font-size: 13px; font-weight: 600; text-decoration: none; color: #333; display: inline-block; }
.btn:hover { background: #f5f5f5; }
.btn:disabled { opacity: .4; cursor: not-allowed; }
.btn-sm { padding: 4px 10px; font-size: 12px; }
.streams-section { margin-top: 20px; }
.toolbar { display: flex; justify-content: space-between; align-items: center; margin-bottom: 14px; flex-wrap: wrap; gap: 10px; }
.toolbar-actions { display: flex; gap: 8px; }
.breadcrumb { font-size: 13px; color: #666; }
.breadcrumb a { color: #3498db; }
.loading { padding: 20px; color: #888; }
.error { padding: 10px; background: #f8d7da; color: #721c24; border-radius: 4px; margin-bottom: 14px; font-size: 13px; }
</style>

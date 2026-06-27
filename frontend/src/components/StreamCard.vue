<template>
  <div class="stream-card">
    <div class="stream-header" :class="{ dirty: stream.is_dirty }">
      <b>Stream: {{ stream.stream_name }} (#{{ stream.position }})</b>
      <span class="meta">filter by {{ stream.filter_info }}, stream_id {{ stream.stream_id }}</span>
      <div v-if="stream.is_dirty" class="dirty-actions">
        <button class="btn btn-push" @click="$emit('publish')">&#8613; PUSH TO KT</button>
        <button class="btn btn-cancel" @click="$emit('cancel')">&times; CANCEL</button>
      </div>
    </div>

    <template v-if="stream.has_offers">
      <table class="offers-table">
        <thead>
          <tr>
            <th></th>
            <th>Share</th>
            <th>Stats</th>
            <th>Trends</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          <OfferRow
            v-for="offer in stream.offers"
            :key="offer.offer_id"
            :offer="offer"
            :isDirty="stream.is_dirty"
            @remove="$emit('removeOffer', offer.offer_id)"
            @restore="$emit('restoreOffer', offer.offer_id)"
            @pin="share => $emit('pinOffer', offer.offer_id, share)"
            @unpin="$emit('unpinOffer', offer.offer_id)"
          />
        </tbody>
      </table>

      <div class="add-offer">
        <OfferSearch v-model="newOfferId" />
        <button class="btn btn-add" @click="addOffer" :disabled="!newOfferId">ADD</button>
      </div>
    </template>
    <template v-else>
      <div class="no-offers">No offers in this stream</div>
    </template>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import OfferRow from './OfferRow.vue'
import OfferSearch from './OfferSearch.vue'

defineProps({ stream: Object })
const emit = defineEmits(['addOffer', 'removeOffer', 'restoreOffer', 'pinOffer', 'unpinOffer', 'publish', 'cancel'])

const newOfferId = ref(null)

function addOffer() {
  if (newOfferId.value) {
    emit('addOffer', newOfferId.value)
    newOfferId.value = null
  }
}
</script>

<style scoped>
.stream-card { background: #fff; border: 1px solid #ddd; border-radius: 6px; margin-bottom: 20px; overflow: visible; }
.stream-header { padding: 10px 14px; background: #fafafa; border-bottom: 1px solid #eee; display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.stream-header.dirty { background: #fff9e6; }
.meta { color: #888; font-size: 12px; }
.dirty-actions { margin-left: auto; display: flex; gap: 6px; }
.btn { padding: 6px 14px; border: 1px solid #ccc; border-radius: 3px; background: #fff; cursor: pointer; font-size: 12px; font-weight: 600; }
.btn-push { background: #3498db; color: #fff; border-color: #3498db; }
.btn-push:hover { background: #2980b9; }
.btn-cancel { background: #fff; }
.btn-cancel:hover { background: #f5f5f5; }
.btn-add { background: #fff; font-weight: 700; }
.btn-add:disabled { opacity: .4; cursor: not-allowed; }
.offers-table { width: 100%; border-collapse: collapse; }
.offers-table th { text-align: left; padding: 8px 10px; font-size: 13px; font-weight: 600; color: #555; border-bottom: 1px solid #eee; }
.add-offer { padding: 10px 14px; display: flex; gap: 8px; align-items: flex-start; border-top: 1px solid #eee; }
.no-offers { padding: 14px; color: #aaa; font-size: 13px; }
</style>

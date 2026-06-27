<template>
  <tr :class="{ removed: offer.state === 'removed', dirty: isDirty }">
    <td class="name-cell">
      {{ offer.offer_name }}
    </td>
    <td class="share-cell">
      <template v-if="offer.state === 'active'">
        <span class="share-value" @click="startEdit">{{ offer.share }}%</span>
        <button class="pin-btn" :class="{ pinned: offer.is_pinned }" @click="togglePin" title="Pin weight">
          &#x1F4CC;
        </button>
      </template>
      <template v-else>
        <span class="share-value muted">0%</span>
      </template>
    </td>
    <td class="stats-cell"></td>
    <td class="trends-cell"></td>
    <td class="actions-cell">
      <button v-if="offer.state === 'active'" class="btn btn-remove" @click="emit('remove')">
        &#128465; REMOVE
      </button>
      <button v-else class="btn btn-back" @click="emit('restore')">
        &#8617; BACK
      </button>
    </td>
  </tr>
</template>

<script setup>
const props = defineProps({
  offer: Object,
  isDirty: Boolean,
})

const emit = defineEmits(['remove', 'restore', 'pin', 'unpin'])

function togglePin() {
  if (props.offer.is_pinned) {
    emit('unpin')
  } else {
    emit('pin', props.offer.share)
  }
}

function startEdit() {
  const val = prompt('Set weight %:', String(props.offer.share || 0))
  if (val !== null && !isNaN(Number(val))) {
    emit('pin', Number(val))
  }
}
</script>

<style scoped>
tr.removed td { background: #f0f0f0; color: #999; }
tr.dirty td { background: #fff9e6; }
tr.removed.dirty td { background: #f0ece0; color: #999; }
.name-cell { padding: 10px; font-size: 13px; max-width: 150px; word-wrap: break-word; }
.share-cell { padding: 10px; text-align: center; white-space: nowrap; }
.share-value { color: #3498db; cursor: pointer; font-weight: 600; }
.share-value.muted { color: #ccc; cursor: default; }
.pin-btn { background: none; border: none; cursor: pointer; font-size: 14px; margin-left: 4px; opacity: 0.3; }
.pin-btn.pinned { opacity: 1; }
.stats-cell, .trends-cell { padding: 10px; }
.actions-cell { padding: 10px; text-align: right; }
.btn { padding: 6px 12px; border: 1px solid #ccc; border-radius: 3px; background: #fff; cursor: pointer; font-size: 12px; }
.btn:hover { background: #f5f5f5; }
.btn-back { color: #27ae60; border-color: #27ae60; }
</style>

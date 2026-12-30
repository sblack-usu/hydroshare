<!-- Adapted from archive-only-hydroshare-poc 2df1cfe, resource-page.vue and derive.ts -->
<script setup lang="ts">
import { computed, onBeforeUnmount, ref } from 'vue'
import type { IResourceMetadata } from '../../archive/types'

const props = defineProps<{ data: IResourceMetadata; rid: string }>()
function getCitations(metadata: IResourceMetadata): string[] {
  const raw = metadata.citation
  const list = Array.isArray(raw) ? raw : typeof raw === 'string' ? [raw] : []
  return list.filter((citation) => typeof citation === 'string' && citation.trim() !== '')
}

const citations = computed(() => {
  const explicit = getCitations(props.data)
  if (explicit.length) return explicit
  // A local reference, never a guessed DOI or a link to a different repository.
  const authors = props.data.creator
    ?.map((person) => person.name)
    .filter(Boolean)
    .join(', ')
  const year = props.data.datePublished?.slice(0, 4)
  return [
    [
      authors,
      year && '(' + year + ')',
      props.data.name,
      location.origin + '/resource-v2/' + props.rid,
    ]
      .filter(Boolean)
      .join('. '),
  ]
})
const copiedCitation = ref<number | null>(null)
const failed = ref(false)
let timeout: ReturnType<typeof setTimeout>
onBeforeUnmount(() => clearTimeout(timeout))
async function onCopyCitation(citation: string, index: number) {
  failed.value = false
  copiedCitation.value = null
  clearTimeout(timeout)
  try {
    await navigator.clipboard.writeText(citation.replace(/\s+/g, ' ').trim())
    copiedCitation.value = index
    timeout = setTimeout(() => (copiedCitation.value = null), 2000)
  } catch {
    failed.value = true
  }
}
</script>
<template>
  <div v-if="citations.length" id="citation" class="mb-6">
    <div class="sidebar-heading">How to cite</div>

    <div v-for="(citation, index) of citations" :key="index" class="citation-card">
      <div class="citation-text">{{ citation }}</div>
      <div class="citation-actions">
        <v-btn
          class="citation-copy"
          size="small"
          variant="tonal"
          color="accent"
          :prepend-icon="copiedCitation === index ? 'mdi-check' : 'mdi-content-copy'"
          @click="onCopyCitation(citation, index)"
        >
          {{ copiedCitation === index ? 'Copied' : 'Copy citation' }}
        </v-btn>
      </div>
    </div>
  </div>
  <p v-if="failed" role="status">Select the citation text and copy it manually.</p>
</template>
<style scoped lang="scss">
.sidebar-heading {
  font-weight: 600;
  margin-bottom: 0.75rem;
}
.citation-card {
  padding: 1rem 1rem 0.75rem;
  border: 1px solid rgba(var(--v-border-color), var(--v-border-opacity));
  border-left: 3px solid rgb(var(--v-theme-primary));
  border-radius: 4px;
  background-color: rgba(var(--v-theme-primary), 0.04);

  & + .citation-card {
    margin-top: 0.75rem;
  }
}

.citation-text {
  min-width: 0;
  word-break: break-word;
  font-size: 0.875rem;
  line-height: 1.6;
  color: rgba(var(--v-theme-on-surface), 0.87);
}

.citation-actions {
  display: flex;
  justify-content: flex-end;
  margin-top: 0.75rem;
}

// Fixed width so swapping the label to "Copied" does not resize the button.
.citation-copy {
  min-width: 9.5rem;
  letter-spacing: 0.03em;
  text-transform: none;
}
</style>

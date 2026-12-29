<template>
  <v-container :fluid="$vuetify.display.mdAndDown">
    <router-link to="/" class="d-inline-block mb-4">Discover</router-link>
    <v-alert v-if="error" type="warning">{{ error }}</v-alert>
    <v-skeleton-loader v-else-if="!data" type="card" />
    <template v-else>
      <h1 class="text-h4 mb-3">{{ data.name }}</h1>
      <CdAuthorProfile v-for="creator in data.creator" :key="creator.name" :creator="creator" />
      <v-chip size="small">{{ data.creativeWorkStatus.name }}</v-chip>
      <div v-if="data.description" class="my-6" id="description">
        <h2 class="text-h6">Abstract</h2>
        <p class="text-body-1 text-medium-emphasis">{{ data.description }}</p>
      </div>
      <v-chip v-for="word in data.keywords" :key="word" class="mr-2">{{ word }}</v-chip>
      <PilotFileMetadata :parts="data.hasPart" />
    </template>
  </v-container>
</template>
<script setup lang="ts">
import { ref, onMounted } from "vue";
import { useRoute } from "vue-router";
import CdAuthorProfile from "./cd.author-profile.vue";
import PilotFileMetadata from "./pilot-file-metadata.vue";
const route = useRoute();
const data = ref<any>();
const error = ref("");
onMounted(async () => {
  try {
    const response = await fetch("/api/resources/" + encodeURIComponent(String(route.params.resourceId)));
    if (!response.ok) throw Error();
    data.value = await response.json();
  } catch {
    error.value = "Resource unavailable. Check your access or retry after processing.";
  }
});
</script>

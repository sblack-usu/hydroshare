<template>
  <v-container v-if="route.path === '/sign-in'" class="py-16" style="max-width: 600px">
    <v-card class="pa-8" variant="outlined">
      <div class="text-overline">HydroShare · Beta</div>
      <h1 class="text-h4 my-4">Your research resources</h1>
      <p class="mb-6">
        Browse files from HydroShare and edit metadata stored in the pilot. Your original resources remain
        unchanged.
      </p>
      <v-btn href="/auth/login" color="primary">Sign in with HydroShare</v-btn>
    </v-card>
  </v-container>
  <v-container v-else>
    <h1 class="text-h4 mb-4">My Resources</h1>
    <form class="d-flex align-center ga-3 mb-4" @submit.prevent="search">
      <v-text-field
        v-model="term"
        label="Search owned resources"
        clearable
        hide-details
        density="compact"
        variant="outlined"
      />
      <v-btn type="submit" :disabled="busy" color="primary">Search</v-btn>
    </form>
    <v-progress-linear v-if="busy" indeterminate />
    <v-alert v-else-if="error" type="warning"
      >{{ error }} <v-btn @click="load(page)" variant="text">Retry</v-btn></v-alert
    >
    <template v-else>
      <v-table>
        <thead>
          <tr>
            <th>Owned by me</th>
            <th>Pilot status</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in rows" :key="item.id">
            <td>
              <router-link :to="'/resource-v2/' + item.id">{{ item.title || item.id }}</router-link>
            </td>
            <td>{{ item.registered ? "Registered" : "Not registered" }}</td>
          </tr>
        </tbody>
      </v-table>
      <p class="pa-4" v-if="!rows.length">No owned resources on this page.</p>
      <div class="d-flex ga-4 align-center mt-4">
        <v-btn @click="load(page - 1)" :disabled="page === 1">Previous</v-btn> Page {{ page }}
        <v-btn @click="load(page + 1)" :disabled="!more">Next</v-btn>
      </div>
    </template>
  </v-container>
</template>
<script setup lang="ts">
import { ref, onMounted } from "vue";
import { useRoute } from "vue-router";
const route = useRoute();
const term = ref(""),
  rows = ref<any[]>([]),
  page = ref(1),
  more = ref(false),
  busy = ref(true),
  error = ref("");
let query = "";
function search() {
  query = term.value || "";
  load(1);
}
async function load(n: number) {
  busy.value = true;
  error.value = "";
  rows.value = [];
  try {
    const r = await fetch("/api/my-resources?" + new URLSearchParams({ term: query, page: String(n) }));
    if (r.status === 401) {
      location.replace("/sign-in");
      return;
    }
    if (!r.ok) throw Error();
    const data = await r.json();
    rows.value = data.rows;
    more.value = data.more;
    page.value = n;
  } catch {
    error.value = "Could not verify your resources on HydroShare.";
  } finally {
    busy.value = false;
  }
}
onMounted(() => {
  if (route.path === "/my-resources") load(1);
});
</script>

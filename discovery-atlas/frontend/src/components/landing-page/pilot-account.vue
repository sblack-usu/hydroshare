<template>
  <section class="pilot-home" v-if="route.path === '/sign-in'">
    <div class="text-overline text-primary">HydroShare beta</div>
    <h1 class="text-h3 font-weight-bold mb-4">HydroShare pilot</h1>
    <p class="mb-6">
      Sign in to manage your pilot resources and search their metadata.
    </p>
    <v-btn color="primary" href="/auth/login">Sign in with HydroShare</v-btn>
  </section>
  <section class="pilot-home" v-else>
    <div class="text-overline text-primary">
      {{ hydroshare ? "HydroShare beta" : "Local pilot" }}
    </div>
    <div class="d-flex flex-wrap align-center ga-3 mb-4">
      <h1 class="text-h3 font-weight-bold">My Resources</h1>
      <v-spacer />
      <v-btn v-if="zone" color="primary" prepend-icon="mdi-plus" @click="begin"
        >New resource</v-btn
      >
    </div>
    <v-dialog v-model="creating" max-width="520" :persistent="saving">
      <v-card class="pa-6">
        <h2 class="text-h5 mb-3">New private resource</h2>
        <p class="mb-4">
          Files stay in the pilot’s {{ zone }} zone. This creates no HydroShare
          resource.
        </p>
        <form @submit.prevent="create">
          <v-text-field
            v-model="title"
            label="Resource title"
            variant="outlined"
            autofocus
            maxlength="300"
            required
            :disabled="saving || !!accepted"
          />
          <v-alert v-if="message" type="warning" class="mb-4">{{
            message
          }}</v-alert>
          <div class="d-flex ga-3 justify-end">
            <v-btn
              variant="text"
              :disabled="saving"
              @click="creating = false"
              >{{ accepted ? "Close" : "Cancel" }}</v-btn
            >
            <v-btn
              type="submit"
              :loading="saving"
              :disabled="!title.trim()"
              color="primary"
            >
              {{ accepted ? "Check status" : "Create resource" }}
            </v-btn>
          </div>
        </form>
      </v-card>
    </v-dialog>
    <p class="mb-4">
      New resources and metadata stay in the pilot. HydroShare beta files are
      read only.
    </p>
    <v-tabs
      v-if="hydroshare"
      :model-value="local"
      @update:model-value="switchList"
      class="mb-4"
    >
      <v-tab :value="false">HydroShare beta</v-tab>
      <v-tab :value="true">Pilot resources</v-tab>
    </v-tabs>
    <h2 class="text-h5 mb-3">Owned by me</h2>
    <form class="d-flex align-center ga-3 mb-4" @submit.prevent="search">
      <v-text-field
        v-model="term"
        label="Search owned resources"
        clearable
        hide-details
        density="compact"
        variant="outlined"
      />
      <v-btn type="submit" :disabled="busy" variant="tonal">Search</v-btn>
    </form>
    <v-btn-toggle
      v-if="!local"
      mandatory
      v-model="filter"
      class="mb-4"
      color="primary"
      variant="outlined"
      density="compact"
    >
      <v-btn value="all">All</v-btn><v-btn value="yes">Registered</v-btn
      ><v-btn value="no">Not registered</v-btn>
    </v-btn-toggle>
    <v-alert v-if="notice" class="mb-3" variant="tonal">{{ notice }}</v-alert>
    <v-progress-linear v-if="busy" indeterminate />
    <v-alert v-else-if="error" type="warning"
      >{{ error }}
      <v-btn @click="load(page)" variant="text">Retry</v-btn></v-alert
    >
    <template v-else>
      <v-table class="resource-table">
        <thead>
          <tr>
            <th>Resource</th>
            <th>Access</th>
            <th>{{ local ? "Storage zone" : "Pilot Status" }}</th>
            <th v-if="!local">Action</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in shown" :key="item.id">
            <td>
              <router-link :to="'/resource-v2/' + item.id">{{
                item.title || item.id
              }}</router-link>
            </td>
            <td>Owner</td>
            <td v-if="local">{{ item.zone }}</td>
            <template v-else>
              <td>
                <v-chip
                  size="small"
                  :color="item.registered ? 'success' : undefined"
                  >{{
                    item.registered ? "Registered" : "Not registered"
                  }}</v-chip
                >
                <small v-if="item.registered" class="d-block"
                  >Pilot bucket</small
                >
                <small v-if="item.processing" class="d-block">{{
                  item.processing
                }}</small>
              </td>
              <td>
                <span v-if="pending === item.id" role="status"
                  >Registering…</span
                >
                <v-btn
                  v-else-if="!item.registered && item.eligible"
                  :disabled="!!pending"
                  variant="tonal"
                  color="primary"
                  size="small"
                  @click="register(item)"
                  >Add to Pilot</v-btn
                >
                <span v-else-if="item.reason" class="text-caption">{{
                  item.reason
                }}</span>
              </td>
            </template>
          </tr>
        </tbody>
      </v-table>
      <p class="pa-4" v-if="!shown.length">
        No matching resources on this page.
      </p>
      <div class="d-flex justify-space-between align-center mt-4">
        <v-btn variant="text" @click="load(page - 1)" :disabled="page === 1"
          >Previous</v-btn
        >
        Page {{ page }}
        <v-btn variant="text" @click="load(page + 1)" :disabled="!more"
          >Next</v-btn
        >
      </div>
    </template>
  </section>
</template>
<script setup lang="ts">
import { computed, ref, onMounted } from "vue";
import { useRoute, useRouter } from "vue-router";
const route = useRoute();
const router = useRouter();
const hydroshare = ref(false),
  local = ref(false),
  zone = ref("");
const creating = ref(false),
  saving = ref(false),
  title = ref(""),
  message = ref(""),
  accepted = ref("");
let nonce = "";
function begin() {
  nonce = crypto.randomUUID().replaceAll("-", "");
  title.value = message.value = accepted.value = "";
  creating.value = true;
}
async function create() {
  if (saving.value || !title.value.trim()) return;
  saving.value = true;
  message.value = "";
  try {
    if (!accepted.value) {
      const r = await fetch("/api/resources", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-Pilot-Write": "1",
          "Idempotency-Key": nonce,
        },
        body: JSON.stringify({ name: title.value.trim() }),
      });
      if (r.status === 401) return location.replace("/sign-in");
      if (!r.ok) throw Error();
      accepted.value = (await r.json()).id;
    }
    for (let i = 0; i < 20; i++) {
      await new Promise((resolve) => setTimeout(resolve, 350));
      const r = await fetch("/api/resources/" + accepted.value);
      if (r.status === 401) return location.replace("/sign-in");
      if (r.status === 404) continue;
      if (!r.ok) throw Error();
      await router.push("/resource-v2/" + accepted.value);
      return;
    }
    message.value =
      "Saved. Processing is pending. Check status or return to My Resources later.";
  } catch {
    message.value =
      "Could not confirm creation. Retry here to avoid a duplicate.";
  } finally {
    saving.value = false;
  }
}
const term = ref(""),
  rows = ref<any[]>([]),
  page = ref(1),
  more = ref(false),
  busy = ref(true),
  error = ref("");
let query = "";
const filter = ref("all"),
  pending = ref(""),
  notice = ref("");
const shown = computed(() =>
  rows.value.filter(
    (row) =>
      local.value ||
      filter.value === "all" ||
      row.registered === (filter.value === "yes"),
  ),
);
async function register(row: any) {
  if (
    pending.value ||
    !window.confirm(
      "Add " +
        row.title +
        " to the pilot? This stores metadata and file inventory in pilot storage for Discovery. No beta files or metadata will change.",
    )
  )
    return;
  pending.value = row.id;
  notice.value = "";
  try {
    const res = await fetch("/pilot-resources/" + row.id + "/register", {
      method: "POST",
      headers: { "X-Pilot-Register": row.id },
    });
    if (res.status === 401) return location.replace("/sign-in");
    if (res.status === 403)
      notice.value =
        "Only private, editable beta resources you own can be registered.";
    else if (res.status === 400)
      notice.value =
        "Imported metadata needs attention. Open the resource and edit it before saving.";
    else if (!res.ok && res.status !== 412)
      notice.value = "Registration failed. Check access and try again.";
    else {
      notice.value =
        "Registration is processing. Check Pilot Status again shortly.";
      for (let i = 0; i < 16; i++) {
        await new Promise((resolve) => setTimeout(resolve, 500));
        const r = await fetch("/api/resources/" + row.id);
        if (r.status === 401) return location.replace("/sign-in");
        if (!r.ok) break;
        const result = await r.json();
        if (result.pilotRegistered) {
          row.registered = true;
          row.processing = result.processing;
          notice.value =
            "Registered in the pilot. No beta metadata or files changed.";
          break;
        }
      }
    }
  } catch {
    notice.value =
      "Registration could not be verified. Check access and refresh.";
  } finally {
    pending.value = "";
  }
}
let sequence = 0;
function switchList(value: unknown) {
  local.value = value === true;
  notice.value = "";
  term.value = query = "";
  load(1);
}
function search() {
  query = term.value || "";
  load(1);
}
async function load(n: number) {
  const current = ++sequence;
  busy.value = true;
  error.value = "";
  rows.value = [];
  try {
    const r = await fetch(
      "/api/my-resources?" +
        new URLSearchParams({
          term: query,
          page: String(n),
          local: String(local.value),
        }),
    );
    if (r.status === 401) {
      location.replace("/sign-in");
      return;
    }
    if (!r.ok) throw Error();
    const data = await r.json();
    if (current !== sequence) return;
    rows.value = data.rows;
    more.value = data.more;
    page.value = n;
  } catch {
    if (current === sequence) error.value = "Could not load your resources.";
  } finally {
    if (current === sequence) busy.value = false;
  }
}
onMounted(async () => {
  if (route.path !== "/my-resources") return;
  try {
    const r = await fetch("/api/session");
    if (r.status === 401) return location.replace("/sign-in");
    if (!r.ok) throw Error();
    const session = await r.json();
    hydroshare.value = session.hydroshare;
    local.value = !session.hydroshare;
    zone.value = session.creationZone;
    await load(1);
  } catch {
    busy.value = false;
    error.value = "Could not verify your session. Reload the page.";
  }
});
</script>

<style scoped>
.pilot-home {
  max-width: 820px;
  margin: 7vh auto;
  overflow-wrap: anywhere;
}
.resource-table {
  overflow-wrap: anywhere;
}
@media (max-width: 600px) {
  .pilot-home {
    margin: 2rem auto;
  }
  .pilot-home h1 {
    font-size: 2rem !important;
  }
}
</style>

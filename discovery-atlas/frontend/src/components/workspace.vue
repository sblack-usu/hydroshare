<template>
  <section class="workspace">
    <div class="d-flex align-center mb-5 flex-wrap ga-3">
      <h1 class="text-h5 font-weight-bold">
        {{ collaborate ? "Collaborate" : "My Resources" }}
      </h1>
      <v-spacer />
      <v-btn
        v-if="account"
        variant="outlined"
        size="small"
        prepend-icon="mdi-refresh"
        @click="refresh(true)"
        >Refresh</v-btn
      >
    </div>
    <v-alert v-if="error" type="warning">{{ error }}</v-alert>
    <v-progress-linear v-else-if="loading" indeterminate />
    <v-alert v-else-if="!account" type="info"
      >Sign in to see your resources and collaborations.</v-alert
    >
    <template v-if="account">
      <div v-if="collaborate" class="collaborate-header">
        <button
          v-for="section in ['Groups', 'Users']"
          :key="section"
          class="collaborate-nav-item"
          :class="{ active: tab === section }"
          @click="
            tab = section;
            selected = null;
          "
        >
          <img
            v-if="section === 'Groups'"
            src="/img/groups.png"
            width="35"
            alt=""
          />
          <v-icon v-else>mdi-account</v-icon> {{ section }}
        </button>
      </div>
      <GroupDirectory
        v-if="collaborate && tab === 'Groups'"
        :account="account"
        :selected="selectedItem"
        @updated="refresh()"
        @select="selected = $event"
      />
      <v-row>
        <v-col cols="12" md="3">
          <v-card variant="outlined" class="facet">
            <h2>
              {{
                collaborate
                  ? tab === "Groups"
                    ? "My Groups"
                    : "Local users"
                  : "Filter"
              }}
            </h2>
            <v-list v-if="collaborate" density="compact">
              <v-list-item
                v-for="item in options"
                :key="item.id"
                :active="selectedItem?.id === item.id"
                color="primary"
                :title="item.name"
                :subtitle="
                  tab === 'Groups'
                    ? 'My role · ' + groupRole(member(item, account.current))
                    : '@' + item.username
                "
                @click="selected = item.id"
              />
              <p v-if="!options.length" class="pa-4">
                No {{ tab.toLowerCase() }} available.
              </p>
            </v-list>
            <div v-else class="pa-3">
              <v-checkbox
                v-for="f in filters"
                :key="f"
                v-model="enabled"
                :value="f"
                color="primary"
                density="compact"
                hide-details
              >
                <template #label
                  >{{ f }} ({{
                    account.resources.filter((r) => category(r) === f).length
                  }})</template
                >
              </v-checkbox>
              <v-divider class="my-3" />
              <h3 class="text-subtitle-2">My role</h3>
              <v-checkbox
                v-for="r in ['Owner', 'Change', 'View']"
                :key="r"
                v-model="roles"
                :value="r"
                :label="role(r)"
                color="primary"
                density="compact"
                hide-details
              />
            </div>
          </v-card>
        </v-col>
        <v-col cols="12" md="9">
          <template v-if="collaborate && selectedItem">
            <h2 class="text-h6">{{ selectedItem.name }}</h2>
            <div v-if="tab === 'Groups'" class="mb-4">
              <p class="text-subtitle-2 my-2">Members</p>
              <v-chip
                v-for="m in selectedItem.members"
                :key="m.id"
                class="me-2 mb-2"
                prepend-icon="mdi-account"
                >{{ user(m.id) }} · {{ groupRole(m.role) }}</v-chip
              >
            </div>
            <p class="text-subtitle-1 mb-3">
              {{
                tab === "Groups"
                  ? "Resources shared with this group"
                  : "Resources shared directly between you"
              }}
            </p>
          </template>
          <v-text-field
            v-model="search"
            label="Search resources"
            prepend-inner-icon="mdi-magnify"
            density="compact"
            variant="outlined"
            clearable
            hide-details
            class="mb-3"
          />
          <v-data-table
            :headers="headers"
            :items="rows"
            :items-per-page="20"
            :sort-by="[{ key: 'dateModified', order: 'desc' }]"
            :loading="busy"
            no-data-text="No matching resources"
          >
            <template #item.name="{ item }"
              ><router-link :to="'/resource-v2/' + item.id">{{
                item.name
              }}</router-link>
              <div class="text-caption">
                {{ item.published ? "Published" : "Private" }} ·
                {{ item.files }} files
              </div>
            </template>
            <template #item.dateCreated="{ item }">{{
              date(item.dateCreated)
            }}</template>
            <template #item.dateModified="{ item }">{{
              date(item.dateModified)
            }}</template>
          </v-data-table>
        </v-col>
      </v-row>
    </template>
  </section>
</template>
<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from "vue";
import GroupDirectory from "./group-directory.vue";
import { useRoute } from "vue-router";
const collaborate = useRoute().name === "collaborate";
const account = ref<any>(null),
  documents = ref<Record<string, any>>({}),
  loading = ref(true),
  busy = ref(false),
  error = ref("");
const tab = ref("Groups"),
  selected = ref<number | null>(null),
  search = ref("");
const filters = ["Owned", "Shared with me"],
  enabled = ref([...filters]),
  roles = ref(["Owner", "Change", "View"]);
const headers = [
  { title: "Title", key: "name" },
  { title: "First Author", key: "author" },
  { title: "Date Created", key: "dateCreated" },
  { title: "Last Modified", key: "dateModified" },
  { title: "My role", key: "access" },
  { title: collaborate ? "Shared role" : "Access via", key: "via" },
];
const role = (r: string) =>
  ({ Change: "Editor", View: "Viewer", Owner: "Owner" })[r] || r;
const groupRole = (r: string) =>
  ({ Change: "Manager", View: "Member", Owner: "Owner" })[r] || r;
const category = (r: any) => (r.role === "Owner" ? "Owned" : "Shared with me");
const date = (iso: string) => (iso ? new Date(iso).toLocaleDateString() : "—");
const options = computed(() =>
  tab.value === "Groups"
    ? account.value.groups
    : account.value.users.filter((u) => u.id !== account.value.current),
);
const selectedItem = computed(
  () => options.value.find((x) => x.id === selected.value) || options.value[0],
);
const user = (id: number) =>
  account.value.users.find((u) => u.id === id)?.name || "Unknown user";
const member = (group: any, id: number) =>
  group.members.find((m) => m.id === id)?.role;
function via(r: any) {
  if (collaborate) {
    const id = selectedItem.value?.id;
    if (!id) return "";
    const grant =
      tab.value === "Groups"
        ? r.groups.find((g) => g.id === id)
        : r.direct.find(
            (g) =>
              (g.id === account.value.current && g.grantor === id) ||
              (g.id === id && g.grantor === account.value.current),
          );
    return grant ? role(grant.role) : "";
  }
  const labels = r.groups.map(
    (g) => account.value.groups.find((x) => x.id === g.id)?.name,
  );
  const direct = r.direct.find((x) => x.id === account.value.current);
  if (direct)
    labels.unshift(
      direct.grantor === account.value.current
        ? "Direct"
        : user(direct.grantor),
    );
  return labels.join(", ");
}
const rows = computed(() =>
  account.value.resources.flatMap((r) => {
    if (
      !collaborate &&
      (!enabled.value.includes(category(r)) || !roles.value.includes(r.role))
    )
      return [];
    const source = via(r);
    if (collaborate && !source) return [];
    const d = documents.value[r.id];
    if (!d) return [];
    const author = d.creator?.[0]?.name || "—";
    if (
      ![d.name, author, ...(d.keywords || [])]
        .join(" ")
        .toLowerCase()
        .includes((search.value || "").toLowerCase())
    )
      return [];
    return [
      {
        id: r.id,
        name: d.name,
        files: d.hasPart?.length || 0,
        author,
        dateCreated: d.dateCreated,
        dateModified: d.dateModified,
        published: r.published,
        via: source,
        access: role(r.role),
      },
    ];
  }),
);
let timer: number,
  revision = 0;
async function refresh(force = false) {
  const seq = ++revision;
  try {
    if (!(await (await fetch("/api/session")).json()).signedIn) {
      account.value = null;
      return;
    }
    const response = await fetch("/api/my-resources");
    if (!response.ok) throw Error();
    const data = await response.json();
    if (seq !== revision) return;
    account.value = data;
    error.value = "";
    const keep: Record<string, any> = {};
    for (const r of data.resources)
      if (documents.value[r.id] && !force) keep[r.id] = documents.value[r.id];
    documents.value = keep;
    busy.value = true;
    const queue = data.resources.filter((r) => !keep[r.id]);
    async function read() {
      while (queue.length && seq === revision) {
        const r = queue.shift();
        const response = await fetch("/api/resources/" + r.id + "/metadata");
        if (response.ok) {
          const doc = await response.json();
          if (seq === revision) documents.value[r.id] = doc;
        } else if (![403, 404].includes(response.status)) throw Error();
      }
    }
    await Promise.all(Array.from({ length: 4 }, read));
  } catch {
    if (seq === revision) {
      account.value = null;
      error.value = "Could not refresh your workspace. Retry shortly.";
    }
  } finally {
    if (seq === revision) {
      loading.value = false;
      busy.value = false;
    }
  }
}
function check() {
  if (!document.hidden && !busy.value) refresh();
}
onMounted(() => {
  refresh();
  window.addEventListener("focus", check);
  timer = window.setInterval(check, 3000);
});
onUnmounted(() => {
  revision++;
  window.removeEventListener("focus", check);
  clearInterval(timer);
});
</script>
<style scoped>
.workspace {
  max-width: 1280px;
  margin: 2rem auto;
}
.facet {
  border-color: #d9e0e4;
}
.facet h2 {
  font-size: 1rem;
  background: #f3f6f8;
  padding: 12px 18px;
  border-bottom: 1px solid #d9e0e4;
}
.collaborate-header {
  background: #093e54;
  padding: 0 20px;
  margin-bottom: 1.5rem;
}
.collaborate-nav-item {
  font-size: 18px;
  margin-right: 20px;
  padding: 10px 0;
  color: #ccc;
  display: inline-flex;
  gap: 8px;
  align-items: center;
  border-bottom: 4px solid transparent;
}
.collaborate-nav-item.active,
.collaborate-nav-item:hover {
  color: white;
  border-color: #4bb5c1;
}
a {
  color: #126783;
  text-decoration: none;
  font-weight: 600;
}
a:hover {
  text-decoration: underline;
}
:deep(tbody tr:nth-child(even)) {
  background: #f7f7f7;
}
</style>

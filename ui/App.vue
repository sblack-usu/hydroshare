<script setup>
import { ref, computed, onMounted } from "vue";
import Save from "./cd.save-button.vue";
import FileUrl from "./cd.file-url-dialog.vue";

const config = ref({ types: [] }),
  me = ref(""),
  hits = ref([]),
  query = ref(""),
  facet = ref(false);
const title = ref(""),
  id = ref(""),
  form = ref({}),
  tags = ref(""),
  etag = ref(""),
  doc = ref(null);
const role = ref(""),
  error = ref(""),
  notice = ref(""),
  busy = ref(false),
  targetKind = ref("user"),
  recipient = ref("bob"),
  level = ref("view");
const url = ref(""),
  dialog = ref(false),
  grants = ref([]),
  groupGrants = ref([]);
const doiLabel = computed(() =>
  config.value.doiMode === "test" ? "DataCite test DOI" : "mock DOI",
);
const science = computed(() => config.value.types.includes("GeoTIFF"));
const root = computed(() => "/api/resources/" + id.value);
const editable = computed(
  () =>
    ["owner", "edit"].includes(role.value) &&
    doc.value?.creativeWorkStatus !== "Published",
);
async function run(fn) {
  busy.value = true;
  error.value = "";
  notice.value = "";
  try {
    await fn();
  } catch (e) {
    error.value = e.message;
  } finally {
    busy.value = false;
  }
}
async function request(path, method = "GET", data, headers = {}) {
  const file = data instanceof File;
  const response = await fetch(path, {
    method,
    headers: {
      ...(data
        ? {
            "Content-Type": file
              ? "application/octet-stream"
              : "application/json",
          }
        : {}),
      ...headers,
    },
    body: file ? data : JSON.stringify(data),
  });
  if (!response.ok)
    throw Error(
      response.status === 412
        ? "Conflicting change or duplicate file. Refresh before retrying."
        : response.status + " " + response.statusText,
    );
  return response;
}
async function get(path) {
  return (await request(path)).json();
}
async function discover() {
  hits.value = await get(
    "/api/discover?q=" +
      encodeURIComponent(query.value) +
      "&geotiff=" +
      facet.value,
  );
}
async function refresh() {
  doc.value = null;
  const res = await fetch(root.value + "/metadata");
  if (res.ok) doc.value = await res.json();
  else if (res.status !== 404) throw Error("Resource unavailable");
  if (role.value === "owner") {
    const acl = await get("/hsapi/resource/" + id.value + "/access/");
    grants.value = acl.users;
    groupGrants.value = acl.groups;
  }
}
async function openResource(rid) {
  id.value = "";
  doc.value = null;
  form.value = {};
  grants.value = [];
  const res = await request("/api/resources/" + rid + "/authored");
  form.value = await res.json();
  etag.value = res.headers.get("ETag");
  tags.value = (form.value.keywords || []).join(", ");
  role.value = (
    await get("/hsapi2/resource/" + rid + "/permission/json/")
  ).permission;
  id.value = rid;
  location.hash = rid;
  await refresh();
}
async function create() {
  const result = await request("/api/resources", "POST", { name: title.value });
  title.value = "";
  await openResource((await result.json()).id);
}
async function save() {
  const data = {
    ...form.value,
    keywords: tags.value
      .split(",")
      .map((x) => x.trim())
      .filter(Boolean),
  };
  if (!data.creator) delete data.creator;
  const res = await request(root.value + "/authored", "PUT", data, {
    "If-Match": etag.value,
  });
  etag.value = res.headers.get("ETag");
  notice.value = "Saved. Refresh to see the updated record.";
}
async function upload(file) {
  if (!file) return;
  await request(
    root.value + "/files/" + encodeURIComponent(file.name),
    "PUT",
    file,
  );
  notice.value = "Uploaded. Refresh after extraction.";
}
async function share() {
  await request(
    "/hsapi/resource/" +
      id.value +
      "/share/" +
      level.value +
      "/" +
      targetKind.value +
      "/" +
      encodeURIComponent(recipient.value) +
      "/",
    "POST",
  );
  await refresh();
  notice.value = "Access updated.";
}
async function publish() {
  if (
    !confirm(
      "Freeze files and metadata and enable public access with a " +
        doiLabel.value +
        "?",
    )
  )
    return;
  const result = await request(root.value + "/publish", "POST");
  const doi = (await result.json()).doi;
  await refresh();
  doc.value = {
    ...doc.value,
    creativeWorkStatus: "Published",
    identifier: doi,
  };
  notice.value = "Published · " + doi;
}
const origin = window.location.origin;
function resetHash() {
  location.hash = "";
}
function filePath(p) {
  return root.value + "/files/" + encodeURIComponent(p.name);
}
onMounted(() =>
  run(async () => {
    config.value = await get("/api/config");
    await discover();
    if (location.hash) await openResource(location.hash.slice(1));
  }),
);
</script>
<template>
  <v-app>
    <header>
      <div>
        <strong>HydroShare</strong> · Repository
        <v-chip size="small">{{ config.profile }}</v-chip>
      </div>
      <v-btn
        variant="text"
        @click="
          run(async () => {
            me = (await get('/signin')).username;
            await discover();
            if (id) await openResource(id);
          })
        "
        >{{ me || "Sign in" }}</v-btn
      >
    </header>
    <main>
      <v-alert v-if="error" type="error">{{ error }}</v-alert><v-alert
        v-if="notice"
        type="success"
        >{{ notice }}</v-alert
      >
      <section v-if="!id">
        <h1>Discover</h1>
        <form @submit.prevent="run(discover)">
          <v-text-field
            label="Search datasets"
            v-model="query"
            hide-details
          /><v-btn type="submit" color="primary">Search</v-btn>
        </form>
        <v-checkbox
          v-if="science"
          label="GeoTIFF only"
          v-model="facet"
          @update:model-value="run(discover)"
        />
        <v-list
          ><v-list-item
            v-for="hit in hits"
            :key="hit.id"
            :title="hit.name"
            :subtitle="
              (hit.published ? 'Published' : 'Private') +
              (hit.geotiff ? ' · GeoTIFF' : '')
            "
            append-icon="mdi-chevron-right"
            @click="run(() => openResource(hit.id))"
        /></v-list>
        <p v-if="!hits.length">
          No matching datasets. Sign in to see your private resources.
        </p>
        <template v-if="me"
          ><h2>Create a dataset</h2>
          <form @submit.prevent="run(create)">
            <v-text-field
              label="New dataset title"
              :maxlength="config.schema.properties.name.maxLength"
              v-model="title"
              hide-details
            /><v-btn
              type="submit"
              :disabled="!title.trim() || busy"
              color="primary"
              >Create</v-btn
            >
          </form></template
        >
      </section>
      <section v-else>
        <v-btn
          variant="text"
          :disabled="busy"
          @click="
            run(async () => {
              id = '';
              resetHash();
              await discover();
            })
          "
          >← Discover</v-btn
        >
        <v-btn variant="text" @click="run(() => openResource(id))"
          >Refresh</v-btn
        >
        <h1>{{ form.name }}</h1>
        <p>
          {{ role }} · {{ doc?.creativeWorkStatus || "Processing" }} ·
          {{ doc?.identifier || id }}
        </p>
        <h2>Metadata</h2>
        <v-text-field
          label="Title"
          :maxlength="config.schema.properties.name.maxLength"
          v-model="form.name"
          :readonly="!editable"
        />
        <v-text-field
          label="Creator"
          v-model="form.creator"
          :readonly="!editable"
          :maxlength="config.schema.properties.creator.maxLength"
        />
        <v-textarea
          label="Description"
          :maxlength="config.schema.properties.description.maxLength"
          v-model="form.description"
          rows="3"
          :readonly="!editable"
        />
        <v-text-field
          label="Keywords, comma separated"
          v-model="tags"
          :readonly="!editable"
        />
        <Save
          v-if="editable"
          :errors="form.name?.trim() ? [] : [{ title: 'Title required' }]"
          :is-valid="!!form.name?.trim()"
          :is-submitting="busy"
          @click="run(save)"
        />
        <h2>Files</h2>
        <label v-if="editable"
          >{{
            science
              ? "Upload a file · GeoTIFF extraction enabled"
              : "Upload a file"
          }}
          <input
            type="file"
            @change="run(() => upload($event.target.files[0]))"
        /></label>
        <article v-for="part in doc?.hasPart" :key="part.name">
          <a :href="filePath(part)">{{ part.name }}</a> · {{ part.contentSize }}
          <v-btn
            variant="text"
            @click="
              url = origin + filePath(part);
              dialog = true;
            "
            >File URL</v-btn
          >
          <p v-if="science && part.subjectOf">
            GeoTIFF ·
            {{ part.subjectOf.dimensions.map((d) => d.shape).join(" × ") }}
          </p>
          <p>{{ part.description }}</p>
        </article>
        <FileUrl
          v-model="dialog"
          :url="url"
          :status="doc?.creativeWorkStatus"
        />
        <details>
          <summary>Canonical JSON-LD</summary>
          <pre>{{ JSON.stringify(doc, null, 2) }}</pre>
        </details>
        <template v-if="role === 'owner'"
          ><h2>Sharing</h2>
          <p v-for="g in grants" :key="g.id">
            User {{ g.user }} · {{ g.privilege }}
          </p>
          <p v-for="g in groupGrants" :key="'group' + g.id">
            Group {{ g.group }} · {{ g.privilege }}
          </p>
          <form @submit.prevent="run(share)">
            <v-select
              label="Share with"
              :items="['user', 'group']"
              v-model="targetKind"
              @update:model-value="
                recipient = targetKind === 'user' ? 'bob' : 'researchers';
                level = 'view';
              "
              hide-details
            />
            <v-text-field
              :label="
                targetKind === 'group' ? 'Group name or ID' : 'Local username'
              "
              v-model="recipient"
              hide-details
            /><v-select
              label="Permission"
              :items="
                targetKind === 'group'
                  ? ['view', 'edit', 'none']
                  : ['view', 'edit', 'owner', 'none']
              "
              v-model="level"
              hide-details
            /><v-btn type="submit">Apply</v-btn>
          </form>
          <v-btn v-if="editable && doc" color="primary" @click="run(publish)"
            >Publish with {{ doiLabel }}</v-btn
          ></template
        >
      </section>
    </main></v-app
  >
</template>
<style>
body {
  font-family: system-ui, sans-serif;
  color: #153842;
}
header,
form {
  display: flex;
  gap: 1rem;
  align-items: center;
  justify-content: space-between;
}
header {
  background: #103849;
  color: white;
  padding: 1.2rem 6vw;
}
main {
  width: min(840px, 92vw);
  margin: 2rem auto;
}
h1,
h2 {
  margin: 1.2rem 0 0.75rem;
  overflow-wrap: anywhere;
}
form,
details,
article,
p {
  margin: 1rem 0;
}
article {
  border-bottom: 1px solid #ccd;
  padding: 0.5rem;
}
pre {
  overflow: auto;
  background: #f4f7fa;
  padding: 1rem;
}
input[type="file"] {
  margin: 0.6rem;
}
a {
  color: #00695c;
}
@media (max-width: 600px) {
  form {
    flex-wrap: wrap;
  }
  .v-input {
    min-width: 180px;
  }
}
</style>

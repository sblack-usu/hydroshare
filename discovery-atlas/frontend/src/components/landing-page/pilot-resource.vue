<template>
  <v-container>
    <div v-if="!remote" class="d-flex align-center ga-4 mb-4">
      <router-link to="/">Discover</router-link>
      <v-spacer />
    </div>
    <v-alert v-if="error" type="warning" class="mb-4">{{ error }}</v-alert>
    <v-skeleton-loader v-if="!data && !error" type="card" />
    <template v-if="data">
      <div class="d-flex align-center flex-wrap ga-3 mb-3">
        <h1 class="text-h4">{{ data.name }}</h1>
        <v-chip size="small">{{ data.creativeWorkStatus.name }}</v-chip>
        <v-spacer />
        <v-btn
          v-if="!editing && data.pilotEditable !== false && !data.partial"
          :disabled="busy"
          color="primary"
          @click="edit"
          >Edit metadata</v-btn
        >
      </div>
      <p v-if="remote" class="mb-4">
        Beta files are read only.
        <span v-if="data.partial"
          >Showing a partial preview because legacy conversion failed. Editing is disabled.</span
        >
        <span v-else-if="!data.pilotEditable"
          >Only private, unpublished and editable resources can be edited.</span
        >
        <span v-else>Saving stores metadata in the pilot bucket only.</span>
      </p>
      <template v-if="editing">
        <div @input.capture="recordInput" :inert="busy">
          <cz-form v-model="draft" :schema="schema" :uischema="layout" :config="formConfig" />
        </div>
        <div class="d-flex ga-3 my-4">
          <v-btn :loading="busy" color="primary" @click="save">Save metadata</v-btn>
          <v-btn :disabled="busy" @click="editing = false">Cancel</v-btn>
        </div>
      </template>
      <template v-else>
        <CdAuthorProfile v-for="creator in data.creator" :key="creator.name" :creator="creator" />
        <div v-if="data.description" class="my-6">
          <h2 class="text-h6">Abstract</h2>
          <p>{{ data.description }}</p>
        </div>
        <v-chip v-for="word in data.keywords" :key="word" class="mr-2">{{ word }}</v-chip>
        <cz-form
          v-if="extra.elements.length"
          :key="revision"
          :model-value="data"
          :schema="schema"
          :uischema="extra"
          :config="{ ...formConfig, isViewMode: true, isReadOnly: true }"
        />
      </template>
      <h2 class="text-h6 mt-6">Content</h2>
      <div class="d-flex align-center my-3 ga-3">
        <v-btn :disabled="busy" @click="refresh">Refresh files</v-btn>
        <template v-if="remote === false && !editing">
          <v-btn :disabled="busy" @click="picker?.click()">Upload file</v-btn>
          <input hidden ref="picker" type="file" @change="upload" />
        </template>
      </div>
      <v-progress-linear v-if="busy" indeterminate />
      <v-alert v-if="fileError" type="warning">{{ fileError }}</v-alert>
      <cz-file-explorer
        v-else-if="tree"
        :key="revision"
        :root-directory="tree"
        :is-read-only="true"
        :has-folders="true"
        :can-download-item="canDownload"
        @download="download"
      />
      <PilotFileMetadata :parts="data.hasPart" />
    </template>
  </v-container>
</template>
<script setup lang="ts">
import { ref, onMounted, computed } from "vue";
import { useRoute } from "vue-router";
import { CzForm, CzFileExplorer } from "@cznethub/cznet-vue-core";
import CdAuthorProfile from "./cd.author-profile.vue";
import PilotFileMetadata from "./pilot-file-metadata.vue";

const formConfig = {
  initCollapsed: true,
  showUnfocusedDescription: false,
  vuetify: { commonAttrs: { density: "compact", variant: "outlined" } },
};
const rid = encodeURIComponent(String(useRoute().params.resourceId));
const api = "/api/resources/" + rid;
const root = "/s3/" + rid + "/";
const authored = root + ".hsmetadata/user_metadata.json";
const data = ref<any>(),
  schema = ref<any>(),
  tree = ref<any>(),
  draft = ref<any>();
const remote = ref<boolean>(),
  editing = ref(false),
  busy = ref(false),
  revision = ref(0);
const picker = ref<HTMLInputElement>(),
  error = ref(""),
  fileError = ref("");
let tag: string | null = null;
const order = [
  "name",
  "description",
  "keywords",
  "creator",
  "contributor",
  "license",
  "additionalProperty",
  "funding",
  "relation",
  "subjectOf",
  "spatialCoverage",
  "temporalCoverage",
];
// 6016 personOrOrgDetail, projected onto the current develop definitions.
function detail(label:string,keys:string[]){
 return {type:"VerticalLayout",options:{label},elements:keys.map(k=>({type:"Control",scope:"#/properties/"+k}))}
}
const people={elementLabelProp:["name"],childLabelProp:"name",showSortButtons:true,collapsed:true,
 detail:{type:"Control",scope:"#",options:{dropdown:true,flat:true,title:"Type",detail:{
  0:detail("Person",["name","email","affiliation","identifier"]),
  1:detail("Organization",["name","url","address"])
 }}}};
function controls(keys: string[]) {
  return {
    type: "VerticalLayout",
    elements: keys.map((k) => ({
      type: "Control",
      scope: "#/properties/" + k,
      label: schema.value.properties[k].title || k,
      options:["creator","contributor"].includes(k)?people:k==="description"?{multi:true}: {},
    })),
  };
}
const fields = computed(() => order.filter((k) => schema.value?.properties[k]));
const layout = computed(() => controls(fields.value));
const extra = computed(() =>
  controls(fields.value.slice(4).filter((k) => data.value[k] && data.value[k].length !== 0)),
);
async function get(url: string) {
  const r = await fetch(url, { cache: "no-store" });
  if (r.status === 401) location.replace("/sign-in");
  if (!r.ok) throw Error();
  return r.json();
}
async function refresh() {
  fileError.value = "";
  try {
    const files = await get(api + "/files");
    remote.value = files.readOnly;
    let key = 1;
    const directory: any = { name: "Content", children: [], key: 0 };
    for (const path of files.names) {
      const segments = path.split("/");
      const name = segments.pop();
      let parent = directory;
      for (const folder of segments) {
        let child = parent.children.find((c: any) => c.children && c.name === folder);
        if (!child) {
          child = { name: folder, key: key++, children: [] };
          parent.children.push(child);
        }
        parent = child;
      }
      parent.children.push({ key: key++, name, serverName: path, isUploaded: true, file: null });
    }
    tree.value = directory;
    revision.value++;
  } catch {
    tree.value = null;
    fileError.value = "Files unavailable. Check access and refresh files.";
  }
}
function canDownload(item: any) {
  return !!item.serverName && !item.children;
}
function download(items: any[]) {
  // CzFileExplorer rewrites path for display. Keep the original relative object key.
  for (const item of items.filter(canDownload)) {
    const link = document.createElement("a");
    link.href = root + "data/contents/" + item.serverName.split("/").map(encodeURIComponent).join("/");
    link.download = item.name;
    link.click();
  }
}
async function edit() {
  busy.value = true;
  error.value = "";
  try {
    const r = await fetch(authored, { cache: "no-store" });
    if (!r.ok && r.status !== 404) throw Error();
    tag = r.headers.get("etag");
    if (r.ok && !tag) throw Error();
    draft.value = r.ok
      ? await r.json()
      : Object.fromEntries(
          fields.value
            .filter((k) => data.value[k] != null && (!Array.isArray(data.value[k]) || data.value[k].length))
            .map((k) => [k, JSON.parse(JSON.stringify(data.value[k]))]),
        );
    editing.value = true;
  } catch {
    error.value = "Unable to load the latest authored metadata.";
  } finally {
    busy.value = false;
  }
}
async function write(url: string, body: BodyInit, condition: string | null, ready: (row: any) => boolean) {
  busy.value = true;
  error.value = "";
  try {
    const r = await fetch(url, {
      method: "PUT",
      body,
      headers: {
        "X-Pilot-Write": "1",
        ...(condition ? { "If-Match": condition } : { "If-None-Match": "*" }),
      },
    });
    if (!r.ok) {
      error.value =
        r.status === 412
          ? "Existing file or conflicting revision. Reload before retrying."
          : r.status === 400
            ? "Invalid metadata. Check required fields and values."
            : "Write denied or unavailable.";
      return;
    }
    editing.value = false;
    for (let i = 0; i < 20; i++) {
      await new Promise((resolve) => setTimeout(resolve, 350));
      const row = await get(api);
      if (ready(row)) {
        data.value = row;
        await refresh();
        return;
      }
    }
    error.value = "Accepted. Processing is still pending. Reload to check the result.";
  } catch {
    error.value = "Cannot confirm the result. Reload before retrying.";
  } finally {
    busy.value = false;
  }
}
let lastInput = 0;
function recordInput() {
  lastInput = performance.now();
}
async function save() {
  // CZNet 0.2.42 debounces string and multiline renderers for 300 ms.
  // Freeze the draft while the last pending control updates reach JSON Forms.
  busy.value = true;
  await new Promise((resolve) => setTimeout(resolve, Math.max(0, 400 - (performance.now() - lastInput))));

  const body = JSON.stringify(draft.value);
  const saved = JSON.parse(body);
  return write(authored, body, tag, (row) =>
    Object.keys(saved).every((k) => JSON.stringify(row[k]) === JSON.stringify(saved[k])),
  );
}
async function upload() {
  const file = picker.value?.files?.[0];
  if (!file || editing.value) return;
  picker.value!.value = "";
  await write(root + "data/contents/" + encodeURIComponent(file.name), file, null, (row) =>
    row.hasPart.some((p: any) => p.name === file.name),
  );
}
onMounted(async () => {
  try {
    schema.value = await get("/api/schema");
    data.value = await get(api);
    remote.value = data.value.pilotEditable === undefined ? undefined : true;
    await refresh();
  } catch {
    error.value = "Resource unavailable. Check access or retry after processing.";
  }
});
</script>

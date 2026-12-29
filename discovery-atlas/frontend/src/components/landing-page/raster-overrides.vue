<template>
  <section class="raster-values">
    <h4>GeoTIFF metadata</h4>
    <div v-for="row in values" :key="row.label" class="my-2">
      <strong>{{ row.label }}</strong> · {{ row.value }}
      <small v-if="row.trace">
        ({{ row.trace["hs:source"].join(" + ") }} ·
        {{ row.trace["hs:selection"] }})</small
      >
    </div>
    <p class="text-caption mb-2">
      The file name, checksum, dimensions, data type and spatial extent come
      from storage and extraction. They are read-only.
    </p>
    <v-btn
      v-if="editable"
      size="small"
      variant="outlined"
      prepend-icon="mdi-pencil"
      @click="edit"
      >Edit GeoTIFF metadata</v-btn
    >
    <a
      v-if="editable && generation"
      class="ms-2 text-caption"
      :href="api + '/generations/' + generation + '?name=' + encodeURIComponent(file.name)"
      target="_blank"
      rel="noopener"
      >Source revisions and merge details</a
    >
    <details v-if="file['hs:sources']">
      <summary>Field provenance</summary>
      <div
        v-for="entry in file['hs:sources']"
        :key="entry['hs:field']"
        class="text-caption my-2"
      >
        <strong>{{ entry["hs:field"] }}</strong> ·
        {{ entry["hs:source"].join(" + ") }} · {{ entry["hs:selection"] }}
        <div v-for="ref in entry['prov:wasDerivedFrom']" :key="ref['@id']">
          {{ ref["@id"] }}
        </div>
      </div>
    </details>
    <p role="status">{{ notice }}</p>
    <v-dialog v-model="open" max-width="700" scrollable :persistent="saving">
      <v-card class="raster-form">
        <v-card-title>Edit GeoTIFF metadata</v-card-title>
        <v-card-text>
          <p class="mb-3">
            {{ file.name }} · Blank fields inherit extracted values. Clear an
            optional field to hide its inherited value.
          </p>
          <p class="mb-4 text-caption">
            File identity, checksum, dimensions, location and measured
            statistics cannot be edited.
          </p>
          <cz-form
            v-if="schema"
            :key="revision"
            :schema="schema"
            :uischema="layout"
            v-model="draft"
            :config="config"
          />
          <v-alert v-if="error" type="error">{{ error }}</v-alert>
        </v-card-text>
        <v-card-actions class="flex-wrap">
          <v-btn @click="reset" :disabled="saving">Reset overrides</v-btn>
          <v-spacer />
          <v-btn @click="open = false" :disabled="saving">Cancel</v-btn>
          <v-btn
            color="primary"
            variant="flat"
            @click="save"
            :loading="saving"
            :disabled="!schema"
            >Save file metadata</v-btn
          >
        </v-card-actions>
      </v-card>
    </v-dialog>
  </section>
</template>
<script setup lang="ts">
import { ref, computed } from "vue";
import { CzForm } from "@cznethub/cznet-vue-core";
const props = defineProps<{
  file: any;
  api: string;
  editable: boolean;
  generation?: string;
}>();
const emit = defineEmits(["merged"]);
const values = computed(() => {
  const d = props.file.subjectOf,
    b = d.variableMeasured[0];
  return [
    ["Title", d.name, "name"],
    ["Description", d.description, "description"],
    ["Band 1 name", b.name, "variableMeasured/band:1/name"],
    ["Band 1 unit", b.unit, "variableMeasured/band:1/unit"],
    ["Keywords", d.keywords?.join(", "), "keywords"],
  ]
    .filter(([, v]) => v)
    .map(([label, value, path]) => ({
      label,
      value,
      trace: props.file["hs:sources"]?.find(
        (x) => x["hs:field"] === "subjectOf/" + path,
      ),
    }));
});
const open = ref(false),
  saving = ref(false),
  revision = ref(0),
  draft = ref<any>({}),
  schema = ref<any>(),
  error = ref(""),
  notice = ref("");
let etag: string | null = null;
let selectedIdentity = "";
const path = computed(
  () =>
    props.api + "/file-metadata-overrides/" + props.file.name.split("/").map(encodeURIComponent).join("/"),
);
const config = {
  initCollapsed: false,
  vuetify: { commonAttrs: { density: "compact", variant: "outlined" } },
};
const layout = computed(() => ({
  type: "VerticalLayout",
  elements: Object.entries(schema.value.properties).map(
    ([key, field]: [string, any]) => ({
      type: "Control",
      scope: "#/properties/" + key,
      label: field.title,
    }),
  ),
}));
function reset() {
  draft.value = {};
  revision.value++;
}
async function edit() {
  error.value = notice.value = "";
  selectedIdentity = props.file["hs:fileIdentity"] || "legacy";
  schema.value = null;
  open.value = true;
  try {
    const [s, r] = await Promise.all([
      fetch("/api/config"),
      fetch(path.value),
    ]);
    if (!s.ok || !r.ok) throw Error("Check access and reload.");
    etag = r.headers.get("etag");
    draft.value = r.status === 204 ? {} : await r.json();
    schema.value = (await s.json()).fileSchemas.GeoTIFF;
  } catch (e) {
    error.value = e.message;
  }
}
async function save() {
  saving.value = true;
  error.value = "";
  try {
    await new Promise((resolve) => setTimeout(resolve, 450));
    const body = Object.fromEntries(
      Object.entries(draft.value).filter(
        ([, v]) => v != null && v !== "" && (!Array.isArray(v) || v.length),
      ),
    );
    const condition = etag ? { "If-Match": etag } : { "If-None-Match": "*" };
    const response = await fetch(path.value, {
      method: "PUT",
      headers: { "Content-Type": "application/json", "X-File-Identity": selectedIdentity, ...condition },
      body: JSON.stringify(body),
    });
    if (!response.ok)
      throw Error(
        response.status === 409 ? "The file changed. Refresh before editing." : response.status === 412
          ? "Another edit was saved. Cancel and reopen to load it."
          : "Check the field values, clear selections and your editing permission.",
      );
    open.value = false;
    notice.value = "Saved. Waiting for the metadata merge.";
    const accepted = response.headers.get("etag");
    for (let i = 0; i < 24; i++) {
      await new Promise((resolve) => setTimeout(resolve, 600));
      const doc = await (await fetch(props.api + "/parts/" + props.file.name.split("/").map(encodeURIComponent).join("/"))).json();
      if (!doc["hs:generation"] || doc["hs:generation"] === props.generation)
        continue;
      const manifest = await (
        await fetch(props.api + "/generations/" + doc["hs:generation"]+"?name="+encodeURIComponent(props.file.name))
      ).json();
      const file = doc;
      if (manifest.inputs?.[file?.["hs:scope"] + ":user"]?.etag === accepted) {
        emit("merged");
        notice.value = "File metadata updated.";
        return;
      }
    }
    notice.value = "Saved. Refresh to check the current generation.";
  } catch (e) {
    if (open.value) error.value = e.message;
    else notice.value = "Refresh to check the current generation.";
  } finally {
    saving.value = false;
  }
}
</script>
<style scoped>
.raster-values {
  overflow-wrap: anywhere;
}
.raster-values small {
  color: #28596b;
}
</style>

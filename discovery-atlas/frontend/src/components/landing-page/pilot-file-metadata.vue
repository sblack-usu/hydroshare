<template>
  <section v-if="files.length" class="file-facts" aria-labelledby="file-facts-title">
    <h3 id="file-facts-title" class="text-subtitle-1 font-weight-bold">Extracted metadata</h3>
    <details v-for="file in files" :key="file.name" :id="'facts-'+file.name" class="file-detail" @toggle="opened($event,file)">
      <summary>
        <strong>{{ file.name }}</strong>
        <span>{{ file.description || file.encodingFormat || "File details" }}</span>
      </summary>
      <div v-if="!file.sha256" role="status">{{ file.pending || "Loading metadata…" }}</div>
      <div v-else class="facts-body">
        <v-btn size="small" variant="outlined" @click="showUrl(file.name)">Get file URL</v-btn>
        <dl>
          <div><dt>Source</dt><dd>MinIO</dd></div>
          <div v-if="file.encodingFormat"><dt>Format</dt><dd>{{ file.encodingFormat }}</dd></div>
          <div v-if="file.contentSize != null"><dt>Size</dt><dd>{{ file.contentSize }}</dd></div>
          <div v-for="dim in file.subjectOf?.dimensions" :key="dim.name">
            <dt>{{ dim.name }}</dt><dd>{{ dim.shape }}</dd>
          </div>
        </dl>
        <template v-if="file.subjectOf?.variableMeasured?.length">
          <RasterOverrides :api="api" :file="file" :editable="editable" :generation="generation" @merged="$emit('merged',file)"/>
          <h4>Raster bands</h4>
          <v-table density="compact">
            <thead><tr><th>Band</th><th>Data type</th><th>Dimensions</th></tr></thead>
            <tbody><tr v-for="band in file.subjectOf.variableMeasured" :key="band.name">
              <td>{{ band.name }}</td><td>{{ band.dataType }}</td>
              <td>{{ Array.isArray(band.dimensions) ? band.dimensions.join(" × ") : band.dimensions }}</td>
            </tr></tbody>
          </v-table>
        </template>
        <template v-if="bounds(file).length">
          <h4>File extent · {{ file.subjectOf.spatialCoverage.srs?.name }} ({{ file.subjectOf.spatialCoverage.srs?.code }})</h4>
          <dl>
            <div v-for="point in bounds(file)" :key="point.label">
              <dt>{{ point.label }}</dt><dd>{{ point.value }}</dd>
            </div>
          </dl>
        </template>
        <template v-if="file.sha256">
          <h4>SHA-256</h4>
          <code>{{ file.sha256 }}</code>
        </template>
        <details v-if="file.subjectOf?.['@type'] === 'ScientificDataset'" class="raw">
          <summary>View merged raster JSON-LD</summary>
          <pre>{{ JSON.stringify(file.subjectOf, null, 2) }}</pre>
        </details>
      </div>
    </details>
    <FileUrlDialog v-model="dialog" :url="url" :status="status" />
  </section>
</template>

<script setup lang="ts">
import { computed, ref } from "vue";
import RasterOverrides from "./raster-overrides.vue";
import FileUrlDialog from "./cd.file-url-dialog.vue";
const props = defineProps<{ parts: any[]; api: string; status: string; editable:boolean; generation?:string }>();
const emit=defineEmits(["merged","openFile"]);
function opened(e:Event,file:any){
  if((e.target as HTMLDetailsElement).open && !file.sha256) emit("openFile",file)
}
const dialog = ref(false);
const url = ref("");
function showUrl(name: string) {
  url.value = location.origin + props.api + "/files/" + name.split("/").map(encodeURIComponent).join("/");
  dialog.value = true;
}
const files = computed(() => props.parts.filter(part => part?.["@type"] === "MediaObject"));
function bounds(file: any) {
  // The scientific dataset uses SW/NE, unlike the landing map's NE/SW.
  const box = file.subjectOf?.spatialCoverage?.geo?.box;
  if (typeof box !== "string") return [];
  const coords = box.trim().split(/\s+/).map(Number);
  if (coords.length !== 4 || !coords.every(Number.isFinite)) return [];
  return ["South", "West", "North", "East"].map((label, i) => ({label, value:coords[i]}));
}
</script>

<style scoped>
.file-facts { margin-top: 1.25rem; overflow-wrap: anywhere; }
.file-detail { border-top: 1px solid #d7e1e7; }
summary { cursor: pointer; color: #145274; padding: .8rem .25rem; }
summary:focus-visible { outline: 2px solid currentColor; outline-offset: -2px; }
summary span { display:block; padding-left: 1.05rem; font-size: .9rem; color: #415665; }
.facts-body { background: #f5f8fa; padding: 1rem; border-radius: 4px; }
dl { display: grid; grid-template-columns: repeat(auto-fit,minmax(min(8rem,100%),1fr)); gap: .75rem; }
dt { text-transform: capitalize; font-size: .8rem; color: #526674; }
dd { font-variant-numeric: tabular-nums; margin: 0; }
h4 { margin: 1rem 0 .35rem; font-size: .95rem; }
code, pre { font-size: .82rem; white-space: pre-wrap; overflow-wrap: anywhere; }
.raw { margin-top: .75rem; border-top: 1px solid #d7e1e7; }
pre { background: white; padding: .8rem; max-height: 24rem; overflow: auto; }
</style>

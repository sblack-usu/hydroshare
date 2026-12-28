<template>
  <div class="pilot">
    <div class="text-overline text-teal-darken-3">HydroShare · Private local fixture · Mock identity</div>
    <v-row>
      <v-col cols="12" md="7">
        <v-card variant="outlined" class="pa-5 mb-5">
          <h2 class="text-h6 mb-3">Resource metadata</h2>
          <CzFormComposed v-if="etag" :schema="schema" v-model="draft">
            <CzField scope="#/properties/title" />
          </CzFormComposed>
          <CdSaveButton :errors="[]" :is-valid="!!draft.title?.trim() && draft.title !== doc.name" :is-submitting="busy"
            label="Save title" @click="write(false)" />
          <p v-if="draft.title && draft.title !== doc.name" class="mt-2">Pending title · {{ draft.title }}</p>
          <p role="status" class="mt-3">{{ message }}</p>
        </v-card>
        <v-card variant="outlined" class="pa-5">
          <h2 class="text-h6">Referenced files</h2>
          <p class="my-3">Local S3 fixture · demo/ · Read only</p>
          <v-btn v-if="!doc.hasPart?.length" color="primary" :disabled="busy" @click="write(true)">Register prefix</v-btn>
          <div v-for="(part,i) in doc.hasPart" :key="part.identifier">
            <strong>{{ doc.distribution[i].contentUrl }} · {{ part.name }}</strong>
            <p>{{ part.width }} × {{ part.height }} pixels</p>
            <p>WGS84 bounds {{ part.bounds.join(', ') }}</p>
            <p>Source revision {{ part.identifier }}</p>
          </div>
        </v-card>
      </v-col>
      <v-col cols="12" md="5">
        <v-card class="pa-5" color="teal-lighten-5" variant="flat">
          <h2 class="text-h6">Local Discovery</h2>
          <p class="mb-4">Search the current registered generation</p>
          <v-text-field label="Search by title" v-model="query" @keyup.enter="search" />
          <v-btn @click="search">Find resource</v-btn>
          <p class="mt-3" data-testid="results">{{ result }}</p>
        </v-card>
        <details class="mt-5"><summary>Canonical JSON-LD</summary><pre>{{ JSON.stringify(doc,null,2) }}</pre></details>
      </v-col>
    </v-row>
  </div>
</template>
<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { CzFormComposed, CzField } from '@cznethub/cznet-vue-core'
import CdSaveButton from './cd.save-button.vue'
import { GetObjectCommand, PutObjectCommand } from '@aws-sdk/client-s3'
import { createCookieS3Client } from './cookie-s3-client'
const props = defineProps<{doc:any, rid:string}>()
const emit = defineEmits(['merged'])
const client = createCookieS3Client(location.origin)
const target = {Bucket:'fixture', Key:props.rid+'/.hsmetadata/user_metadata.json'}
const schema = {type:'object', required:['title'], additionalProperties:false,
  properties:{title:{type:'string',title:'Title',minLength:1}}}
const draft = ref({title:''}), etag = ref(''), busy = ref(false)
const message = ref(''), query = ref(''), result = ref('')
async function read(){
  const res = await client.send(new GetObjectCommand(target))
  draft.value = JSON.parse(await res.Body!.transformToString())
  etag.value = res.ETag!
}
onMounted(read)
async function write(register:boolean){
  busy.value = true
  try {
    const request = register ? {Bucket:'fixture',Key:props.rid+'/.hsmetadata/references.json',
      IfNoneMatch:'*',Body:JSON.stringify({connection:'fixture',prefix:'demo/'})}
      : {...target,IfMatch:etag.value,Body:JSON.stringify(draft.value)}
    await client.send(new PutObjectCommand({...request,ContentType:'application/json'}))
    const res = await fetch('/fixture/'+props.rid+'/.hsjsonld/dataset_metadata.json',{cache:'no-store'})
    if(!res.ok) throw Error('Merge unavailable')
    emit('merged',await res.json())
    if(!register) await read()
    result.value = ''
    message.value = register ? 'Reference registered' : 'Title saved'
  } catch(e:any) {
    message.value = e.$metadata?.httpStatusCode === 412 ? 'Conflict. Keep your draft and reload to compare.' : 'Write failed. Check the fixture.'
  } finally {busy.value=false}
}
async function search(){
  const res = await fetch('/pilot-search?q='+encodeURIComponent(query.value))
  const data = await res.json()
  result.value = data.engine+' · '+(data.ids.length ? data.title+' · GeoTIFF '+(data.facets.GeoTIFF||0) : 'No results')
}
</script>
<style scoped>
.pilot {max-width:1050px;margin:auto}
pre {white-space:pre-wrap;overflow-wrap:anywhere;font-size:13px}
</style>

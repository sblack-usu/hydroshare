<template>
  <section class="mt-8" aria-label="Beta resources">
    <h2 class="text-h5">Owned by me</h2>
    <form @submit.prevent="search" class="d-flex ga-2 my-4">
      <v-text-field v-model="query" label="Search resources" variant="outlined" density="compact" hide-details maxlength="100"/>
      <v-btn type="submit" variant="tonal">Search</v-btn>
    </form>
    <v-btn-toggle mandatory v-model="filter" class="mb-4" color="primary" variant="outlined" density="compact">
      <v-btn value="all">All</v-btn><v-btn value="yes">Registered</v-btn><v-btn value="no">Not registered</v-btn>
    </v-btn-toggle>
    <v-alert v-if="notice" class="mb-3" variant="tonal">{{notice}}</v-alert>
    <v-progress-linear v-if="busy" indeterminate/>
    <v-alert v-else-if="failed" type="warning" variant="tonal">Unable to verify resource access. Retry or sign in again.</v-alert>
    <v-table v-else-if="rows.length">
      <thead><tr><th>Resource</th><th>Access</th><th>Pilot Status</th><th>Action</th></tr></thead>
      <tbody><tr v-for="row in rows" :key="row.id">
        <td>
          <a :href="'/resource-v2/'+row.id">{{row.title || 'Untitled resource'}}</a>
        </td>
        <td>Owner</td>
        <td><v-chip size="small" :color="row.registered ? 'success' : undefined">{{row.uncertain ? 'Verification required' : row.registered ? 'Registered' : 'Not registered'}}</v-chip>
          <small v-if="row.storage" class="d-block">{{row.storage}}</small>
          <small v-if="row.processing" class="d-block">{{row.processing}}</small>
        </td>
        <td>
          <span v-if="pending===row.id" role="status">Registering…</span>
          <v-btn v-else-if="row.eligible && !row.registered && !row.uncertain" :disabled="!!pending" variant="tonal" color="primary" size="small" @click="register(row)">Add to Pilot</v-btn>
          <span v-else-if="row.reason">{{row.reason}}</span>
        </td>
      </tr></tbody>
    </v-table>
    <p v-else class="my-4">No matching resources on this page.</p>
    <div class="d-flex justify-space-between align-center mt-4">
      <v-btn variant="text" :disabled="busy || page===1" @click="load(page-1)">Previous</v-btn>
      <span>Page {{page}}</span>
      <v-btn variant="text" :disabled="busy || !result.more" @click="load(page+1)">Next</v-btn>
    </div>
  </section>
</template>
<script setup lang="ts">
import {computed,ref,watch,onMounted,onUnmounted} from 'vue'
const props=defineProps<{session:any}>()
const query=ref(''),term=ref(''),page=ref(1)
const busy=ref(true),failed=ref(false),result=ref<any>({rows:[]})
const filter=ref("all"),pending=ref(""),notice=ref("")
const rows=computed(()=>result.value.rows.filter((row:any)=>filter.value==="all" || (!row.uncertain && row.registered===(filter.value==="yes"))))
async function register(row:any){
  if(pending.value || !window.confirm("Add "+row.title+" to the pilot? This stores metadata and file inventory in pilot storage for Discovery. No beta files or metadata will change."))return
  pending.value=row.id
  notice.value=""
  try{
    const res=await fetch("/pilot-resources/"+row.id+"/register",{method:"POST",headers:{"X-Pilot-Register":row.id}})
    notice.value=res.ok ? "Registered in the pilot. Check Pilot Status for indexing progress." : res.status===400 ? "Imported metadata needs attention. Open the resource and edit it before saving." : res.status===412 ? "The resource changed. Refresh before trying again." : "Registration could not be verified. Check access and storage before retrying."
  }catch{notice.value="Unable to verify registration. Refresh and check access."}
  finally{pending.value="";await load(page.value)}
}
let request=0
async function load(n:number){
  const id=++request
  busy.value=true
  failed.value=false
  page.value=n
  result.value={rows:[]}
  try{
    const params=new URLSearchParams({term:term.value,page:String(n)})
    const response=await fetch('/pilot-resources?'+params,{cache:'no-store'})
    if(!response.ok)throw Error()
    const data=await response.json()
    if(id===request)result.value=data
  }catch{if(id===request)failed.value=true}
  finally{if(id===request)busy.value=false}
}
function search(){term.value=query.value.trim();load(1)}

watch(()=>props.session,()=>{if(!pending.value)load(page.value)})
onMounted(()=>load(1))
onUnmounted(()=>request++)
</script>

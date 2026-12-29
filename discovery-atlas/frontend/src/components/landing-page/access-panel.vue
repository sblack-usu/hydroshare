<script setup lang="ts">
import {ref,onMounted} from "vue"
const props=defineProps<{rid:string,published:boolean}>()
const target=ref("bob"),kind=ref("user"),level=ref("view"),message=ref(""),acl=ref<any>(),mode=ref("mock")
const base="/hsapi/resource/"+props.rid+"/"
async function refresh(){
 acl.value=await (await fetch(base+"access/")).json()
 mode.value=(await (await fetch("/api/config")).json()).doiMode
}
async function share(){
 const r=await fetch(base+"share/"+level.value+"/"+kind.value+"/"+encodeURIComponent(target.value)+"/",{method:"POST"})
 message.value=r.ok?"Access updated.":(await r.json()).detail
 await refresh()
}
async function publish(){
 if(!confirm("Enable public reads and freeze content with a "+mode.value+" DOI?"))return
 const r=await fetch("/api/resources/"+props.rid+"/publish",{method:"POST"})
 if(!r.ok){message.value=(await r.json()).detail;return}
 location.reload()
}
onMounted(refresh)
</script>
<template>
<div class="d-flex flex-wrap ga-2 mb-4">
<v-btn size="small" variant="outlined" prepend-icon="mdi-account-multiple">Manage access
<v-dialog activator="parent" max-width="560"><v-card title="Manage access"><v-card-text>
<p v-for="g of acl?.users">User {{g.user}} · {{g.privilege}}</p>
<p v-for="g of acl?.groups">Group {{g.group}} · {{g.privilege}}</p>
<form class="mt-4" @submit.prevent="share">
<v-select label="Share with" v-model="kind" :items="['user','group']" @update:model-value="level='view';target=kind==='group'?'researchers':'bob'"/>
<v-text-field v-model="target" label="Name or ID"/>
<v-select v-model="level" label="Permission" :items="kind==='group'?['view','edit','none']:['view','edit','owner','none']"/>
<v-btn type="submit" color="primary">Apply</v-btn></form></v-card-text><p class="pa-3">{{message}}</p></v-card></v-dialog>
</v-btn>
<v-btn v-if="!published" size="small" variant="outlined" @click="publish">Publish with {{mode}} DOI</v-btn>
<span>{{message}}</span>
</div></template>

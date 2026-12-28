<template>
  <v-app>
    <header v-if="home" class="pilot-bar">
      <nav aria-label="Main">
        <a href="/" class="brand"><v-icon icon="mdi-water" /> HydroShare <small>Beta pilot</small></a>
        <a v-if="session.user" href="/">My Resources</a>
        <a v-if="session.bound || session.canSearch" href="/discover">Discover</a>
        <form v-if="session.user" method="post" action="/auth/logout">
          <v-btn variant="text" type="submit" size="small">Sign out</v-btn>
        </form>
      </nav>
    </header>
    <v-container
      id="main-container"
      :class="{ 'main-container--fluid-md': $route.meta.fluidBelowLg }"
    >
      <v-progress-linear v-if="home && !ready" indeterminate />
      <v-alert v-else-if="home && selected && (!session.user || (session.owned && !session.editable && (session.registered || $route.path.endsWith('/edit'))))" type="warning">
        {{session.reason || 'Resource unavailable or access expired.'}} <a href="/">Return to My Resources</a>
      </v-alert>
      <section v-else-if="home && ((!session.bound && !session.owned && !(session.canSearch && $route.path === '/discover')) || $route.path === '/')" class="pilot-home">
        <div class="text-overline text-primary">{{ session.user || 'HydroShare beta' }}</div>
        <h1 class="text-h3 font-weight-bold mb-4">{{ session.user ? 'My Resources' : 'HydroShare pilot' }}</h1>
        <template v-if="!session.user">
          <p class="mb-6">{{ session.error ? 'Session unavailable. Please sign in again.' : 'Sign in to manage your pilot resources and search their metadata.' }}</p>
          <v-btn color="primary" href="/auth/login">Sign in with HydroShare</v-btn>
        </template>
        <template v-else>
          <p>Open a title to preview metadata. Add to Pilot registers in pilot storage. Metadata stays in pilot storage. Only new file uploads write to beta.</p><p class="text-caption mt-2">Metadata storage · {{session.storage}}</p>
          <MyResources :session="session" />
        </template>
      </section>
      <div v-else class="app-shell">
        <router-view name="toc" />
        <div class="app-content">
          <router-view name="content" :key="$route.fullPath" />
        </div>
      </div>
    </v-container>

    <cz-notifications/>

    <link v-if="!pilot"
      href="https://fonts.googleapis.com/css?family=Roboto:100,300,400,500,700,900"
      rel="stylesheet"
    />
    <link v-if="!pilot"
      href="https://cdn.jsdelivr.net/npm/@mdi/font@6.x/css/materialdesignicons.min.css"
      rel="stylesheet"
    />
  </v-app>
</template>

<script setup lang="ts">
import MyResources from "./components/MyResources.vue";
import {ref,provide} from "vue";
const selected=location.pathname.match(/^\/resource-v2\/([a-f0-9]{32})/)?.[1];
const home=import.meta.env.VITE_PILOT_HOME==="1";
const session=ref<any>({});
provide("pilotSession",session);
const ready=ref(false);
if(home){
  async function refresh(){
    try{
      const response=await fetch("/pilot-session"+(selected?"?owned="+selected:""),{cache:"no-store"});
      if(!response.ok) throw Error();
      const data=await response.json();
      if(!data.user && (session.value.user || location.pathname!=="/")) data.error=true;
      session.value=data;
    }catch{session.value={error:true}}
    ready.value=true;
  }
  refresh();
  window.addEventListener("pageshow",e=>{if(e.persisted)location.reload()});
  window.setInterval(()=>{if(session.value.user)refresh()},60000);
}
import "@mdi/font/css/materialdesignicons.min.css";
const pilot = import.meta.env.VITE_PILOT === "1" || import.meta.env.VITE_FULL_DEMO === "1";
import { CzNotifications } from "@cznethub/cznet-vue-core";
</script>

<style lang="scss" scoped>
.pilot-bar { background:#123f59; color:white; }
.pilot-bar nav { display:flex; align-items:center; flex-wrap:wrap; gap:1rem; max-width:1380px; padding:14px 4%; margin:auto; }
.pilot-bar a {color:white; text-decoration:none;}
.pilot-bar a:hover {text-decoration:underline;}
.brand {margin-right:auto;font-size:1.3rem;font-weight:bold;}
.brand small {color:#a9e2ed;font-weight:400;}
.pilot-home {max-width:820px;margin:7vh auto;overflow-wrap:anywhere;}
.app-shell {
  display: flex;
  align-items: flex-start;
  gap: 1.5rem;
}

// Tighten the TOC ↔ content gap on smaller laptops so the saved space goes to
// the content area, not the gutter.
@media (max-width: 1439px) {
  .app-shell {
    gap: 1rem;
  }
}

.app-content {
  flex: 1 1 auto;
  min-width: 0;
}
</style>

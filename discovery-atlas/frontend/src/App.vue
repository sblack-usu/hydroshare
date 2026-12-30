<template>
  <component :is="localZones ? 'v-app' : 'div'">
    <header v-if="localZones" class="pilot-bar">
      <nav aria-label="Main">
        <router-link to="/" class="brand"><v-icon icon="mdi-water" /> HydroShare</router-link>
        <router-link to="/">Discover</router-link>
        <router-link to="/my-resources/">My Resources</router-link>
        <router-link to="/collaborate/">Collaborate</router-link>
        <v-btn v-if="!signedIn" variant="text" @click="login">Sign in</v-btn>
        <v-btn v-else variant="text" @click="creating=true">Create resource</v-btn>
        <form v-if="oidc && signedIn" method="post" action="/api/oidc/logout">
          <v-btn type="submit" variant="text">Sign out</v-btn>
        </form>
        <v-dialog v-model="creating" max-width="520"><v-card title="Create a resource"><v-card-text>
        <form @submit.prevent="createResource"><v-text-field label="Resource title" v-model="title" required/>
        <v-btn type="submit" color="primary" :disabled="!title.trim()||busy">Create</v-btn>
        <p>{{error}}</p></form></v-card-text></v-card></v-dialog>
      </nav>
    </header>
    <v-container
      id="main-container"
      :class="{ 'main-container--fluid-md': $route.name === 'pilot-resource' }"
    >
      <router-view name="content" :key="$route.fullPath" />
    </v-container>
    <cz-notifications />
  </component>
  <link
    v-if="!localZones"
    href="https://fonts.googleapis.com/css?family=Roboto:100,300,400,500,700,900"
    rel="stylesheet"
  />
  <link
    v-if="!localZones"
    href="https://cdn.jsdelivr.net/npm/@mdi/font@6.x/css/materialdesignicons.min.css"
    rel="stylesheet"
  />
</template>

<script lang="ts">
import { Component, Vue, toNative } from "vue-facing-decorator";
import { CzNotifications } from "@cznethub/cznet-vue-core";

@Component({
  name: "app",
  components: { CzNotifications },
})
class App extends Vue {
  localZones = import.meta.env.VITE_LOCAL_ZONES === "1";
  oidc=false;
  signedIn = false;
  creating=false;
  title="";
  busy=false;
  error="";
  async login(){
    if(this.oidc){location.assign("/api/oidc/login?next="+encodeURIComponent(location.pathname));return}
    if((await fetch("/api/session?require=true")).ok) location.reload()
  }
  async createResource(){
    this.busy=true
    try{
      const response=await fetch("/api/resources",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({name:this.title})})
      if(!response.ok) throw Error()
      const {id}=await response.json()
      this.creating=false
      this.title=""
      await this.$router.push("/resource-v2/"+id)
    }catch{this.error="Could not create resource."}finally{this.busy=false}
  }
  async created() {
    if(typeof document==="undefined") return;
    document.documentElement.classList.add("pilot");
    const session=await (await fetch("/api/session")).json(); this.oidc=session.oidc; this.signedIn=session.signedIn;
    if(/^#[a-f0-9]{32}$/.test(location.hash)) this.$router.replace("/resource-v2/"+location.hash.slice(1))
  }
}
export default toNative(App);
</script>

<style lang="scss">
/* Standalone pages and Vuetify overlays use the fonts shipped with the app. */
html.pilot {
  body {
    font:
      1rem/1.5 Inter,
      system-ui,
      sans-serif;
    color: #203447;
  }

  :is(
    .text-h1,
    .text-h2,
    .text-h3,
    .text-h4,
    .text-h5,
    .text-h6,
    .text-body-1,
    .text-body-2,
    .text-subtitle-1,
    .text-subtitle-2,
    .text-overline,
    .text-caption,
    .text-button
  ) {
    font-family: Inter, system-ui, sans-serif !important;
  }
}
html.pilot .v-application {
  font-family: Inter, system-ui, sans-serif;
}
</style>
<style lang="scss" scoped>
.pilot-bar {
  background: #123f59;
  color: white;
}
.pilot-bar nav {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 1rem;
  max-width: 1380px;
  padding: 14px 4%;
  margin: auto;
}
.pilot-bar a {
  color: white;
  text-decoration: none;
}
.pilot-bar a:hover {
  text-decoration: underline;
}
.brand {
  margin-right: auto;
  font-size: 1.3rem;
  font-weight: bold;
}
.brand small {
  color: #a9e2ed;
  font-weight: 400;
}
</style>

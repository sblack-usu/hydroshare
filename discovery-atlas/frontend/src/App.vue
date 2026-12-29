<template>
  <component :is="localZones ? 'v-app' : 'div'">
    <header v-if="localZones" class="pilot-bar">
      <nav aria-label="Main">
        <router-link
          :to="signedIn ? '/my-resources' : '/sign-in'"
          class="brand"
        >
          <v-icon icon="mdi-water" /> HydroShare
          <small>{{ hydroshare ? "Beta pilot" : "Pilot" }}</small>
        </router-link>
        <router-link v-if="signedIn" to="/my-resources"
          >My Resources</router-link
        >
        <router-link v-if="signedIn" to="/">Discover</router-link>
        <form v-if="signedIn && hydroshare" action="/auth/logout" method="post">
          <v-btn variant="text" type="submit" size="small">Sign out</v-btn>
        </form>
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
  signedIn = false;
  hydroshare = typeof location !== "undefined" && location.pathname === "/sign-in";
  async created() {
    if (!this.localZones || typeof document === "undefined") return;
    document.documentElement.classList.add("pilot");
    if (location.pathname === "/sign-in") return;
    const response = await fetch("/api/session");
    if (response.ok) {
      this.hydroshare = (await response.json()).hydroshare;
      this.signedIn = true;
    } else if (response.status === 401) location.replace("/sign-in");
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

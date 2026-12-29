<template>
  <v-container id="main-container">
    <nav v-if="signedIn" class="d-flex flex-wrap align-center ga-4 mb-6 py-3 border-b">
      <strong class="d-flex align-center ga-2">
        <img src="/favicon.png" width="32" height="32" alt="" />
        HydroShare · Beta
      </strong>
      <router-link to="/my-resources">My Resources</router-link>
      <router-link to="/">Discover</router-link>
      <v-spacer />
      <form action="/auth/logout" method="post"><v-btn type="submit" variant="text">Sign out</v-btn></form>
    </nav>
    <router-view name="content" :key="$route.fullPath" />
  </v-container>

  <cz-notifications/>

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
  async created() {
    if (!this.localZones || typeof document === "undefined") return;
    document.documentElement.classList.add("pilot");
    if (location.pathname === "/sign-in") return;
    const response = await fetch("/api/session");
    if (response.ok) this.signedIn = (await response.json()).hydroshare;
    else if (response.status === 401) location.replace("/sign-in");
  }
}
export default toNative(App);
</script>

<style lang="scss">
/* Standalone pages and Vuetify overlays use the fonts shipped with the app. */
html.pilot {
  body {
    font: 1rem/1.5 Inter, system-ui, sans-serif;
    color: #203447;
  }

  :is(.text-h1, .text-h2, .text-h3, .text-h4, .text-h5, .text-h6,
      .text-body-1, .text-body-2, .text-subtitle-1, .text-subtitle-2,
      .text-overline, .text-caption, .text-button) {
    font-family: Inter, system-ui, sans-serif !important;
  }

  a:not(.v-btn) {
    color: #105e9d;
    text-underline-offset: 0.2em;
  }

  nav a {
    text-decoration: none;
    &:hover, &.router-link-exact-active {
      text-decoration: underline;
      text-decoration-thickness: 2px;
    }
  }
}
</style>

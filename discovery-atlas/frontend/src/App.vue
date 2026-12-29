<template>
  <v-container id="main-container">
    <nav v-if="signedIn" class="d-flex align-center ga-4 mb-6 py-3 border-b">
      <strong>HydroShare · Beta</strong>
      <router-link to="/my-resources">My Resources</router-link>
      <router-link to="/">Discover</router-link>
      <v-spacer />
      <form action="/auth/logout" method="post"><v-btn type="submit" variant="text">Sign out</v-btn></form>
    </nav>
    <router-view name="content" :key="$route.fullPath" />
  </v-container>

  <cz-notifications/>

  <link
    href="https://fonts.googleapis.com/css?family=Roboto:100,300,400,500,700,900"
    rel="stylesheet"
  />
  <link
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
  signedIn = false;
  async created() {
    if (import.meta.env.VITE_LOCAL_ZONES !== "1" || location.pathname === "/sign-in") return;
    const response = await fetch("/api/session");
    if (response.ok) this.signedIn = (await response.json()).hydroshare;
    else if (response.status === 401) location.replace("/sign-in");
  }
}
export default toNative(App);
</script>

<style lang="scss" scoped></style>
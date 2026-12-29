import { createApp } from "vue";
import { createVuetify } from "vuetify";
import * as components from "vuetify/components";
import * as directives from "vuetify/directives";
import "vuetify/styles";
import "@mdi/font/css/materialdesignicons.css";
import App from "./App.vue";
createApp(App)
  .use(
    createVuetify({
      components,
      directives,
      theme: { themes: { light: { colors: { primary: "#00695c" } } } },
    }),
  )
  .mount("#app");

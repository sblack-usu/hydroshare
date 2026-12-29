import { RouteRecordRaw } from "vue-router";
import CdSearchResults from "@/components/search-results/cd.search-results.vue";
import CdFooter from "@/components/base/cd.footer.vue";
import AuthRedirect from "@/components/account/auth-redirect.vue";

export const routes: RouteRecordRaw[] = [
  {
    name: "search",
    path: "/",
    components: {
      content: CdSearchResults,
      footer: CdFooter,
    },
    meta: {
      title: "Search",
    },
    beforeEnter(to) {
      // If no query parameters are provided, default to published filter sorted by date created descending
      if (import.meta.env.VITE_LOCAL_ZONES !== "1" && Object.keys(to.query).length === 0) {
        return { name: "search", query: { sortBy: "datePublished", order: "desc", a: "Published" } };
      }
    },
  },
  {
    name: "auth-redirect",
    path: "/auth-redirect",
    components: {
      content: AuthRedirect,
    },
    meta: {
      hideNavigation: true,
    },
  },
  /** @see https://router.vuejs.org/guide/migration/#removed-star-or-catch-all-routes */
  { path: "/:pathMatch(.*)*", name: "not-found", redirect: { name: "search" } },
  {
    path: "/:pathMatch(.*)",
    name: "bad-not-found",
    redirect: { name: "search" },
  },
];

if (import.meta.env.VITE_LOCAL_ZONES === "1") {
  for (const path of ["/my-resources", "/sign-in"]) {
    routes.unshift({path,components:{content:()=>import("./components/landing-page/pilot-account.vue")}});
  }
  routes.unshift({
    path: "/resource-v2/:resourceId",
    name: "pilot-resource",
    components: { content: () => import("./components/landing-page/pilot-resource.vue") },
    meta: { title: "Resource" },
  });
}

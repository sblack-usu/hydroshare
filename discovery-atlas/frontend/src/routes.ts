import { RouteRecordRaw } from "vue-router";
import CdSearchResults from "@/components/search-results/cd.search-results.vue";
import CdFooter from "@/components/base/cd.footer.vue";

export const routes: RouteRecordRaw[] = [
  ...["my-resources", "collaborate"].map(name => ({
    name, path: "/" + name + "/",
    components: { content: () => import("./components/workspace.vue") },
    meta: { title: name === "collaborate" ? "Collaborate" : "My Resources" },
  })),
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
  /** @see https://router.vuejs.org/guide/migration/#removed-star-or-catch-all-routes */
  { path: "/:pathMatch(.*)*", name: "not-found", redirect: { name: "search" } },
  {
    path: "/:pathMatch(.*)",
    name: "bad-not-found",
    redirect: { name: "search" },
  },
];

if (import.meta.env.VITE_LOCAL_ZONES === "1") {
  routes.unshift({
    path: "/resource-v2/:resourceId",
    name: "pilot-resource",
    components: { content: () => import("./components/landing-page/pilot-resource.vue") },
    meta: { title: "Resource" },
  });
}

<template>
  <aside id="app-toc">
    <div class="toc-inner">
      <div class="toc-title">On this page</div>
      <ul>
        <li
          v-for="item in items"
          :key="item.to"
          class="toc-item"
          :class="{ active: active === item.to }"
        >
          <a class="toc-link" :href="item.to" @click.prevent="jump(item.to)">{{
            item.text
          }}</a>
        </li>
      </ul>
    </div>
  </aside>
</template>
<script setup lang="ts">
import { ref, onMounted, onUnmounted } from "vue";
const props = defineProps<{ items: { to: string; text: string }[] }>();
const active = ref("#overview");
function update() {
  active.value =
    props.items
      .filter(
        (i) =>
          (document.querySelector(i.to)?.getBoundingClientRect().top ??
            Infinity) < 110,
      )
      .pop()?.to || "#overview";
}
function jump(id: string) {
  document.querySelector(id)?.scrollIntoView();
  active.value = id;
}
onMounted(() => window.addEventListener("scroll", update, { passive: true }));
onUnmounted(() => window.removeEventListener("scroll", update));
</script>
<style lang="scss" scoped>
#app-toc {
  // Stays in flow to reserve the column; .toc-inner is what gets pinned.
  align-self: stretch;
  width: 220px;
  flex-shrink: 0;
  padding: 0.25rem 0 0.5rem;
}

.toc-inner {
  // Standalone (not embedded in the host iframe) native sticky is enough.
  // Embedded, `is-pinned` swaps in `position: fixed` with a computed top —
  // see updatePinned() for why sticky and transform both fail there.
  position: sticky;
  top: 1rem;

  // No transition: `top` IS the scroll position, so easing it makes the TOC
  // visibly trail the page rather than track it.
  &.is-pinned {
    // inline styles supply position/top/left/width/max-height
    scrollbar-width: thin;
  }
}

.toc-title {
  font-size: 0.6875rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: rgba(0, 0, 0, 0.45);
  padding: 0 0 0.5rem 0.875rem;
}

// Below 1440px (typical 13"/14" laptops at native scale), the 220px TOC plus
// the shell gap is too greedy. Shrink the sidebar and the inner spacing.
@media (max-width: 1439px) {
  #app-toc {
    width: 170px;
    font-size: 0.875rem;
  }
}

// Below 1100px, hide the TOC altogether — the content is too narrow for a
// usable sidebar at that point. Users on small screens can still navigate via
// browser-native page scroll.
@media (max-width: 1099px) {
  #app-toc {
    display: none;
  }
}

#app-toc ul {
  list-style-type: none;
  padding-left: 0;
  margin: 0;
  // A continuous rail behind the items, so the active marker reads as a
  // position along the page rather than a detached coloured tick.
  border-left: 1px solid rgba(0, 0, 0, 0.09);
}

.toc-item {
  position: relative;
  font-size: 0.8125rem;
  line-height: 1.25rem;
  color: rgba(0, 0, 0, 0.6);
  transition:
    color 0.15s ease,
    background-color 0.15s ease;
  border-radius: 0 4px 4px 0;

  // The active rail segment sits on top of the shared 1px track.
  &::before {
    content: "";
    position: absolute;
    left: -1px;
    top: 0;
    bottom: 0;
    width: 2px;
    background-color: transparent;
    transition: background-color 0.15s ease;
  }

  &:hover {
    color: rgba(0, 0, 0, 0.87);
    background-color: rgba(0, 0, 0, 0.035);
  }

  &.active {
    color: #4bb5c1;
    font-weight: 600;

    &::before {
      background-color: #4bb5c1;
    }
  }

  &.toc-nested {
    font-size: 0.75rem;

    .toc-link {
      padding-left: 1.75rem;
    }
  }
}

.toc-link {
  display: block;
  color: inherit;
  text-decoration: none;
  padding: 0.3125rem 0.5rem 0.3125rem 0.875rem;

  &:focus-visible {
    outline: 2px solid #4bb5c1;
    outline-offset: -2px;
    border-radius: 4px;
  }
}
</style>

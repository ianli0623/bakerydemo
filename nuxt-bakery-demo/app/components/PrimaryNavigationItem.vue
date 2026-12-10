<script setup lang="ts">
import type { BakeryNavigationItem } from '#shared/types/bakery';
import { NavigationDisclosureController } from '~/utils/navigation-disclosure';
import {
  getNavigationChildLinks,
  getNavigationLabels,
  getNavigationItemLabel,
  isNavigationChildActive,
  isNavigationItemActive,
} from '~/utils/site-presentation';

const props = defineProps<{ item: BakeryNavigationItem }>();
const emit = defineEmits<{ navigate: [] }>();
const route = useRoute();
const { t } = useI18n();
const localePath = useLocalePath();
const root = ref<HTMLElement | null>(null);
const trigger = ref<HTMLButtonElement | null>(null);
const disclosure = reactive(new NavigationDisclosureController());
// Match SSR before applying browser-only hashes to avoid stale hydrated aria-current.
const hashReady = ref(false);
const currentNavigationPath = computed(
  () => route.fullPath.split('#', 1)[0] + (hashReady.value ? route.hash : ''),
);
const label = computed(() =>
  getNavigationItemLabel(props.item, t('navigation.home')),
);
const children = computed(() =>
  getNavigationChildLinks(props.item.slug, getNavigationLabels(t)),
);
const active = computed(
  () =>
    isNavigationItemActive(props.item.path, route.path) ||
    children.value.some((child) =>
      isNavigationChildActive(
        localePath(child.path),
        currentNavigationPath.value,
      ),
    ),
);
const submenuId = computed(() => `navigation-submenu-${props.item.id}`);

function onEscape(event: KeyboardEvent) {
  if (event.key !== 'Escape' || !disclosure.open) return;
  const focusWithin = root.value?.contains(document.activeElement);
  event.preventDefault();
  event.stopPropagation();
  disclosure.dismiss();
  if (focusWithin) trigger.value?.focus();
}

function onFocusout(event: FocusEvent) {
  disclosure.focusOut(
    Boolean(root.value?.contains(event.relatedTarget as Node | null)),
  );
}

function onPointerEnter(event: PointerEvent) {
  if (!children.value.length) return;
  disclosure.pointerEnter(
    event.pointerType,
    window.matchMedia('(min-width: 901px) and (any-hover: hover)').matches,
  );
}

function onPointerLeave(event: PointerEvent) {
  disclosure.pointerLeave(
    event.pointerType,
    Boolean(root.value?.contains(document.activeElement)),
  );
}

function onPointerdown(event: PointerEvent) {
  if (!root.value?.contains(event.target as Node | null)) disclosure.close();
}

function navigate(event: MouseEvent) {
  disclosure.close();
  emit('navigate');
  // Same-page submenu queries otherwise retain the previous section's scroll.
  if (
    !event.metaKey &&
    !event.ctrlKey &&
    !event.shiftKey &&
    !event.altKey &&
    event.button === 0
  ) {
    window.scrollTo({ top: 0, left: 0, behavior: 'instant' });
  }
}

watch(
  () => route.fullPath,
  () => {
    disclosure.close();
  },
);
onMounted(() => {
  hashReady.value = true;
  document.addEventListener('pointerdown', onPointerdown);
  document.addEventListener('keydown', onEscape);
});
onBeforeUnmount(() => {
  document.removeEventListener('pointerdown', onPointerdown);
  document.removeEventListener('keydown', onEscape);
});
</script>

<template>
  <div
    ref="root"
    class="nav-item"
    :class="{
      'nav-item--active': active,
      'nav-item--ecosystem': item.slug === 'ecosystem',
    }"
    @focusout="onFocusout"
    @pointerenter="onPointerEnter"
    @pointerleave="onPointerLeave"
    @keydown.esc="onEscape"
  >
    <div class="nav-item__row">
      <NuxtLink
        class="nav-link"
        :to="localePath(item.slug ? `/${item.slug}/` : '/')"
        :aria-current="
          isNavigationItemActive(item.path, route.path) ? 'page' : undefined
        "
        @click="navigate"
        >{{ label }}</NuxtLink
      >
      <button
        v-if="children.length"
        ref="trigger"
        class="nav-submenu-toggle"
        type="button"
        :aria-expanded="disclosure.open"
        :aria-controls="submenuId"
        :aria-label="t('navigation.toggleSubmenu', { title: label })"
        @click="disclosure.toggle()"
      >
        <span aria-hidden="true">▾</span>
      </button>
    </div>
    <ul
      v-if="children.length"
      :id="submenuId"
      class="nav-submenu"
      :hidden="!disclosure.open"
    >
      <li v-for="child in children" :key="child.id">
        <NuxtLink
          :to="localePath(child.path)"
          :aria-current="
            isNavigationChildActive(
              localePath(child.path),
              currentNavigationPath,
            )
              ? 'page'
              : undefined
          "
          @click="navigate"
          >{{ child.label }}</NuxtLink
        >
      </li>
    </ul>
  </div>
</template>

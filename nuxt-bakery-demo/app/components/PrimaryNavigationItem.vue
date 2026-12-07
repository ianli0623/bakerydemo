<script setup lang="ts">
import type { BakeryNavigationItem } from '#shared/types/bakery';
import { NavigationDisclosureController } from '~/utils/navigation-disclosure';
import {
  getNavigationChildLinks,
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
const label = computed(() =>
  getNavigationItemLabel(props.item, t('navigation.home')),
);
const children = computed(() =>
  getNavigationChildLinks(props.item.slug, {
    domains: t('navigation.standardDomains'),
    scheme: t('navigation.certificationScheme'),
  }),
);
const active = computed(
  () =>
    isNavigationItemActive(props.item.path, route.path) ||
    children.value.some((child) =>
      isNavigationChildActive(localePath(child.path), route.fullPath),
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

function navigate() {
  disclosure.close();
  emit('navigate');
}

watch(
  () => route.fullPath,
  () => {
    disclosure.close();
  },
);
onMounted(() => {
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
    :class="{ 'nav-item--active': active }"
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
            isNavigationChildActive(localePath(child.path), route.fullPath)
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

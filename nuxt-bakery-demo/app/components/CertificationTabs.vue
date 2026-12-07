<script setup lang="ts">
import type { BakeryStreamBlock } from '#shared/types/bakery';
import ContentLink from '~/components/blocks/ContentLink.vue';
import {
  getCertificationPresentation,
  getCertificationTabKey,
  type CertificationTabKey,
} from '~/utils/certification-tabs';
import { getNextResourceTabIndex } from '~/utils/resource-tabs';

const props = defineProps<{
  blocks: BakeryStreamBlock[];
  reservedAnchors: string[];
}>();
const route = useRoute();
const router = useRouter();
const { t } = useI18n();
const root = ref<HTMLElement | null>(null);
const view = computed(() => getCertificationPresentation(props.blocks));
const activeKey = ref(
  getCertificationTabKey(route.query.tab, '', view.value?.tabs || []),
);
const registryOpened = ref(activeKey.value === 'vendors');
watch(activeKey, (key) => {
  if (key === 'vendors') registryOpened.value = true;
});
const reserved = computed(() => [...props.reservedAnchors, 'certified-list']);
const panelId = (key: CertificationTabKey) =>
  key === 'vendors' ? 'certified-list' : `certification-panel-${key}`;
function syncSelection() {
  activeKey.value = getCertificationTabKey(
    route.query.tab,
    route.hash,
    view.value?.tabs || [],
  );
}
watch([view, () => route.query.tab, () => route.hash], syncSelection, {
  flush: 'post',
});
onMounted(syncSelection);

async function selectTab(key: CertificationTabKey, focus = false) {
  activeKey.value = key;
  if (focus) {
    await nextTick();
    root.value
      ?.querySelector<HTMLButtonElement>(`#certification-tab-${key}`)
      ?.focus({ preventScroll: true });
  }
  await router.replace({
    path: route.path,
    query: { ...route.query, tab: key },
    hash: '',
  });
}
function onKeydown(event: KeyboardEvent, index: number) {
  const next = getNextResourceTabIndex(
    index,
    view.value?.tabs.length || 0,
    event.key,
  );
  if (next === null || !view.value) return;
  event.preventDefault();
  void selectTab(view.value.tabs[next]!.key, true);
}
</script>

<template>
  <div v-if="view" ref="root" class="certification-content">
    <StreamField
      v-if="view.before.length"
      :blocks="view.before"
      page-slug="certification"
      :reserved-anchors="reserved"
    />
    <section
      class="resource-tabs certification-tabs"
      aria-labelledby="certification-tabs-heading"
    >
      <h2 id="certification-tabs-heading" class="section-title">
        {{ view.heading || t('organizations.tabsLabel') }}
      </h2>
      <p v-if="view.introduction">{{ view.introduction }}</p>
      <div
        class="resource-tabs__list"
        role="tablist"
        :aria-label="t('organizations.tabsLabel')"
        aria-orientation="horizontal"
      >
        <button
          v-for="(tab, index) in view.tabs"
          :id="`certification-tab-${tab.key}`"
          :key="tab.key"
          class="resource-tabs__tab"
          type="button"
          role="tab"
          :aria-controls="panelId(tab.key)"
          :aria-selected="activeKey === tab.key"
          :tabindex="activeKey === tab.key ? 0 : -1"
          @click="selectTab(tab.key)"
          @keydown="onKeydown($event, index)"
        >
          {{ tab.card.title }}
        </button>
      </div>
      <section
        v-for="tab in view.tabs"
        :id="panelId(tab.key)"
        :key="tab.key"
        class="resource-tabs__panel"
        role="tabpanel"
        :aria-labelledby="`certification-tab-${tab.key}`"
        :hidden="activeKey !== tab.key"
        tabindex="0"
      >
        <ComplianceRegistry
          v-if="tab.key === 'vendors' && registryOpened"
          deferred
        />
        <div v-if="tab.key !== 'vendors'" class="resource-tabs__intro">
          <p>{{ tab.card.summary }}</p>
          <ContentLink v-if="tab.card.link" :link="tab.card.link" />
        </div>
        <StreamField
          v-if="tab.blocks.length"
          :blocks="tab.blocks"
          page-slug="certification"
          :reserved-anchors="reserved"
        />
        <p v-else-if="tab.key !== 'vendors'" class="state-panel" role="status">
          {{ t('organizations.empty') }}
        </p>
      </section>
    </section>
    <StreamField
      v-if="view.after.length"
      :blocks="view.after"
      page-slug="certification"
      :reserved-anchors="reserved"
    />
  </div>
  <StreamField
    v-else
    :blocks="blocks"
    page-slug="certification"
    :reserved-anchors="reservedAnchors"
  />
</template>

<script setup lang="ts">
import type { BakeryStreamBlock } from '#shared/types/bakery';
import ContentLink from '~/components/blocks/ContentLink.vue';
import {
  getEcosystemPresentation,
  getEcosystemTabKey,
  type EcosystemTabKey,
} from '~/utils/ecosystem-tabs';
import { getNextResourceTabIndex } from '~/utils/resource-tabs';

const props = defineProps<{
  blocks: BakeryStreamBlock[];
  reservedAnchors: string[];
  caseKicker?: string;
  caseHeading?: string;
  caseIntroduction?: string;
}>();
const route = useRoute();
const router = useRouter();
const { t } = useI18n();
const root = ref<HTMLElement | null>(null);
const view = computed(() => getEcosystemPresentation(props.blocks));
// The browser hash is applied after hydration because it is not sent to SSR.
const activeKey = ref(getEcosystemTabKey(route.query.tab, ''));
const reserved = computed(() => [...props.reservedAnchors, 'case-studies']);
function syncSelection() {
  activeKey.value = getEcosystemTabKey(route.query.tab, route.hash);
}
watch([() => route.query.tab, () => route.hash], syncSelection, {
  flush: 'post',
});
onMounted(syncSelection);

async function selectTab(key: EcosystemTabKey, focus = false) {
  activeKey.value = key;
  if (focus) {
    await nextTick();
    root.value
      ?.querySelector<HTMLButtonElement>(`#ecosystem-tab-${key}`)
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
  <div v-if="view" ref="root" class="resource-tabs ecosystem-tabs">
    <p v-if="view.eyebrow" class="section-eyebrow">{{ view.eyebrow }}</p>
    <div
      class="resource-tabs__list"
      role="tablist"
      :aria-label="t('ecosystem.tabsLabel')"
      aria-orientation="horizontal"
    >
      <button
        v-for="(tab, index) in view.tabs"
        :id="`ecosystem-tab-${tab.key}`"
        :key="tab.key"
        class="resource-tabs__tab"
        type="button"
        role="tab"
        :aria-controls="`ecosystem-panel-${tab.key}`"
        :aria-selected="activeKey === tab.key"
        :tabindex="activeKey === tab.key ? 0 : -1"
        @click="selectTab(tab.key)"
        @keydown="onKeydown($event, index)"
      >
        {{ tab.card.title }}
      </button>
    </div>
    <div
      v-for="tab in view.tabs"
      :id="`ecosystem-panel-${tab.key}`"
      :key="tab.key"
      class="resource-tabs__panel"
      role="tabpanel"
      :aria-labelledby="`ecosystem-tab-${tab.key}`"
      :hidden="activeKey !== tab.key"
      tabindex="0"
    >
      <div class="resource-tabs__intro">
        <p v-if="tab.card.number || tab.card.eyebrow" class="section-eyebrow">
          {{ [tab.card.number, tab.card.eyebrow].filter(Boolean).join(' · ') }}
        </p>
        <p>{{ tab.card.summary }}</p>
        <ContentLink v-if="tab.card.link" :link="tab.card.link" />
      </div>
      <div v-if="tab.key === 'cases'" id="case-studies">
        <header
          v-if="caseKicker || caseHeading || caseIntroduction"
          class="standard-section__intro"
        >
          <p v-if="caseKicker" class="section-kicker">{{ caseKicker }}</p>
          <h2
            v-if="caseHeading"
            id="cases-heading"
            class="standard-section__title"
          >
            {{ caseHeading }}
          </h2>
          <p v-if="caseIntroduction" class="standard-section__description">
            {{ caseIntroduction }}
          </p>
        </header>
        <StreamField
          v-if="tab.blocks.length"
          :blocks="tab.blocks"
          page-slug="ecosystem"
          :reserved-anchors="reserved"
        />
      </div>
    </div>
    <StreamField
      v-if="view.after.length"
      :blocks="view.after"
      page-slug="ecosystem"
      :reserved-anchors="reserved"
    />
  </div>
  <StreamField
    v-else
    :blocks="blocks"
    page-slug="ecosystem"
    :reserved-anchors="reservedAnchors"
  />
</template>

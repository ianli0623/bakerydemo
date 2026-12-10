<script setup lang="ts">
import type { BakeryStreamBlock } from '#shared/types/bakery';
import ContentLink from '~/components/blocks/ContentLink.vue';
import {
  getEcosystemPresentation,
  getEcosystemTabKey,
} from '~/utils/ecosystem-tabs';

const props = defineProps<{
  blocks: BakeryStreamBlock[];
  reservedAnchors: string[];
  caseKicker?: string;
  caseHeading?: string;
  caseIntroduction?: string;
}>();
const route = useRoute();
const view = computed(() => getEcosystemPresentation(props.blocks));
// The browser hash is applied after hydration because it is not sent to SSR.
const activeKey = ref(getEcosystemTabKey(route.query.tab, ''));
const selected = computed(() =>
  view.value?.tabs.find((item) => item.key === activeKey.value),
);
const reserved = computed(() => [...props.reservedAnchors, 'case-studies']);
function syncSelection() {
  activeKey.value = getEcosystemTabKey(route.query.tab, route.hash);
}
watch([() => route.query.tab, () => route.hash], syncSelection, {
  flush: 'post',
});
onMounted(syncSelection);
</script>

<template>
  <div v-if="view && selected" class="ecosystem-content">
    <p v-if="view.eyebrow" class="section-eyebrow">{{ view.eyebrow }}</p>
    <div :id="`ecosystem-panel-${selected.key}`" class="resource-tabs__panel">
      <h2 class="section-title">{{ selected.card.title }}</h2>
      <div class="resource-tabs__intro">
        <p
          v-if="selected.card.number || selected.card.eyebrow"
          class="section-eyebrow"
        >
          {{
            [selected.card.number, selected.card.eyebrow]
              .filter(Boolean)
              .join(' · ')
          }}
        </p>
        <p>{{ selected.card.summary }}</p>
        <ContentLink v-if="selected.card.link" :link="selected.card.link" />
      </div>
      <div v-if="selected.key === 'cases'" id="case-studies">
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
          v-if="selected.blocks.length"
          :blocks="selected.blocks"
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

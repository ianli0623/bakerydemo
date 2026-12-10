<script setup lang="ts">
import type { BakeryStreamBlock } from '#shared/types/bakery';
import ContentLink from '~/components/blocks/ContentLink.vue';
import {
  getCertificationPresentation,
  getCertificationTabKey,
} from '~/utils/certification-tabs';

const props = defineProps<{
  blocks: BakeryStreamBlock[];
  reservedAnchors: string[];
}>();
const route = useRoute();
const { t } = useI18n();
const view = computed(() => getCertificationPresentation(props.blocks));
const activeKey = ref(
  getCertificationTabKey(route.query.tab, '', view.value?.tabs || []),
);
const selected = computed(() =>
  view.value?.tabs.find((item) => item.key === activeKey.value),
);
const hasTableHeading = computed(() =>
  selected.value?.blocks.some(
    (block) =>
      block.type === 'organization_table' && block.value.heading.trim(),
  ),
);
const reserved = computed(() => [...props.reservedAnchors, 'certified-list']);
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
</script>

<template>
  <div v-if="view && selected" class="certification-content certification-tabs">
    <StreamField
      v-if="view.before.length"
      :blocks="view.before"
      page-slug="certification"
      :reserved-anchors="reserved"
    />
    <div
      :id="
        selected.key === 'vendors'
          ? 'certified-list'
          : `certification-panel-${selected.key}`
      "
      class="resource-tabs__panel"
    >
      <h2 v-if="!hasTableHeading" class="section-title">
        {{ t(`organizations.sectionTitles.${selected.key}`) }}
      </h2>
      <ComplianceRegistry v-if="selected.key === 'vendors'" deferred />
      <div v-else class="resource-tabs__intro">
        <p>{{ selected.card.summary }}</p>
        <ContentLink v-if="selected.card.link" :link="selected.card.link" />
      </div>
      <StreamField
        v-if="selected.blocks.length"
        :blocks="selected.blocks"
        page-slug="certification"
        :reserved-anchors="reserved"
      />
      <p
        v-else-if="selected.key !== 'vendors'"
        class="state-panel"
        role="status"
      >
        {{ t('organizations.empty') }}
      </p>
    </div>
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

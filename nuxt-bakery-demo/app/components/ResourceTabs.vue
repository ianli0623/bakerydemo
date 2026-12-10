<script setup lang="ts">
import type { BakeryStreamBlock } from '#shared/types/bakery';
import ContentLink from '~/components/blocks/ContentLink.vue';
import { getResourceTabKey, getResourceTabs } from '~/utils/resource-tabs';

const props = defineProps<{ blocks: BakeryStreamBlock[] }>();
const route = useRoute();
const { t } = useI18n();
const root = ref<HTMLElement | null>(null);
const tabs = computed(() => getResourceTabs(props.blocks));
// Hashes are absent during SSR; apply legacy anchors after hydration.
const activeKey = ref(getResourceTabKey(route.query.tab, '', tabs.value));
const selected = computed(() =>
  tabs.value.find((item) => item.key === activeKey.value),
);
async function syncSelection() {
  activeKey.value = getResourceTabKey(route.query.tab, route.hash, tabs.value);
  // On a hard load the hash is unavailable to SSR, so the process may not
  // exist when the router first tries to scroll to it.
  if (route.hash === '#vendor-process') {
    await nextTick();
    root.value?.querySelector<HTMLElement>('#vendor-process')?.scrollIntoView({
      block: 'start',
      behavior: 'instant',
    });
  }
}
watch([tabs, () => route.query.tab, () => route.hash], syncSelection, {
  flush: 'post',
});
onMounted(syncSelection);
</script>

<template>
  <div v-if="selected" ref="root" class="resource-content">
    <div :id="`resource-panel-${selected.key}`" class="resource-tabs__panel">
      <template v-if="selected.key === 'faq'">
        <span
          id="faq-schedule"
          class="faq-category-anchor"
          aria-hidden="true"
        />
        <span
          id="faq-participation"
          class="faq-category-anchor"
          aria-hidden="true"
        />
      </template>
      <h2 class="section-title">
        {{ t(`resources.sectionTitles.${selected.key}`) }}
      </h2>
      <div class="resource-tabs__intro">
        <p>{{ selected.card.summary }}</p>
        <ContentLink
          v-if="
            selected.card.link &&
            selected.key !== 'technical' &&
            (selected.key !== 'faq' || !selected.blocks.length)
          "
          :link="selected.card.link"
        />
      </div>
      <StreamField
        v-if="selected.blocks.length"
        :blocks="selected.blocks"
        page-slug="resources"
        :reserved-anchors="['resources']"
      />
      <p
        v-if="
          selected.key === 'technical' &&
          !selected.blocks.some((block) => block.type === 'process_steps')
        "
        class="state-panel"
        role="status"
      >
        {{ t('resources.processUnavailable') }}
      </p>
    </div>
  </div>
  <StreamField
    v-else
    :blocks="blocks"
    page-slug="resources"
    :reserved-anchors="['resources']"
  />
</template>

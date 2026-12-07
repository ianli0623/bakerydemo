<script setup lang="ts">
import type { BakeryStreamBlock } from '#shared/types/bakery';
import ContentLink from '~/components/blocks/ContentLink.vue';
import {
  getNextResourceTabIndex,
  getResourceTabKey,
  getResourceTabs,
  type ResourceTabKey,
} from '~/utils/resource-tabs';

const props = defineProps<{
  blocks: BakeryStreamBlock[];
  processBlocks: BakeryStreamBlock[];
  processStatus: 'idle' | 'pending' | 'success' | 'error';
}>();
const emit = defineEmits<{ retry: [] }>();
const route = useRoute();
const router = useRouter();
const { t } = useI18n();
const root = ref<HTMLElement | null>(null);
const tabs = computed(() => getResourceTabs(props.blocks, props.processBlocks));
// The browser hash is not sent to SSR; apply it after hydration.
const activeKey = ref(getResourceTabKey(route.query.tab, '', tabs.value));
const syncSelection = () => {
  activeKey.value = getResourceTabKey(route.query.tab, route.hash, tabs.value);
};
watch([tabs, () => route.query.tab, () => route.hash], syncSelection, {
  flush: 'post',
});
onMounted(syncSelection);

async function selectTab(key: ResourceTabKey, focus = false) {
  activeKey.value = key;
  if (focus) {
    await nextTick();
    root.value
      ?.querySelector<HTMLButtonElement>(`#resource-tab-${key}`)
      ?.focus({ preventScroll: true });
  }
  await router.replace({
    path: route.path,
    query: { ...route.query, tab: key },
    hash: '',
  });
}

function onKeydown(event: KeyboardEvent, index: number) {
  const next = getNextResourceTabIndex(index, tabs.value.length, event.key);
  if (next === null) return;
  event.preventDefault();
  void selectTab(tabs.value[next]!.key, true);
}
</script>

<template>
  <div v-if="tabs.length" ref="root" class="resource-tabs">
    <div
      class="resource-tabs__list"
      role="tablist"
      :aria-label="t('resources.tabsLabel')"
      aria-orientation="horizontal"
    >
      <button
        v-for="(tab, index) in tabs"
        :id="`resource-tab-${tab.key}`"
        :key="tab.key"
        class="resource-tabs__tab"
        type="button"
        role="tab"
        :aria-selected="activeKey === tab.key"
        :aria-controls="`resource-panel-${tab.key}`"
        :tabindex="activeKey === tab.key ? 0 : -1"
        @click="selectTab(tab.key)"
        @keydown="onKeydown($event, index)"
      >
        <span>{{ tab.card.title }}</span>
      </button>
    </div>

    <section
      v-for="tab in tabs"
      :id="`resource-panel-${tab.key}`"
      :key="tab.key"
      class="resource-tabs__panel"
      role="tabpanel"
      :aria-labelledby="`resource-tab-${tab.key}`"
      :hidden="activeKey !== tab.key"
      tabindex="0"
    >
      <div class="resource-tabs__intro">
        <p>{{ tab.card.summary }}</p>
        <ContentLink
          v-if="
            tab.card.link &&
            tab.key !== 'technical' &&
            (tab.key !== 'faq' || !tab.blocks.length)
          "
          :link="tab.card.link"
        />
      </div>
      <div
        v-if="
          tab.key === 'technical' &&
          !tab.blocks.length &&
          (processStatus === 'idle' || processStatus === 'pending')
        "
        class="state-panel"
        role="status"
      >
        {{ t('resources.processLoading') }}
      </div>
      <div
        v-else-if="
          tab.key === 'technical' &&
          !tab.blocks.length &&
          processStatus === 'error'
        "
        class="state-panel state-error"
        role="alert"
      >
        <p>{{ t('resources.processLoadError') }}</p>
        <button
          class="button button-secondary"
          type="button"
          @click="emit('retry')"
        >
          {{ t('status.retry') }}
        </button>
      </div>
      <p
        v-else-if="tab.key === 'technical' && !tab.blocks.length"
        class="state-panel"
        role="status"
      >
        {{ t('resources.processUnavailable') }}
      </p>
      <StreamField
        v-else-if="tab.blocks.length"
        :blocks="tab.blocks"
        page-slug="resources"
        :reserved-anchors="['resources']"
      />
    </section>
  </div>
  <StreamField
    v-else
    :blocks="blocks"
    page-slug="resources"
    :reserved-anchors="['resources']"
  />
</template>

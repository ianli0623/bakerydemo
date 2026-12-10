<script setup lang="ts">
import type { BakeryCardGridBlock, BakeryNewsList } from '#shared/types/bakery';
import { getNewsPage } from '~/utils/news';
import { toMessageList } from '~/utils/message-lists';

const props = defineProps<{ block: BakeryCardGridBlock }>();
const { locale, t } = useI18n();
const route = useRoute();
const fallbackId = useId();
const blockId = computed(() => props.block.id || fallbackId);
const sectionId = computed(() => `message-list-${blockId.value}`);
const headingId = computed(() => `${sectionId.value}-heading`);
const pageQueryKey = computed(() => `messages_${blockId.value}_page`);
const requestedPage = computed(() =>
  getNewsPage(route.query[pageQueryKey.value]),
);
const localNews = computed(() =>
  toMessageList(blockId.value, props.block.value.cards, requestedPage.value),
);
// Existing bilingual publishing remains opt-in; ordinary blocks never call this API.
const websiteSource =
  props.block.value.content_source === 'site_news'
    ? await useFetch<BakeryNewsList>('/api/bakery/news', {
        query: computed(() => ({
          locale: locale.value,
          page: String(requestedPage.value),
        })),
      })
    : null;
const news = computed(() =>
  websiteSource?.data.value?.source === 'unified'
    ? websiteSource.data.value
    : localNews.value,
);
</script>

<template>
  <section
    :id="sectionId"
    class="content-section home-news home-news-below"
    :aria-labelledby="headingId"
  >
    <p v-if="block.value.eyebrow" class="section-eyebrow">
      {{ block.value.eyebrow }}
    </p>
    <div
      v-if="websiteSource?.error.value"
      class="state-panel state-error"
      role="alert"
    >
      <div>
        <h2 :id="headingId" class="section-title">{{ block.value.heading }}</h2>
        <p>{{ t('news.loadError') }}</p>
      </div>
      <button
        class="button button-secondary"
        type="button"
        @click="websiteSource?.refresh()"
      >
        {{ t('status.retry') }}
      </button>
    </div>
    <NewsList
      v-else
      :news="news"
      :title="block.value.heading"
      :introduction="block.value.introduction"
      :heading-id="headingId"
      :page-query-key="pageQueryKey"
    />
  </section>
</template>

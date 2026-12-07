<script setup lang="ts">
import type { BakeryNewsList } from '#shared/types/bakery';
import { getNewsPagination, toNewsRows } from '~/utils/news';

const props = defineProps<{ news: BakeryNewsList }>();
const { t } = useI18n();
const route = useRoute();
const heading = ref<HTMLHeadingElement | null>(null);
watch(
  () => props.news.page,
  () => heading.value?.focus({ preventScroll: true }),
  { flush: 'post' },
);
const rows = computed(() => toNewsRows(props.news.items));
const pages = computed(() =>
  getNewsPagination(props.news.page, props.news.total_pages),
);
function pageLink(page: number) {
  return {
    path: route.path,
    query: { ...route.query, news_page: page === 1 ? undefined : String(page) },
    hash: '#latest-news-heading',
  };
}
</script>

<template>
  <div class="news-list">
    <h2
      id="latest-news-heading"
      ref="heading"
      class="section-title"
      tabindex="-1"
    >
      {{ t('news.title') }}
    </h2>
    <p v-if="!rows.length" class="news-list__empty">{{ t('news.empty') }}</p>
    <ul v-else class="news-list__items">
      <li v-for="item in rows" :key="item.id" class="news-list__row">
        <div class="news-list__content">
          <h3 class="news-list__title">
            <NuxtLink
              v-if="item.presentation.kind === 'internal'"
              :to="item.presentation.to"
              >{{ item.title }}</NuxtLink
            >
            <a
              v-else-if="item.presentation.kind === 'external'"
              :href="item.presentation.href"
              :target="item.presentation.newTab ? '_blank' : undefined"
              rel="noopener noreferrer"
            >
              {{ item.title
              }}<span v-if="item.presentation.newTab" class="visually-hidden">{{
                t('news.newTab')
              }}</span>
            </a>
            <span v-else>{{ item.title }}</span>
          </h3>
          <span v-if="item.category" class="news-list__category">{{
            item.category
          }}</span>
        </div>
        <time v-if="item.date" class="news-list__date" :datetime="item.date">{{
          item.date
        }}</time>
      </li>
    </ul>
    <p v-if="news.total_pages > 1" class="news-list__summary" role="status">
      {{
        t('news.summary', {
          total: news.total_count,
          page: news.page,
          pages: news.total_pages,
        })
      }}
    </p>
    <nav
      v-if="news.total_pages > 1"
      class="news-pagination"
      :aria-label="t('news.pagination')"
    >
      <NuxtLink v-if="news.page > 1" :to="pageLink(news.page - 1)">{{
        t('news.previous')
      }}</NuxtLink>
      <span v-else class="news-pagination__disabled" aria-disabled="true">{{
        t('news.previous')
      }}</span>
      <template v-for="(page, index) in pages" :key="index">
        <span v-if="page === null" aria-hidden="true">…</span>
        <NuxtLink
          v-else
          :to="pageLink(page)"
          :aria-label="t('news.goToPage', { page })"
          :aria-current="page === news.page ? 'page' : undefined"
          >{{ page }}</NuxtLink
        >
      </template>
      <NuxtLink
        v-if="news.page < news.total_pages"
        :to="pageLink(news.page + 1)"
        >{{ t('news.next') }}</NuxtLink
      >
      <span v-else class="news-pagination__disabled" aria-disabled="true">{{
        t('news.next')
      }}</span>
    </nav>
  </div>
</template>

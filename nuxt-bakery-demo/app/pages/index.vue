<script setup lang="ts">
import type {
  BakeryHomeViewModel,
  BakeryNewsList,
  BakerySiteSettings,
} from '#shared/types/bakery';
import { normalizeBakeryLocale } from '#shared/utils/locale';
import { getNewsPage } from '~/utils/news';
import {
  getLocalizedSeoLinks,
  getPageSeoPresentation,
} from '#shared/utils/localized-seo';
import { partitionHomeBlocks } from '~/utils/site-presentation';
import { toHomeSlides } from '~/utils/home-carousel';

const { locale, t } = useI18n();
const localeQuery = computed(() => ({ locale: locale.value }));
const route = useRoute();
const newsQuery = computed(() => ({
  locale: locale.value,
  page: String(getNewsPage(route.query.news_page)),
}));
const {
  data: news,
  error: newsError,
  refresh: refreshNews,
} = await useFetch<BakeryNewsList>('/api/bakery/news', { query: newsQuery });
const {
  data: home,
  status,
  error,
  refresh,
} = await useFetch<BakeryHomeViewModel>('/api/bakery/home', {
  query: localeQuery,
});
const { data: settings } = await useFetch<BakerySiteSettings>(
  '/api/bakery/site-settings',
  {
    query: localeQuery,
  },
);

const homePresentation = computed(() =>
  partitionHomeBlocks(home.value?.body ?? []),
);
const heroSlides = computed(() => toHomeSlides(home.value?.hero_slides));

const errorMessage = computed(() =>
  error.value?.statusCode === 500
    ? t('status.configurationError')
    : t('status.cmsUnavailable'),
);

const seoPresentation = computed(() =>
  getPageSeoPresentation(
    {
      title: home.value?.title || settings.value?.site_name || 'SEMI E187',
      seoTitle: home.value?.meta.seo_title || '',
      searchDescription: home.value?.meta.search_description || '',
      introduction: home.value?.hero_text || '',
    },
    settings.value?.title_suffix || '',
  ),
);
const requestOrigin = useRequestURL().origin;
const seoLinks = computed(() =>
  getLocalizedSeoLinks(requestOrigin, normalizeBakeryLocale(locale.value)),
);

useSeoMeta({
  title: () => seoPresentation.value.title,
  description: () => seoPresentation.value.description,
});
useHead(() => ({
  link: [
    { rel: 'canonical', href: seoLinks.value.canonical },
    ...seoLinks.value.alternatives.map((alternative) => ({
      rel: 'alternate' as const,
      type: 'text/html',
      hreflang: alternative.hreflang,
      href: alternative.href,
    })),
  ],
}));
</script>

<template>
  <main id="main-content" class="page-container home-page">
    <div
      v-if="status === 'pending'"
      class="home-loading"
      :aria-label="t('status.homeLoading')"
    >
      <div class="skeleton skeleton-hero" />
      <div class="skeleton skeleton-line skeleton-line-short" />
      <div class="skeleton skeleton-line" />
    </div>

    <div v-else-if="error" class="state-panel state-error" role="alert">
      <div>
        <strong>{{ t('status.homeLoadError') }}</strong>
        <p>{{ errorMessage }}</p>
      </div>
      <button class="button button-secondary" type="button" @click="refresh()">
        {{ t('status.retry') }}
      </button>
    </div>

    <div v-else-if="!home" class="state-panel">
      <div>
        <strong>{{ t('status.homeMissingTitle') }}</strong>
        <p>{{ t('status.homeMissing') }}</p>
      </div>
    </div>

    <template v-else>
      <section class="home-showcase" aria-labelledby="home-title">
        <h1 id="home-title" :class="{ 'visually-hidden': heroSlides.length }">
          {{ home.title }}
        </h1>
        <HomeCarousel :slides="heroSlides" />
      </section>

      <section class="home-news home-news-below" :aria-label="t('news.title')">
        <div v-if="newsError" class="state-panel state-error" role="alert">
          <div>
            <h2 class="section-title">{{ t('news.title') }}</h2>
            <p>{{ t('news.loadError') }}</p>
          </div>
          <button
            class="button button-secondary"
            type="button"
            @click="refreshNews()"
          >
            {{ t('status.retry') }}
          </button>
        </div>
        <NewsList v-else-if="news" :news="news" />
      </section>

      <div v-if="homePresentation.remainingBlocks.length" class="home-body">
        <StreamField :blocks="homePresentation.remainingBlocks" />
      </div>
    </template>
  </main>
</template>

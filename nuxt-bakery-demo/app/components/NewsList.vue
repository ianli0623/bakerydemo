<script setup lang="ts">
import type { BakeryNewsItem, BakeryNewsList } from '#shared/types/bakery';
import {
  getNewsPagination,
  getVisibleNewsSummary,
  toNewsRows,
} from '~/utils/news';

const props = defineProps<{
  news: BakeryNewsList;
  title?: string;
  introduction?: string;
  headingId?: string;
  pageQueryKey?: string;
}>();
const { t } = useI18n();
const route = useRoute();
const heading = ref<HTMLHeadingElement | null>(null);
type NewsId = BakeryNewsItem['id'];
const summaryPrefix = useId();
const resolvedHeadingId = computed(
  () => props.headingId || `${summaryPrefix}-news-heading`,
);
const hoveredSummary = ref<NewsId | null>(null);
const focusedSummary = ref<NewsId | null>(null);
const expandedSummary = ref<NewsId | null>(null);
const dismissedSummary = ref<NewsId | null>(null);
const summaryPointerActive = ref(true);
const tooltipPosition = ref({ left: '0px', top: '0px' });
const visibleSummaryId = computed(() =>
  getVisibleNewsSummary({
    hovered: hoveredSummary.value,
    focused: focusedSummary.value,
    expanded: expandedSummary.value,
    dismissed: dismissedSummary.value,
    pointerActive: summaryPointerActive.value,
  }),
);

function summaryId(id: NewsId) {
  return `${summaryPrefix}-news-summary-${encodeURIComponent(String(id))}`;
}
function titleId(id: NewsId) {
  return `${summaryPrefix}-news-title-${encodeURIComponent(String(id))}`;
}
function summaryVisible(id: NewsId) {
  return visibleSummaryId.value === id;
}
function enterSummary(item: BakeryNewsItem, event: PointerEvent) {
  if (!item.summary?.trim() || event.pointerType === 'touch') return;
  hoveredSummary.value = item.id;
  dismissedSummary.value = null;
}
function focusSummary(item: BakeryNewsItem) {
  if (!item.summary?.trim()) return;
  focusedSummary.value = item.id;
  summaryPointerActive.value = false;
  dismissedSummary.value = null;
}
function preferPointerSummary(event: PointerEvent) {
  if (event.pointerType === 'touch' || !(event.movementX || event.movementY))
    return;
  summaryPointerActive.value = true;
}
function positionSummary() {
  const id = visibleSummaryId.value;
  if (id === null) return;
  const trigger = document.getElementById(titleId(id));
  const tooltip = document.getElementById(summaryId(id));
  if (!trigger || !tooltip) return;
  const anchor = (
    trigger.closest('.news-list__heading') ?? trigger
  ).getBoundingClientRect();
  const box = tooltip.getBoundingClientRect();
  const margin = 8;
  const left = Math.max(
    margin,
    Math.min(
      anchor.left,
      document.documentElement.clientWidth - box.width - margin,
    ),
  );
  const top =
    anchor.bottom + box.height <= document.documentElement.clientHeight - margin
      ? anchor.bottom
      : Math.max(margin, anchor.top - box.height);
  tooltipPosition.value = { left: `${left}px`, top: `${top}px` };
}
watch(
  visibleSummaryId,
  async () => {
    await nextTick();
    positionSummary();
  },
  { flush: 'post' },
);
function leaveSummary(id: NewsId, event: FocusEvent) {
  const row = event.currentTarget as HTMLElement;
  if (event.relatedTarget instanceof Node && row.contains(event.relatedTarget))
    return;
  if (focusedSummary.value === id) focusedSummary.value = null;
  if (expandedSummary.value === id) expandedSummary.value = null;
}
function toggleSummary(id: NewsId) {
  if (summaryVisible(id)) {
    dismissedSummary.value = id;
    expandedSummary.value = null;
  } else {
    dismissedSummary.value = null;
    expandedSummary.value = id;
  }
}
function dismissSummaries(event: KeyboardEvent) {
  if (
    event.key !== 'Escape' ||
    ![hoveredSummary.value, focusedSummary.value, expandedSummary.value].some(
      (id) => id !== null && summaryVisible(id),
    )
  )
    return;
  hoveredSummary.value = null;
  focusedSummary.value = null;
  expandedSummary.value = null;
  dismissedSummary.value = null;
  event.preventDefault();
}
onMounted(() => {
  window.addEventListener('keydown', dismissSummaries);
  window.addEventListener('pointermove', preferPointerSummary, {
    passive: true,
  });
  window.addEventListener('resize', positionSummary);
  window.addEventListener('scroll', positionSummary, true);
});
onBeforeUnmount(() => {
  window.removeEventListener('keydown', dismissSummaries);
  window.removeEventListener('pointermove', preferPointerSummary);
  window.removeEventListener('resize', positionSummary);
  window.removeEventListener('scroll', positionSummary, true);
});
watch(
  () => props.news,
  () => {
    hoveredSummary.value = null;
    focusedSummary.value = null;
    expandedSummary.value = null;
    dismissedSummary.value = null;
  },
);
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
    query: {
      ...route.query,
      [props.pageQueryKey || 'news_page']:
        page === 1 ? undefined : String(page),
    },
    hash: `#${resolvedHeadingId.value}`,
  };
}
</script>

<template>
  <div class="news-list">
    <h2
      :id="resolvedHeadingId"
      ref="heading"
      class="section-title"
      tabindex="-1"
    >
      {{ title ?? t('news.title') }}
    </h2>
    <p v-if="introduction" class="section-introduction">{{ introduction }}</p>
    <p v-if="!rows.length" class="news-list__empty">{{ t('news.empty') }}</p>
    <ul v-else class="news-list__items">
      <li
        v-for="item in rows"
        :key="item.id"
        class="news-list__row"
        @focusout="leaveSummary(item.id, $event)"
      >
        <div class="news-list__content">
          <div
            class="news-list__heading"
            @pointerenter="enterSummary(item, $event)"
            @pointerleave="hoveredSummary = null"
          >
            <h3
              :id="titleId(item.id)"
              class="news-list__title"
              @focusin="focusSummary(item)"
            >
              <NuxtLink
                v-if="item.presentation.kind === 'internal'"
                :to="item.presentation.to"
                :aria-describedby="
                  item.summary?.trim() && summaryVisible(item.id)
                    ? summaryId(item.id)
                    : undefined
                "
                >{{ item.title }}</NuxtLink
              >
              <a
                v-else-if="item.presentation.kind === 'external'"
                :href="item.presentation.href"
                :target="item.presentation.newTab ? '_blank' : undefined"
                rel="noopener noreferrer"
                :aria-describedby="
                  item.summary?.trim() && summaryVisible(item.id)
                    ? summaryId(item.id)
                    : undefined
                "
              >
                {{ item.title
                }}<span
                  v-if="item.presentation.newTab"
                  class="visually-hidden"
                  >{{ t('news.newTab') }}</span
                >
              </a>
              <span
                v-else
                :tabindex="item.summary?.trim() ? 0 : undefined"
                :aria-describedby="
                  item.summary?.trim() && summaryVisible(item.id)
                    ? summaryId(item.id)
                    : undefined
                "
                >{{ item.title }}</span
              >
            </h3>
            <button
              v-if="item.summary?.trim()"
              type="button"
              class="news-list__summary-toggle"
              :aria-expanded="summaryVisible(item.id)"
              :aria-controls="summaryId(item.id)"
              :aria-describedby="titleId(item.id)"
              @click="toggleSummary(item.id)"
            >
              {{
                summaryVisible(item.id)
                  ? t('news.hideExcerpt')
                  : t('news.showExcerpt')
              }}
            </button>
            <p
              v-if="item.summary?.trim()"
              v-show="summaryVisible(item.id)"
              :id="summaryId(item.id)"
              role="tooltip"
              class="news-list__tooltip"
              :style="tooltipPosition"
            >
              {{ item.summary }}
            </p>
          </div>
          <span v-if="item.category" class="news-list__category">{{
            item.category
          }}</span>
        </div>
        <time v-if="item.date" class="news-list__date" :datetime="item.date">{{
          item.date
        }}</time>
        <span v-else-if="item.date_label" class="news-list__date">{{
          item.date_label
        }}</span>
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
      :aria-label="`${title ?? t('news.title')}：${t('news.pagination')}`"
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

<script setup lang="ts">
import type { BakeryFaqGroupsBlock } from '#shared/types/bakery';
import { getNextResourceTabIndex } from '~/utils/resource-tabs';

const props = defineProps<{
  blockId: string;
  value: BakeryFaqGroupsBlock['value'];
}>();
const { t } = useI18n();
const activeCategory = ref(0);
const root = ref<HTMLElement | null>(null);
const prefix = computed(() => `faq-${props.blockId}`);
watch(
  () => props.value,
  () => {
    activeCategory.value = 0;
  },
);

async function onCategoryKeydown(event: KeyboardEvent, index: number) {
  const next = getNextResourceTabIndex(
    index,
    props.value.categories.length,
    event.key,
  );
  if (next === null) return;
  event.preventDefault();
  activeCategory.value = next;
  await nextTick();
  root.value
    ?.querySelectorAll<HTMLButtonElement>('[role="tab"]')
    [next]?.focus({ preventScroll: true });
}
</script>

<template>
  <section
    v-if="value.categories.length"
    ref="root"
    class="faq-groups"
    :aria-labelledby="`${prefix}-heading`"
  >
    <h2 :id="`${prefix}-heading`">{{ value.heading }}</h2>
    <p :id="`${prefix}-label`" class="faq-groups__label">
      {{ t('resources.faqCategoriesLabel') }}
    </p>
    <div
      class="faq-groups__categories"
      role="tablist"
      :aria-labelledby="`${prefix}-label`"
      aria-orientation="horizontal"
    >
      <button
        v-for="(category, index) in value.categories"
        :id="`${prefix}-tab-${index}`"
        :key="index"
        type="button"
        role="tab"
        :aria-selected="activeCategory === index"
        :aria-controls="`${prefix}-panel-${index}`"
        :tabindex="activeCategory === index ? 0 : -1"
        @click="activeCategory = index"
        @keydown="onCategoryKeydown($event, index)"
      >
        {{ category.title }}
      </button>
    </div>
    <section
      v-for="(category, index) in value.categories"
      :id="`${prefix}-panel-${index}`"
      :key="index"
      class="faq-groups__panel"
      role="tabpanel"
      :aria-labelledby="`${prefix}-tab-${index}`"
      :hidden="activeCategory !== index"
      tabindex="0"
    >
      <details
        v-for="(item, questionIndex) in category.items"
        :key="questionIndex"
        class="faq-groups__item"
        :open="questionIndex === 0"
      >
        <summary>
          <span class="faq-groups__indicator" aria-hidden="true" />
          <h3>
            <span>{{ questionIndex + 1 }}. </span>{{ item.question }}
          </h3>
        </summary>
        <div class="faq-groups__answer">
          <!-- Answers are published Wagtail editor-managed rich text. -->
          <div class="rich-text" v-html="item.answer" />
          <p v-if="item.source" class="faq-groups__source">{{ item.source }}</p>
        </div>
      </details>
    </section>
  </section>
</template>

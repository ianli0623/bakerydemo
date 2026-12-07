<script setup lang="ts">
import { HomeCarouselController, type HomeSlide } from '~/utils/home-carousel';

const props = defineProps<{ slides: HomeSlide[] }>();
const { t } = useI18n();
const state = reactive(new HomeCarouselController(props.slides.length));
const activeSlide = computed(() => props.slides[state.activeIndex]);
const slideId = useId();

watch(
  () => props.slides,
  (slides) => state.reset(slides.length),
);
</script>

<template>
  <section
    v-if="activeSlide"
    class="home-carousel"
    :aria-label="t('carousel.label')"
    :aria-roledescription="
      state.canRotate ? t('carousel.description') : undefined
    "
  >
    <div
      :id="slideId"
      class="home-carousel-slide"
      role="group"
      :aria-roledescription="state.canRotate ? t('carousel.slide') : undefined"
      :aria-label="
        state.canRotate
          ? t('carousel.position', {
              current: state.activeIndex + 1,
              total: slides.length,
            })
          : undefined
      "
    >
      <img
        :key="activeSlide.id"
        :src="activeSlide.src"
        :alt="activeSlide.alt"
        :width="activeSlide.width"
        :height="activeSlide.height"
        decoding="async"
        fetchpriority="high"
      />
    </div>
    <template v-if="state.canRotate">
      <button
        class="carousel-arrow carousel-arrow--previous"
        type="button"
        :aria-label="t('carousel.previous')"
        :title="t('carousel.previous')"
        :aria-controls="slideId"
        @click="state.previous()"
      >
        <span class="carousel-arrow__icon" aria-hidden="true">
          <svg viewBox="0 0 24 24" focusable="false">
            <path d="m14 6-6 6 6 6" />
          </svg>
        </span>
      </button>
      <button
        class="carousel-arrow carousel-arrow--next"
        type="button"
        :aria-label="t('carousel.next')"
        :title="t('carousel.next')"
        :aria-controls="slideId"
        @click="state.next()"
      >
        <span class="carousel-arrow__icon" aria-hidden="true">
          <svg viewBox="0 0 24 24" focusable="false">
            <path d="m10 6 6 6-6 6" />
          </svg>
        </span>
      </button>
      <span
        class="home-carousel-status visually-hidden"
        role="status"
        aria-live="polite"
        aria-atomic="true"
      >
        {{
          t('carousel.position', {
            current: state.activeIndex + 1,
            total: slides.length,
          })
        }}
      </span>
    </template>
  </section>
</template>

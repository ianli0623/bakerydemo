<script setup lang="ts">
import { HomeCarouselController, type HomeSlide } from '~/utils/home-carousel';

const props = defineProps<{ slides: HomeSlide[] }>();
const { t } = useI18n();
const state = reactive(new HomeCarouselController(props.slides.length));
const activeSlide = computed(() => props.slides[state.activeIndex]);
let timer: ReturnType<typeof setInterval> | undefined;
let motionQuery: MediaQueryList | undefined;

function clearTimer() {
  if (timer !== undefined) clearInterval(timer);
  timer = undefined;
}

function stopForHiddenPage() {
  if (document.hidden) state.pause();
}

function stopForMotionPreference(event: MediaQueryListEvent) {
  if (event.matches) state.pause();
}

watch(
  () => props.slides,
  (slides) => state.reset(slides.length),
);
watch(
  () => state.playing,
  (playing) => {
    clearTimer();
    if (playing) timer = setInterval(() => state.tick(), 8000);
  },
);

onMounted(() => {
  motionQuery = window.matchMedia('(prefers-reduced-motion: reduce)');
  motionQuery.addEventListener('change', stopForMotionPreference);
  document.addEventListener('visibilitychange', stopForHiddenPage);
});

onBeforeUnmount(() => {
  clearTimer();
  motionQuery?.removeEventListener('change', stopForMotionPreference);
  document.removeEventListener('visibilitychange', stopForHiddenPage);
});
</script>

<template>
  <section
    v-if="activeSlide"
    class="home-carousel"
    :aria-label="t('carousel.label')"
    :aria-roledescription="
      state.canRotate ? t('carousel.description') : undefined
    "
    @focusin="state.pause()"
    @mouseenter="state.pause()"
  >
    <div v-if="state.canRotate" class="home-carousel-controls">
      <button
        class="carousel-button carousel-play"
        type="button"
        @click="state.playing ? state.pause() : state.start()"
      >
        {{ state.playing ? t('carousel.pause') : t('carousel.play') }}
      </button>
      <button class="carousel-button" type="button" @click="state.previous()">
        {{ t('carousel.previous') }}
      </button>
      <span
        class="home-carousel-status"
        :aria-live="state.playing ? 'off' : 'polite'"
        aria-atomic="true"
      >
        {{
          t('carousel.position', {
            current: state.activeIndex + 1,
            total: slides.length,
          })
        }}
      </span>
      <button class="carousel-button" type="button" @click="state.next()">
        {{ t('carousel.next') }}
      </button>
    </div>
    <div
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
  </section>
</template>

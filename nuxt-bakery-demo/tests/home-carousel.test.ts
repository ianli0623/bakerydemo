import assert from 'node:assert/strict';
import test from 'node:test';
import {
  HomeCarouselController,
  toHomeSlides,
} from '../app/utils/home-carousel.ts';

const slide = (id: string, alt = 'SEMI E187 Certification Scheme') => ({
  id,
  type: 'slide' as const,
  value: {
    alt_text: alt,
    image: {
      id: 1,
      title: 'Banner',
      meta: {
        download_url: '/media/banner.png',
        rendition: {
          url: '/media/banner.png',
          full_url: 'http://localhost:8001/media/banner.png',
          width: 2100,
          height: 749,
          alt: 'File title',
        },
      },
    },
  },
});

test('slides retain editorial order, complete proportions and explicit alt text', () => {
  const result = toHomeSlides([
    slide('second', '  Second banner  '),
    slide('first'),
  ]);
  assert.deepEqual(
    result.map((item) => item.id),
    ['second', 'first'],
  );
  assert.equal(result[0].alt, 'Second banner');
  assert.equal(result[0].src, 'http://localhost:8001/media/banner.png');
  assert.equal(result[0].width, 2100);
  assert.equal(result[0].height, 749);
});

test('absent, deleted, inaccessible and malformed slide images are omitted', () => {
  assert.deepEqual(toHomeSlides(undefined), []);
  assert.deepEqual(toHomeSlides(null), []);
  assert.deepEqual(
    toHomeSlides([
      { ...slide('deleted'), value: { image: null, alt_text: 'Gone' } },
    ]),
    [],
  );
  assert.deepEqual(toHomeSlides([slide('blank', '   ')]), []);
  const unsafe = slide('unsafe');
  unsafe.value.image.meta.rendition.full_url = 'javascript:alert(1)';
  assert.deepEqual(toHomeSlides([unsafe]), []);
  unsafe.value.image.meta.rendition.full_url = '//untrusted.example/banner.png';
  assert.deepEqual(toHomeSlides([unsafe]), []);
  const invalid = slide('invalid');
  invalid.value.image.meta.rendition.width = 0;
  assert.deepEqual(toHomeSlides([invalid]), []);
});

test('root-relative media is supported when no absolute rendition is available', () => {
  const relative = slide('relative');
  relative.value.image.meta.rendition.full_url = '';
  assert.equal(toHomeSlides([relative])[0].src, '/media/banner.png');
});

test('zero and one slide stay still without rotation controls', () => {
  for (const count of [0, 1]) {
    const state = new HomeCarouselController(count);
    state.start();
    state.next();
    state.previous();
    state.tick();
    assert.equal(state.canRotate, false);
    assert.equal(state.playing, false);
    assert.equal(state.activeIndex, 0);
  }
});

test('manual changes wrap in either direction and stop automatic playback', () => {
  const state = new HomeCarouselController(3);
  assert.equal(state.playing, false);
  state.previous();
  assert.equal(state.activeIndex, 2);
  state.start();
  state.next();
  assert.equal(state.activeIndex, 0);
  assert.equal(state.playing, false);
});

test('automatic advancement runs only after explicit play and stays stopped after pause', () => {
  const state = new HomeCarouselController(2);
  state.tick();
  assert.equal(state.activeIndex, 0);
  state.start();
  state.tick();
  assert.equal(state.activeIndex, 1);
  state.tick();
  assert.equal(state.activeIndex, 0);
  state.pause();
  state.tick();
  assert.equal(state.activeIndex, 0);
  assert.equal(state.playing, false);
});

test('changing or reordering the configured slides resets rotation safely', () => {
  const state = new HomeCarouselController(3);
  state.previous();
  state.start();
  state.reset(1);
  assert.equal(state.activeIndex, 0);
  assert.equal(state.playing, false);
  assert.equal(state.canRotate, false);
  state.reset(3);
  assert.equal(state.playing, false);
});

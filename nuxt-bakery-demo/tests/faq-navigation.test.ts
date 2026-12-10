import assert from 'node:assert/strict';
import test from 'node:test';
import * as faq from '../app/utils/faq-navigation.ts';
import { getResourceTabKey } from '../app/utils/resource-tabs.ts';
import { isNavigationChildActive } from '../app/utils/site-presentation.ts';

test('FAQ anchors resolve the intended category across languages and reordering', () => {
  const select = Reflect.get(faq, 'getFaqCategoryIndex');
  assert.equal(typeof select, 'function');
  assert.equal(
    select('#faq-schedule', [
      { title: '制度參與' },
      { title: '綜合問題' },
      { title: '驗證時程' },
    ]),
    2,
  );
  assert.equal(
    select('#faq-participation', [
      { title: '制度參與' },
      { title: '驗證時程' },
    ]),
    0,
  );
  assert.equal(
    select('#faq-schedule', [
      { title: 'Scheme Participation' },
      { title: '  Certification  Schedule  ' },
    ]),
    1,
  );
  assert.equal(
    select('#faq-participation', [
      { title: 'General Questions' },
      { title: 'SCHEME PARTICIPATION' },
    ]),
    1,
  );
  assert.equal(select('#%66aq-schedule', [{ title: '驗證時程' }]), 0);
});

test('unknown or unavailable FAQ categories never select a different category', () => {
  const select = Reflect.get(faq, 'getFaqCategoryIndex');
  const anchorFor = Reflect.get(faq, 'getFaqCategoryAnchor');
  assert.equal(typeof select, 'function');
  assert.equal(typeof anchorFor, 'function');
  for (const hash of ['', '#resource-panel-faq', '#unknown', '#%ZZ'])
    assert.equal(select(hash, [{ title: '驗證時程' }]), null);
  assert.equal(select('#faq-schedule', [{ title: '綜合問題' }]), null);
  assert.equal(select('#faq-participation', []), null);
  assert.equal(anchorFor('驗證時程'), 'faq-schedule');
  assert.equal(anchorFor('Scheme Participation'), 'faq-participation');
  assert.equal(anchorFor('綜合問題'), null);
});

test('FAQ deep links override another resource query and highlight the FAQ submenu', () => {
  for (const hash of [
    '#faq-schedule',
    '#faq-participation',
    '#%66aq-schedule',
  ]) {
    assert.equal(getResourceTabKey('technical', hash, []), 'faq');
    assert.equal(
      isNavigationChildActive(
        '/en/resources/?tab=faq',
        `/en/resources/?tab=technical${hash}`,
      ),
      true,
    );
    assert.equal(
      isNavigationChildActive(
        '/en/resources/?tab=technical',
        `/en/resources/?tab=technical${hash}`,
      ),
      false,
    );
  }
});

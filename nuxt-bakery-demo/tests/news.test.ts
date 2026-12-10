import assert from 'node:assert/strict';
import test from 'node:test';
import * as newsUtils from '../app/utils/news.ts';
import {
  getNewsPage,
  getNewsPagination,
  toNewsRows,
} from '../app/utils/news.ts';

test('summary selection follows keyboard or pointer input and respects manual dismissal', () => {
  const selectSummary = Reflect.get(newsUtils, 'getVisibleNewsSummary');
  assert.equal(typeof selectSummary, 'function');
  const state = {
    hovered: 'hovered-row',
    focused: 'focused-row',
    expanded: null,
    dismissed: null,
    pointerActive: false,
  };
  assert.equal(selectSummary(state), 'focused-row');
  assert.equal(selectSummary({ ...state, pointerActive: true }), 'hovered-row');
  assert.equal(
    selectSummary({ ...state, expanded: 'expanded-row' }),
    'expanded-row',
  );
  assert.equal(selectSummary({ ...state, dismissed: 'focused-row' }), null);
  assert.equal(selectSummary({ ...state, hovered: null, focused: null }), null);
});

test('news page accepts only a bounded positive integer', () => {
  assert.equal(getNewsPage('2'), 2);
  for (const value of [
    undefined,
    '0',
    '-2',
    '1oops',
    '1.5',
    '1e2',
    ['2'],
    '999999999999',
  ]) {
    assert.equal(getNewsPage(value), 1);
  }
});

test('news pagination includes first and last without listing every page', () => {
  assert.deepEqual(getNewsPagination(1, 1), [1]);
  assert.deepEqual(getNewsPagination(2, 3), [1, 2, 3]);
  assert.deepEqual(getNewsPagination(50, 100), [
    1,
    null,
    48,
    49,
    50,
    51,
    52,
    null,
    100,
  ]);
});

test('news rows use one title and preserve safe localized destinations', () => {
  const rows = toNewsRows([
    {
      id: 1,
      date: '2026-12-03',
      title: 'A single title',
      category: 'News',
      link: {
        label: 'Repeated label',
        kind: 'internal',
        href: '/en/resources/#documents-table',
        new_tab: false,
      },
    },
  ]);
  assert.equal(rows[0].presentation.label, 'A single title');
  assert.equal(rows[0].presentation.kind, 'internal');
  assert.equal(rows[0].date, '2026-12-03');
});

test('news rows do not resurrect disabled links or expose unsafe URLs', () => {
  for (const [kind, href] of [
    ['disabled', null],
    ['external', 'javascript:alert(1)'],
  ] as const) {
    const rows = toNewsRows([
      {
        id: 1,
        date: '',
        title: '合規設備清單',
        category: '',
        link: { label: '合規設備清單', kind, href, new_tab: true },
      },
    ]);
    assert.equal(rows[0].presentation.kind, 'disabled');
  }
});

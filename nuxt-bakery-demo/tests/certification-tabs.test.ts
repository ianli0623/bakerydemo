import assert from 'node:assert/strict';
import test from 'node:test';
import type { BakeryStreamBlock } from '../shared/types/bakery.ts';
import {
  getCertificationPresentation,
  getCertificationTabKey,
} from '../app/utils/certification-tabs.ts';

const grid: BakeryStreamBlock = {
  id: 'lists',
  type: 'card_grid',
  value: {
    heading: '驗證機構與合規名單',
    eyebrow: '',
    introduction: '',
    layout: 'three',
    cards: ['合格驗證機構', '合格檢測實驗室', '通過驗證廠商清單'].map(
      (title) => ({
        title,
        summary: title,
        eyebrow: '',
        number: '',
        link: null,
      }),
    ),
  },
};
const bodies = {
  id: 'bodies',
  type: 'organization_table',
  value: {
    kind: 'bodies',
    heading: '合格驗證機構',
    anchor_id: 'qualified-bodies',
    rows: [],
  },
} as BakeryStreamBlock;
const labs = {
  id: 'labs',
  type: 'organization_table',
  value: {
    kind: 'labs',
    heading: '合格檢測實驗室',
    anchor_id: 'qualified-labs',
    rows: [],
  },
} as BakeryStreamBlock;
const intro: BakeryStreamBlock = {
  id: 'intro',
  type: 'paragraph_block',
  value: '<p>制度說明</p>',
};
const participation: BakeryStreamBlock = {
  ...grid,
  id: 'participation',
  value: { ...grid.value, heading: '參與體系與指引指南' },
};
const process: BakeryStreamBlock = {
  id: 'process',
  type: 'process_steps',
  value: { heading: '流程', introduction: '', steps: [] },
};

test('certification hides participation and process without changing shared CMS data or other content', () => {
  const extra: BakeryStreamBlock = {
    id: 'extra',
    type: 'paragraph_block',
    value: '<p>Other content</p>',
  };
  const blocks = [intro, grid, participation, process, bodies, labs, extra];
  const before = JSON.stringify(blocks);
  const view = getCertificationPresentation(blocks)!;
  assert.deepEqual(view.before, [intro]);
  assert.deepEqual(view.after, [extra]);
  assert.deepEqual(
    view.tabs.map((t) => t.key),
    ['bodies', 'labs', 'vendors'],
  );
  assert.deepEqual(view.tabs[0].blocks, [bodies]);
  assert.deepEqual(view.tabs[1].blocks, [labs]);
  assert.deepEqual(view.tabs[2].blocks, []);
  assert.equal(JSON.stringify(blocks), before);
});
test('an absent or unsupported card grid keeps the original stream fallback', () => {
  assert.equal(getCertificationPresentation([intro, labs]), null);
  assert.equal(
    getCertificationPresentation([
      { ...grid, value: { ...grid.value, layout: 'two' } },
    ]),
    null,
  );
});
test('unrelated editorial card grids remain visible when the removed participation section is absent', () => {
  const extra = {
    ...grid,
    id: 'additional',
    value: { ...grid.value, heading: 'Additional resources' },
  };
  const view = getCertificationPresentation([
    grid,
    extra,
    process,
    bodies,
    labs,
  ])!;
  assert.deepEqual(view.after, [extra]);
});
test('query and legacy table anchors select the corresponding tab without hijacking the process', () => {
  const tabs = getCertificationPresentation([grid, bodies, labs])!.tabs;
  assert.equal(getCertificationTabKey('labs', '', tabs), 'labs');
  assert.equal(
    getCertificationTabKey('vendors', '#qualified-bodies', tabs),
    'bodies',
  );
  assert.equal(
    getCertificationTabKey(undefined, '#qualified-labs', tabs),
    'labs',
  );
  assert.equal(
    getCertificationTabKey(undefined, '#certified-list', tabs),
    'vendors',
  );
  assert.equal(getCertificationTabKey('labs', '#vendor-process', tabs), 'labs');
  assert.equal(getCertificationTabKey(['labs'], '#%ZZ', tabs), 'bodies');
});

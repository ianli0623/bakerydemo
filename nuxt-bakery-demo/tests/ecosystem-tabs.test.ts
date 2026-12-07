import assert from 'node:assert/strict';
import test from 'node:test';
import type { BakeryStreamBlock } from '../shared/types/bakery.ts';
import * as ecosystem from '../app/utils/ecosystem-tabs.ts';
import { getStandardPagePresentation } from '../app/utils/site-presentation.ts';
import type { BakeryStandardPage } from '../shared/types/bakery.ts';

const grid: BakeryStreamBlock = {
  id: 'overview',
  type: 'card_grid',
  value: {
    heading: '案例與生態系推動',
    introduction: '介紹',
    eyebrow: '',
    layout: 'two',
    cards: ['設備廠商導入應用案例', '解決方案供應商生態鏈結'].map((title) => ({
      title,
      summary: `${title}說明`,
      number: '',
      eyebrow: '',
      link: { label: '查看', href: null, kind: 'disabled', new_tab: false },
    })),
  },
};
const caseStudy = {
  id: 'case-one',
  type: 'case_study',
  value: {},
} as BakeryStreamBlock;
const other: BakeryStreamBlock = {
  id: 'extra',
  type: 'paragraph_block',
  value: '<p>其他編輯內容</p>',
};

test('ecosystem puts case studies only in the cases tab and retains other CMS blocks', () => {
  const blocks = [grid, caseStudy, other];
  const original = JSON.stringify(blocks);
  const view = ecosystem.getEcosystemPresentation(blocks)!;
  assert.deepEqual(
    view.tabs.map((tab) => tab.key),
    ['cases', 'solutions'],
  );
  assert.equal(view.tabs[0].card.title, '設備廠商導入應用案例');
  assert.deepEqual(view.tabs[0].blocks, [caseStudy]);
  assert.deepEqual(view.tabs[1].blocks, []);
  assert.equal(view.tabs[1].card.link?.kind, 'disabled');
  assert.deepEqual(view.after, [other]);
  assert.equal(JSON.stringify(blocks), original);
});

test('ecosystem does not replace absent, incomplete or unrelated card layouts', () => {
  assert.equal(ecosystem.getEcosystemPresentation([caseStudy]), null);
  assert.equal(
    ecosystem.getEcosystemPresentation([
      { ...grid, value: { ...grid.value, cards: [] } },
    ]),
    null,
  );
  assert.equal(
    ecosystem.getEcosystemPresentation([
      { ...grid, value: { ...grid.value, layout: 'three' } },
    ]),
    null,
  );
});

test('ecosystem tab selection handles direct links, legacy anchors and malformed query values', () => {
  assert.equal(ecosystem.getEcosystemTabKey('solutions', ''), 'solutions');
  assert.equal(
    ecosystem.getEcosystemTabKey('solutions', '#case-studies'),
    'cases',
  );
  assert.equal(
    ecosystem.getEcosystemTabKey(undefined, '#ecosystem-panel-solutions'),
    'solutions',
  );
  assert.equal(
    ecosystem.getEcosystemTabKey('solutions', '#ecosystem-panel-cases'),
    'cases',
  );
  assert.equal(ecosystem.getEcosystemTabKey(['solutions'], ''), 'cases');
  assert.equal(ecosystem.getEcosystemTabKey('invalid', ''), 'cases');
  assert.equal(ecosystem.getEcosystemTabKey('solutions', '#%ZZ'), 'solutions');
});

test('two-card ecosystem pages keep case blocks in one section for tab presentation', () => {
  const page = {
    title: '案例與生態',
    section_kicker: '',
    section_heading: '',
    introduction: '',
    body: [grid, caseStudy],
  } as BakeryStandardPage;
  const sections = getStandardPagePresentation('ecosystem', page).sections;
  assert.equal(sections.length, 1);
  assert.equal(sections[0].title, '案例與生態系推動');
  assert.deepEqual(
    sections[0].body.map((block) => block.id),
    ['overview', 'case-one'],
  );
  assert.equal(JSON.stringify(page.body), JSON.stringify([grid, caseStudy]));
});

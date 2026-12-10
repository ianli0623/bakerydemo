import assert from 'node:assert/strict';
import test from 'node:test';
import type {
  BakeryCardGridBlock,
  BakeryContentLink,
  BakeryDocumentTableBlock,
  BakeryProcessStepsBlock,
  BakeryStreamBlock,
} from '../shared/types/bakery.ts';
import {
  getResourceTabs,
  getResourceTabKey,
  getNextResourceTabIndex,
} from '../app/utils/resource-tabs.ts';

const link = (label: string): BakeryContentLink => ({
  label,
  kind: 'disabled',
  href: null,
  new_tab: false,
});
const cards: BakeryCardGridBlock = {
  id: 'cards',
  type: 'card_grid',
  value: {
    heading: '標準導入資源專區',
    eyebrow: '',
    introduction: '',
    layout: 'three',
    cards: ['認驗證制度官方文件', '技術資源與技術指南', '常見問題 FAQ'].map(
      (title, index) => ({
        number: `0${index + 1}`,
        title,
        eyebrow: '',
        summary: `說明${index + 1}`,
        link: link(`連結${index + 1}`),
      }),
    ),
  },
};
const documents: BakeryDocumentTableBlock = {
  id: 'documents',
  type: 'document_table',
  value: {
    heading: '制度規範文件',
    caption: '',
    anchor_id: 'documents-table',
    rows: [],
  },
};
const process: BakeryProcessStepsBlock = {
  id: 'process',
  type: 'process_steps',
  value: {
    heading: '我是廠商，我想送設備進行認證：',
    introduction: '送驗流程',
    steps: [
      ['資安輔導顧問資源 →', 'SEMI E187 合規檢核表下載', '核心文件下載'],
      ['實驗室聯絡資訊 →', '申請注意事項 →', '檢測申請表下載'],
      ['驗證機構聯絡資訊 →', '申請注意事項 →', '驗證申請表下載'],
      [],
      ['標章可應用方式 →'],
    ].map((labels, index) => ({
      number: `0${index + 1}`,
      title: `步驟${index + 1}`,
      summary: '說明',
      checklist: ['查核項目'],
      resource_links: labels.map(link),
    })),
  },
};

test('a missing resource process never falls back to another page', () => {
  // Old callers must not reintroduce a certification-page process at runtime.
  const tabs = Reflect.apply(getResourceTabs, undefined, [
    [cards, documents],
    [process],
  ]);
  assert.deepEqual(tabs[1].blocks, []);
});

test('resource tabs separate their own documents, process and FAQ with the original card content', () => {
  const tabs = getResourceTabs([cards, documents, process]);
  assert.deepEqual(
    tabs.map((tab) => tab.key),
    ['documents', 'technical', 'faq'],
  );
  assert.deepEqual(
    tabs.map((tab) => tab.card.title),
    cards.value.cards.map((card) => card.title),
  );
  assert.deepEqual(tabs[0].blocks, [documents]);
  assert.equal(tabs[1].blocks[0].type, 'process_steps');
  assert.deepEqual(tabs[2].blocks, []);
  assert.equal(tabs[2].card.link?.kind, 'disabled');
});

test('only the eight marked process links are removed and source CMS data remains unchanged', () => {
  const before = JSON.stringify(process);
  const tabs = getResourceTabs([cards, documents, process]);
  const cleaned = tabs[1].blocks[0] as BakeryProcessStepsBlock;
  assert.deepEqual(
    cleaned.value.steps.map((step) =>
      step.resource_links.map((item) => item.label),
    ),
    [[], ['實驗室聯絡資訊 →'], ['驗證機構聯絡資訊 →'], [], []],
  );
  assert.equal(JSON.stringify(process), before);
  assert.deepEqual(cleaned.value.steps[0].checklist, ['查核項目']);
});

test('English equivalents are removed while contact and newly edited links are preserved', () => {
  const english = structuredClone(process);
  english.value.steps[0].resource_links = [
    'Cybersecurity Consulting Resources →',
    'Download the SEMI E187 Compliance Checklist',
    'Download Core Documents',
  ].map(link);
  english.value.steps[1].resource_links = [
    'Laboratory Contact Information →',
    'Application Notes →',
    'Download the Testing Application Form',
    'New useful resource →',
  ].map(link);
  english.value.steps[2].resource_links = [
    'Certification Body Contact Information →',
    'Application Notes →',
    'Download the Certification Application Form',
  ].map(link);
  english.value.steps[4].resource_links = [
    link('Permitted Uses of the Certification Mark →'),
  ];
  const cleaned = getResourceTabs([cards, documents, english])[1]
    .blocks[0] as BakeryProcessStepsBlock;
  assert.deepEqual(
    cleaned.value.steps.map((step) => step.resource_links.length),
    [0, 2, 1, 0, 0],
  );
  assert.equal(
    cleaned.value.steps[1].resource_links[1].label,
    'New useful resource →',
  );
});

test('resource-owned process content takes precedence and unrelated resource blocks are retained', () => {
  const ownProcess = { ...process, id: 'own-process' };
  const extra: BakeryStreamBlock = {
    id: 'extra',
    type: 'paragraph_block',
    value: '<p>新增資源</p>',
  };
  const tabs = getResourceTabs([cards, documents, ownProcess, extra]);
  assert.deepEqual(tabs[0].blocks, [documents, extra]);
  assert.equal(tabs[1].blocks.length, 1);
  assert.equal(tabs[1].blocks[0].id, 'own-process');
});

test('unsupported card layouts fall back without losing page content', () => {
  assert.deepEqual(getResourceTabs([documents]), []);
  assert.deepEqual(
    getResourceTabs([{ ...cards, value: { ...cards.value, cards: [] } }]),
    [],
  );
});

test('explicit technical cards stay before the process and never leak into documents or FAQ', () => {
  const guides = structuredClone(cards);
  guides.id = 'guides';
  Object.assign(guides.value, {
    resource_section: 'technical',
    heading: 'Editable renamed heading',
  });
  const ordinary = { ...cards, id: 'ordinary' };
  const source = [cards, documents, ordinary, guides, process];
  const before = JSON.stringify(source);
  const tabs = getResourceTabs(source);
  assert.deepEqual(
    tabs[0].blocks.map((item) => item.id),
    ['documents', 'ordinary'],
  );
  assert.deepEqual(
    tabs[1].blocks.map((item) => item.id),
    ['guides', 'process'],
  );
  assert.deepEqual(tabs[2].blocks, []);
  assert.equal(JSON.stringify(source), before);
  assert.deepEqual(getResourceTabs([cards, guides])[1].blocks, [guides]);
});

test('CMS question groups belong only to FAQ and leave documents and process unchanged', () => {
  const faq = {
    id: 'faq',
    type: 'faq_groups',
    value: { heading: '常見問題', categories: [] },
  } as BakeryStreamBlock;
  const tabs = getResourceTabs([cards, documents, process, faq]);
  assert.deepEqual(tabs[0].blocks, [documents]);
  assert.equal(tabs[1].blocks[0].type, 'process_steps');
  assert.deepEqual(tabs[2].blocks, [faq]);
});

test('selection respects query, legacy document and process anchors, and invalid values', () => {
  const tabs = getResourceTabs([cards, documents, process]);
  assert.equal(getResourceTabKey('technical', '', tabs), 'technical');
  assert.equal(getResourceTabKey('faq', '', tabs), 'faq');
  assert.equal(getResourceTabKey('technical', '#doc-02', tabs), 'documents');
  assert.equal(
    getResourceTabKey(undefined, '#documents-table', tabs),
    'documents',
  );
  assert.equal(
    getResourceTabKey(undefined, '#vendor-process', tabs),
    'technical',
  );
  assert.equal(
    getResourceTabKey(undefined, '#resource-panel-faq', tabs),
    'faq',
  );
  for (const value of [undefined, '', 'invalid', ['technical']])
    assert.equal(getResourceTabKey(value, '#%ZZ', tabs), 'documents');
});

test('arrow and Home/End navigation wraps and ignores unsupported keys', () => {
  assert.equal(getNextResourceTabIndex(0, 3, 'ArrowLeft'), 2);
  assert.equal(getNextResourceTabIndex(2, 3, 'ArrowRight'), 0);
  assert.equal(getNextResourceTabIndex(1, 3, 'Home'), 0);
  assert.equal(getNextResourceTabIndex(1, 3, 'End'), 2);
  assert.equal(getNextResourceTabIndex(1, 3, 'Tab'), null);
  assert.equal(getNextResourceTabIndex(0, 0, 'ArrowRight'), null);
});

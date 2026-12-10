import assert from 'node:assert/strict';
import test from 'node:test';
import {
  getNavigationChildLinks,
  getNavigationLabels,
  getSiteMapItems,
  isNavigationChildActive,
} from '../app/utils/site-presentation.ts';

const labels = {
  domains: 'SEMI E187 四大面向',
  scheme: '驗證制度說明',
  ecosystem: {
    cases: '設備廠商導入應用案例',
    solutions: '解決方案供應商生態鏈結',
  },
};

test('ecosystem navigation exposes both submenu destinations and localized labels', () => {
  assert.deepEqual(
    getNavigationChildLinks('ecosystem', labels).map(({ label, path }) => ({
      label,
      path,
    })),
    [
      { label: labels.ecosystem.cases, path: '/ecosystem/?tab=cases' },
      { label: labels.ecosystem.solutions, path: '/ecosystem/?tab=solutions' },
    ],
  );
  const translated = getNavigationLabels((key) => `translated:${key}`);
  assert.deepEqual(
    getNavigationChildLinks('ecosystem', translated).map((item) => item.label),
    [
      'translated:ecosystem.sectionTitles.cases',
      'translated:ecosystem.sectionTitles.solutions',
    ],
  );
});

test('ecosystem submenu identifies exactly one current destination for queries and legacy anchors', () => {
  for (const [suffix, selected] of [
    ['', 'cases'],
    ['?tab=cases', 'cases'],
    ['?tab=solutions', 'solutions'],
    ['?tab=invalid', 'cases'],
    ['?tab=solutions#case-studies', 'cases'],
    ['?tab=solutions#ecosystem-panel-cases', 'cases'],
    ['?tab=cases#ecosystem-panel-solutions', 'solutions'],
    ['#%65cosystem-panel-solutions', 'solutions'],
  ]) {
    for (const key of ['cases', 'solutions']) {
      assert.equal(
        isNavigationChildActive(
          `/en/ecosystem/?tab=${key}`,
          `/en/ecosystem/${suffix}`,
        ),
        key === selected,
        `${suffix} should select ${selected}`,
      );
    }
  }
  assert.equal(
    isNavigationChildActive('/en/ecosystem/?tab=cases', '/en/resources/'),
    false,
  );
});

test('site map shares the ecosystem submenu hierarchy', () => {
  const children = getNavigationChildLinks('ecosystem', labels);
  const items = getSiteMapItems(
    [
      {
        id: 5,
        title: '案例與生態',
        slug: 'ecosystem',
        path: '/zh-tw/ecosystem/',
      },
    ],
    '首頁',
    '聯絡我們',
    '',
    null,
    undefined,
    [],
    { ecosystem: children },
  );
  assert.equal(items[0].children?.length, 2);
  assert.deepEqual(
    items[0].children?.map(({ path }) => path),
    ['/ecosystem/?tab=cases', '/ecosystem/?tab=solutions'],
  );
});

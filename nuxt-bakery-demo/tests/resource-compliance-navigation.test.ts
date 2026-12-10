import assert from 'node:assert/strict';
import test from 'node:test';
import {
  getNavigationChildLinks,
  isNavigationChildActive,
  getSiteMapItems,
} from '../app/utils/site-presentation.ts';

const labels = {
  domains: 'SEMI E187 四大面向',
  scheme: '驗證制度說明',
  resources: {
    documents: '制度文件',
    technical: '驗證流程與技術指南',
    faq: '常見問題FAQ',
  },
  certification: {
    bodies: '合格驗證機構',
    labs: '合格檢測實驗室',
    vendors: '通過驗證設備清單',
  },
};

test('resource and compliance menus expose the requested three section destinations', () => {
  for (const [slug, group] of [
    ['resources', labels.resources],
    ['certification', labels.certification],
  ] as const) {
    assert.deepEqual(
      getNavigationChildLinks(slug, labels).map((item) => ({
        label: item.label,
        path: item.path,
      })),
      Object.entries(group).map(([key, label]) => ({
        label,
        path: `/${slug}/?tab=${key}`,
      })),
    );
  }
});

test('query and legacy anchors highlight exactly one current submenu destination', () => {
  for (const [slug, group] of [
    ['resources', labels.resources],
    ['certification', labels.certification],
  ] as const) {
    const keys = Object.keys(group);
    for (const key of keys) {
      for (const candidate of keys) {
        assert.equal(
          isNavigationChildActive(
            `/en/${slug}/?tab=${candidate}`,
            `/en/${slug}?tab=${key}`,
          ),
          candidate === key,
        );
      }
    }
    assert.equal(
      isNavigationChildActive(`/${slug}/?tab=${keys[0]}`, `/${slug}/`),
      true,
    );
  }
  assert.equal(
    isNavigationChildActive(
      '/certification/?tab=labs',
      '/certification/#qualified-labs',
    ),
    true,
  );
  assert.equal(
    isNavigationChildActive(
      '/certification/?tab=bodies',
      '/certification/#qualified-labs',
    ),
    false,
  );
  assert.equal(
    isNavigationChildActive(
      '/resources/?tab=technical',
      '/resources/#vendor-process',
    ),
    true,
  );
  assert.equal(
    isNavigationChildActive(
      '/en/resources/?tab=documents',
      '/en/resources/?tab=technical#documents-table',
    ),
    true,
  );
  assert.equal(
    isNavigationChildActive(
      '/en/resources/?tab=technical',
      '/en/resources/?tab=technical#documents-table',
    ),
    false,
  );
});

test('site map uses the same resource and certification submenu hierarchy', () => {
  const children = {
    resources: getNavigationChildLinks('resources', labels),
    certification: getNavigationChildLinks('certification', labels),
  };
  const entries = Reflect.apply(getSiteMapItems, undefined, [
    [
      {
        id: 1,
        title: '導入資源',
        slug: 'resources',
        path: '/zh-tw/resources/',
      },
      {
        id: 2,
        title: '驗證與合規',
        slug: 'certification',
        path: '/zh-tw/certification/',
      },
    ],
    '首頁',
    '聯絡我們',
    '',
    null,
    undefined,
    [],
    children,
  ]);
  assert.equal(entries[0].children?.length, 3);
  assert.deepEqual(
    entries[0].children?.map((item: { path: string }) => item.path),
    children.resources.map((item) => item.path),
  );
  assert.equal(entries[1].children?.[2].label, '通過驗證設備清單');
});

import assert from 'node:assert/strict';
import test from 'node:test';
import * as messageUtils from '../app/utils/message-lists.ts';

test('message lists preserve each block content and paginate independently', () => {
  const toList = Reflect.get(messageUtils, 'toMessageList');
  assert.equal(typeof toList, 'function');
  const cards = Array.from({ length: 16 }, (_, index) => ({
    number: index === 0 ? '20260830' : '2026-12-09',
    eyebrow: '最新消息',
    title: `Original title ${index}`,
    summary: `Summary ${index}`,
    link: {
      kind: 'external',
      label: 'Repeated',
      href: 'https://example.com/',
      new_tab: true,
    },
  }));
  const first = toList('a', cards, 1);
  const second = toList('a', cards, 2);
  assert.equal(first.items.length, 15);
  assert.equal(second.items.length, 1);
  assert.equal(first.items[0].date, '2026-08-30');
  assert.equal(first.items[0].title, cards[0].title);
  assert.equal(first.items[0].summary, cards[0].summary);
  assert.notEqual(first.items[0].id, toList('b', cards, 1).items[0].id);
  assert.equal(second.items[0].title, 'Original title 15');
  assert.equal(toList('a', cards, 999).page, 2);
});

test('message list keeps invalid date labels as text and does not invent destinations', () => {
  const toList = Reflect.get(messageUtils, 'toMessageList');
  const result = toList(
    'announcements',
    [
      {
        number: '2026-02-30',
        title: 'Notice',
        summary: 'Text',
        eyebrow: '',
        link: null,
      },
    ],
    1,
  );
  assert.equal(result.items[0].date, '');
  assert.equal(result.items[0].date_label, '2026-02-30');
  assert.equal(result.items[0].link.kind, 'disabled');
  assert.equal(toList('empty', [], 2).page, 1);
});

test('message lists use the separate date instead of the card number', () => {
  const result = messageUtils.toMessageList(
    'announcements',
    [
      {
        number: 'NEWS-001',
        date: '2026-12-14',
        title: 'Notice',
        summary: 'Text',
        eyebrow: '',
        link: null,
      },
    ],
    1,
  );
  assert.equal(result.items[0].date, '2026-12-14');
  assert.equal(result.items[0].date_label, '2026-12-14');
});

test('an explicitly empty date does not turn a number into a publication date', () => {
  const result = messageUtils.toMessageList(
    'announcements',
    [
      {
        number: '20260323',
        date: null,
        title: 'Notice',
        summary: 'Text',
        eyebrow: '',
        link: null,
      },
    ],
    1,
  );
  assert.equal(result.items[0].date, '');
  assert.equal(result.items[0].date_label, '');
});

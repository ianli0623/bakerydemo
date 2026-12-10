import type { BakeryNewsItem } from '../../shared/types/bakery.ts';
import { getLinkPresentation } from './stream-field.ts';

type NewsSummaryId = BakeryNewsItem['id'] | null;

export function getVisibleNewsSummary(state: {
  hovered: NewsSummaryId;
  focused: NewsSummaryId;
  expanded: NewsSummaryId;
  dismissed: NewsSummaryId;
  pointerActive: boolean;
}): NewsSummaryId {
  const id =
    state.expanded ??
    (state.pointerActive
      ? (state.hovered ?? state.focused)
      : (state.focused ?? state.hovered));
  return id === state.dismissed ? null : id;
}

export function getNewsPage(value: unknown): number {
  return typeof value === 'string' && /^[1-9][0-9]{0,8}$/.test(value)
    ? Number(value)
    : 1;
}

export function getNewsPagination(
  current: number,
  total: number,
): Array<number | null> {
  const pages = new Set([1, total]);
  for (
    let page = Math.max(1, current - 2);
    page <= Math.min(total, current + 2);
    page += 1
  ) {
    pages.add(page);
  }
  const result: Array<number | null> = [];
  let previous = 0;
  for (const page of [...pages].sort((a, b) => a - b)) {
    if (page - previous > 1) result.push(null);
    result.push(page);
    previous = page;
  }
  return result;
}

export function toNewsRows(items: BakeryNewsItem[]) {
  return items.map((item) => ({
    ...item,
    category: /^(?:最新消息|latest\s+news)$/i.test(item.category.trim())
      ? ''
      : item.category,
    presentation:
      item.link.kind === 'disabled'
        ? { kind: 'disabled' as const, label: item.title }
        : getLinkPresentation({ ...item.link, label: item.title }),
  }));
}

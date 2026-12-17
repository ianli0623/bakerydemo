import type { BakeryCard, BakeryNewsList } from '../../shared/types/bakery.ts';

function normalizeDate(label: string): string {
  const match = label.match(/^(\d{4})[-/]?(\d{2})[-/]?(\d{2})$/);
  if (!match) return '';
  const value = `${match[1]}-${match[2]}-${match[3]}`;
  const parsed = new Date(`${value}T00:00:00Z`);
  return !Number.isNaN(parsed.getTime()) &&
    parsed.toISOString().slice(0, 10) === value
    ? value
    : '';
}

export function toMessageList(
  blockId: string,
  cards: BakeryCard[],
  requestedPage: number,
): BakeryNewsList {
  const pageSize = 15;
  const totalPages = Math.max(1, Math.ceil(cards.length / pageSize));
  const page = Math.min(
    totalPages,
    Math.max(1, Math.trunc(requestedPage) || 1),
  );
  const start = (page - 1) * pageSize;
  return {
    source: 'local',
    page,
    page_size: pageSize,
    total_pages: totalPages,
    total_count: cards.length,
    items: cards.slice(start, start + pageSize).map((card, index) => {
      const hasDate = Object.hasOwn(card, 'date');
      const label = hasDate
        ? card.date?.trim() || ''
        : card.number?.trim() || '';
      const date = normalizeDate(label);
      return {
        id: `${blockId}-${start + index}`,
        title: card.title,
        summary: card.summary,
        date,
        date_label: hasDate ? date : label,
        category: card.eyebrow || '',
        link: card.link ?? {
          label: card.title,
          kind: 'disabled',
          href: null,
          new_tab: false,
        },
      };
    }),
  };
}

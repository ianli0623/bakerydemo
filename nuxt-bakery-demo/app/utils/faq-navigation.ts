export type FaqCategoryAnchor = 'faq-schedule' | 'faq-participation';

const titles: Record<FaqCategoryAnchor, readonly string[]> = {
  'faq-schedule': ['驗證時程', 'certification schedule'],
  'faq-participation': ['制度參與', 'scheme participation'],
};

export function getFaqCategoryAnchor(title: string): FaqCategoryAnchor | null {
  const normalized = title.trim().replace(/\s+/gu, ' ').toLowerCase();
  return (
    (Object.keys(titles) as FaqCategoryAnchor[]).find((anchor) =>
      titles[anchor].includes(normalized),
    ) ?? null
  );
}

function parseAnchor(hash: string): FaqCategoryAnchor | null {
  try {
    const decoded = decodeURIComponent(hash);
    return decoded === '#faq-schedule'
      ? 'faq-schedule'
      : decoded === '#faq-participation'
        ? 'faq-participation'
        : null;
  } catch {
    return null;
  }
}

export function isFaqCategoryHash(hash: string): boolean {
  return parseAnchor(hash) !== null;
}

export function getFaqCategoryIndex(
  hash: string,
  categories: ReadonlyArray<{ title: string }>,
): number | null {
  const anchor = parseAnchor(hash);
  if (!anchor) return null;
  const index = categories.findIndex(
    (category) => getFaqCategoryAnchor(category.title) === anchor,
  );
  return index >= 0 ? index : null;
}

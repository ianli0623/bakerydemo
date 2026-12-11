import type {
  BakeryCard,
  BakeryStreamBlock,
} from '../../shared/types/bakery.ts';

export type CertificationTabKey = 'bodies' | 'labs' | 'vendors';
export interface CertificationTab {
  key: CertificationTabKey;
  card: BakeryCard;
  blocks: BakeryStreamBlock[];
}

const keys: CertificationTabKey[] = ['bodies', 'labs', 'vendors'];
const removedParticipationHeadings = new Set([
  '參與體系與指引指南',
  'scheme participation and application guide',
]);

export function getCertificationPresentation(blocks: BakeryStreamBlock[]) {
  const gridIndex = blocks.findIndex((block) => block.type === 'card_grid');
  const grid = blocks[gridIndex];
  if (
    grid?.type !== 'card_grid' ||
    grid.value.layout !== 'three' ||
    grid.value.cards.length !== 3
  )
    return null;
  const other = (items: BakeryStreamBlock[]) =>
    items.filter(
      (block) =>
        block.type !== 'organization_table' &&
        block.type !== 'process_steps' &&
        !(
          block.type === 'card_grid' &&
          removedParticipationHeadings.has(
            block.value.heading.trim().toLowerCase(),
          )
        ),
    );
  return {
    heading: grid.value.heading,
    introduction: grid.value.introduction,
    before: other(blocks.slice(0, gridIndex)),
    after: other(blocks.slice(gridIndex + 1)),
    tabs: grid.value.cards.map(
      (card, index): CertificationTab => ({
        key: keys[index]!,
        card,
        blocks: blocks.filter(
          (block) =>
            block.type === 'organization_table' &&
            block.value.kind === keys[index],
        ),
      }),
    ),
  };
}

export function getCertificationTabKey(
  query: unknown,
  hash: string,
  tabs: CertificationTab[],
): CertificationTabKey {
  let anchor = hash;
  try {
    anchor = decodeURIComponent(hash);
  } catch {
    /* Keep the query for malformed hashes. */
  }
  if (anchor === '#certified-list' || anchor === '#certification-panel-vendors')
    return 'vendors';
  if (anchor === '#qualified-labs' || anchor === '#certification-panel-labs')
    return 'labs';
  if (
    anchor === '#qualified-bodies' ||
    anchor === '#certification-panel-bodies'
  )
    return 'bodies';
  for (const tab of tabs) {
    if (
      anchor === `#certification-panel-${tab.key}` ||
      tab.blocks.some(
        (block) =>
          block.type === 'organization_table' &&
          anchor === `#${block.value.anchor_id}`,
      )
    )
      return tab.key;
  }
  return typeof query === 'string' &&
    keys.includes(query as CertificationTabKey)
    ? (query as CertificationTabKey)
    : 'bodies';
}

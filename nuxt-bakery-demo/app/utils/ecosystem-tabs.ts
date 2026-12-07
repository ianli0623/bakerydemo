import type {
  BakeryCard,
  BakeryStreamBlock,
} from '../../shared/types/bakery.ts';

export type EcosystemTabKey = 'cases' | 'solutions';
export interface EcosystemTab {
  key: EcosystemTabKey;
  card: BakeryCard;
  blocks: BakeryStreamBlock[];
}

export function getEcosystemPresentation(blocks: BakeryStreamBlock[]) {
  const grid = blocks[0];
  if (
    grid?.type !== 'card_grid' ||
    grid.value.layout !== 'two' ||
    grid.value.cards.length !== 2
  )
    return null;

  const remaining = blocks.slice(1);
  const keys: EcosystemTabKey[] = ['cases', 'solutions'];
  return {
    eyebrow: grid.value.eyebrow,
    tabs: grid.value.cards.map(
      (card, index): EcosystemTab => ({
        key: keys[index]!,
        card,
        blocks:
          index === 0
            ? remaining.filter((block) => block.type === 'case_study')
            : [],
      }),
    ),
    after: remaining.filter((block) => block.type !== 'case_study'),
  };
}

export function getEcosystemTabKey(
  query: unknown,
  hash: string,
): EcosystemTabKey {
  let anchor = hash;
  try {
    anchor = decodeURIComponent(hash);
  } catch {
    /* A malformed hash keeps the query selection. */
  }
  if (anchor === '#case-studies' || anchor === '#ecosystem-panel-cases')
    return 'cases';
  if (anchor === '#ecosystem-panel-solutions') return 'solutions';
  return query === 'solutions' ? 'solutions' : 'cases';
}

import type {
  BakeryCard,
  BakeryProcessStepsBlock,
  BakeryStreamBlock,
} from '../../shared/types/bakery.ts';
import { isFaqCategoryHash } from './faq-navigation.ts';

export type ResourceTabKey = 'documents' | 'technical' | 'faq';
export interface ResourceTab {
  key: ResourceTabKey;
  card: BakeryCard;
  blocks: BakeryStreamBlock[];
}

const tabKeys: ResourceTabKey[] = ['documents', 'technical', 'faq'];
const removedProcessLabels = new Set(
  [
    '資安輔導顧問資源',
    'SEMI E187 合規檢核表下載',
    '核心文件下載',
    '申請注意事項',
    '檢測申請表下載',
    '驗證申請表下載',
    '驗證申請書下載',
    '標章可應用方式',
    '標章可使用方式',
    'Cybersecurity Consulting Resources',
    'Download the SEMI E187 Compliance Checklist',
    'Download Core Documents',
    'Application Notes',
    'Download the Testing Application Form',
    'Download the Certification Application Form',
    'Permitted Uses of the Certification Mark',
  ].map(normalizeLabel),
);

function normalizeLabel(label: string): string {
  return label
    .trim()
    .replace(/\s*[→↓↑↗↘]+\s*$/u, '')
    .replace(/\s+/g, ' ')
    .toLowerCase();
}

function cleanProcess(block: BakeryProcessStepsBlock): BakeryProcessStepsBlock {
  return {
    ...block,
    value: {
      ...block.value,
      steps: block.value.steps.map((step) => ({
        ...step,
        resource_links: step.resource_links.filter(
          (link) => !removedProcessLabels.has(normalizeLabel(link.label)),
        ),
      })),
    },
  };
}

export function getResourceTabs(blocks: BakeryStreamBlock[]): ResourceTab[] {
  const grid = blocks[0];
  if (
    grid?.type !== 'card_grid' ||
    grid.value.layout !== 'three' ||
    grid.value.cards.length !== 3
  )
    return [];
  const isTechnicalCard = (block: BakeryStreamBlock) =>
    block.type === 'card_grid' && block.value.resource_section === 'technical';
  const technical = blocks
    .slice(1)
    .filter(
      (block) => block.type === 'process_steps' || isTechnicalCard(block),
    );
  const documents = blocks
    .slice(1)
    .filter(
      (block) =>
        block.type !== 'process_steps' &&
        block.type !== 'faq_groups' &&
        !isTechnicalCard(block),
    );
  const faq = blocks.filter((block) => block.type === 'faq_groups');
  return grid.value.cards.map((card, index) => ({
    key: tabKeys[index]!,
    card,
    blocks:
      index === 0
        ? documents
        : index === 1
          ? technical.map((block) =>
              block.type === 'process_steps' ? cleanProcess(block) : block,
            )
          : faq,
  }));
}

export function getResourceTabKey(
  query: unknown,
  hash: string,
  tabs: ResourceTab[],
): ResourceTabKey {
  let anchor = hash;
  try {
    anchor = decodeURIComponent(hash);
  } catch {
    /* Invalid URL encoding falls back to the query. */
  }
  if (anchor === '#vendor-process' || anchor === '#resource-panel-technical')
    return 'technical';
  if (anchor === '#resource-panel-faq' || isFaqCategoryHash(hash)) return 'faq';
  if (
    anchor === '#documents-table' ||
    anchor === '#resource-panel-documents' ||
    /^#doc-\d+$/.test(anchor) ||
    tabs.some(
      (tab) =>
        tab.key === 'documents' &&
        tab.blocks.some(
          (block) =>
            block.type === 'document_table' &&
            anchor === `#${block.value.anchor_id}`,
        ),
    )
  )
    return 'documents';
  return typeof query === 'string' && tabKeys.includes(query as ResourceTabKey)
    ? (query as ResourceTabKey)
    : 'documents';
}

export function getNextResourceTabIndex(
  current: number,
  count: number,
  key: string,
): number | null {
  if (count <= 0) return null;
  if (key === 'Home') return 0;
  if (key === 'End') return count - 1;
  if (key === 'ArrowRight') return (current + 1) % count;
  if (key === 'ArrowLeft') return (current - 1 + count) % count;
  return null;
}

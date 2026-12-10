import type {
  BakeryCardGridBlock,
  BakeryImage,
  BakerySiteSettings,
  BakeryStandardPage,
  BakeryStreamBlock,
} from '../../shared/types/bakery.ts';
import { getResourceTabKey } from './resource-tabs.ts';
import { getCertificationTabKey } from './certification-tabs.ts';
import { getEcosystemTabKey } from './ecosystem-tabs.ts';

export interface FooterLogoPresentation {
  src: string;
  alt: string;
  width: number;
  height: number;
}

export interface StandardPageSectionPresentation {
  anchorId: string;
  headingId: string;
  kicker: string;
  title: string;
  introduction: string;
  introductionHtml: string;
  layout: 'split' | 'stacked';
  surface: 'white' | 'muted';
  body: BakeryStreamBlock[];
}

export interface StandardPagePresentation {
  sections: StandardPageSectionPresentation[];
}

const referenceStandardSections: Record<
  string,
  Pick<
    StandardPageSectionPresentation,
    'anchorId' | 'headingId' | 'layout' | 'surface'
  >
> = {
  about: {
    anchorId: 'about',
    headingId: 'about-heading',
    layout: 'split',
    surface: 'white',
  },
  resources: {
    anchorId: 'resources',
    headingId: 'resources-heading',
    layout: 'stacked',
    surface: 'muted',
  },
  certification: {
    anchorId: 'certification',
    headingId: 'certification-heading',
    layout: 'stacked',
    surface: 'white',
  },
};

function withoutCardGridHeading(
  block: BakeryCardGridBlock,
): BakeryCardGridBlock {
  return {
    ...block,
    value: {
      ...block.value,
      heading: '',
      introduction: '',
    },
  };
}

export function getStandardPagePresentation(
  slug: string,
  page: BakeryStandardPage,
): StandardPagePresentation {
  const referenceSection = referenceStandardSections[slug];
  const section: StandardPageSectionPresentation = {
    anchorId: referenceSection?.anchorId || slug,
    headingId: referenceSection?.headingId || `${slug}-heading`,
    kicker:
      slug === 'certification-scheme'
        ? page.section_kicker
        : page.section_kicker || 'SEMI E187',
    title: page.section_heading || page.title,
    introduction: page.introduction,
    introductionHtml: '',
    layout: referenceSection?.layout || 'stacked',
    surface: referenceSection?.surface || 'white',
    body: page.body,
  };

  const firstBlock = page.body[0];
  if (
    (slug === 'about' || slug === 'certification') &&
    firstBlock?.type === 'paragraph_block'
  ) {
    const introduction = page.introduction.trim();

    return {
      sections: [
        {
          ...section,
          introduction,
          introductionHtml: introduction ? '' : firstBlock.value,
          body: page.body.slice(1),
        },
      ],
    };
  }

  if (slug === 'resources' && firstBlock?.type === 'card_grid') {
    return {
      sections: [
        {
          ...section,
          introduction: page.introduction || firstBlock.value.introduction,
          body: [withoutCardGridHeading(firstBlock), ...page.body.slice(1)],
        },
      ],
    };
  }

  if (slug === 'ecosystem') {
    const overviewBlock = firstBlock?.type === 'card_grid' ? firstBlock : null;
    const caseStudyBlocks = overviewBlock ? page.body.slice(1) : page.body;

    if (
      overviewBlock?.value.layout === 'two' &&
      overviewBlock.value.cards.length === 2
    ) {
      return {
        sections: [
          {
            ...section,
            title:
              page.section_heading || overviewBlock.value.heading || page.title,
            introduction: overviewBlock.value.introduction || page.introduction,
            surface: 'muted',
            body: [withoutCardGridHeading(overviewBlock), ...caseStudyBlocks],
          },
        ],
      };
    }

    return {
      sections: [
        {
          anchorId: 'ecosystem',
          headingId: 'ecosystem-heading',
          kicker: page.section_kicker || 'SEMI E187',
          title:
            page.section_heading || overviewBlock?.value.heading || page.title,
          introduction: overviewBlock?.value.introduction || page.introduction,
          introductionHtml: '',
          layout: 'stacked',
          surface: 'muted',
          body: overviewBlock ? [withoutCardGridHeading(overviewBlock)] : [],
        },
        {
          anchorId: 'case-studies',
          headingId: 'cases-heading',
          kicker: page.secondary_section_kicker,
          title: page.secondary_section_heading,
          introduction: page.secondary_section_introduction,
          introductionHtml: '',
          layout: 'stacked',
          surface: 'muted',
          body: caseStudyBlocks,
        },
      ],
    };
  }

  return { sections: [section] };
}

export function getAboutPagePresentation(
  page: BakeryStandardPage,
  selectedSection: unknown,
): StandardPagePresentation {
  const overview = getStandardPagePresentation('about', page);
  if (selectedSection === 'domains') {
    const domains = page.body.find((block) => block.type === 'card_grid');
    if (!domains || domains.type !== 'card_grid') return { sections: [] };
    return {
      sections: [
        {
          ...overview.sections[0]!,
          layout: 'stacked',
          title: domains.value.heading,
          introduction: domains.value.introduction,
          introductionHtml: '',
          body: [withoutCardGridHeading(domains)],
        },
      ],
    };
  }
  return {
    sections: overview.sections.map((section) => ({
      ...section,
      layout: 'stacked',
      body: [],
    })),
  };
}

export interface NavigationChildLink {
  id: string;
  label: string;
  path: string;
}

export interface NavigationChildLabels {
  domains: string;
  scheme: string;
  resources?: Record<'documents' | 'technical' | 'faq', string>;
  certification?: Record<'bodies' | 'labs' | 'vendors', string>;
  ecosystem?: Record<'cases' | 'solutions', string>;
}

export function getNavigationLabels(
  t: (key: string) => string,
): NavigationChildLabels {
  return {
    domains: t('navigation.standardDomains'),
    scheme: t('navigation.certificationScheme'),
    resources: {
      documents: t('resources.sectionTitles.documents'),
      technical: t('resources.sectionTitles.technical'),
      faq: t('resources.sectionTitles.faq'),
    },
    certification: {
      bodies: t('organizations.sectionTitles.bodies'),
      labs: t('organizations.sectionTitles.labs'),
      vendors: t('organizations.sectionTitles.vendors'),
    },
    ecosystem: {
      cases: t('ecosystem.sectionTitles.cases'),
      solutions: t('ecosystem.sectionTitles.solutions'),
    },
  };
}

export function getNavigationChildLinks(
  slug: string,
  labels: NavigationChildLabels,
): NavigationChildLink[] {
  if (slug === 'resources' && labels.resources) {
    return (['documents', 'technical', 'faq'] as const).map((key) => ({
      id: `resources-${key}`,
      label: labels.resources![key],
      path: `/resources/?tab=${key}`,
    }));
  }
  if (slug === 'certification' && labels.certification) {
    return (['bodies', 'labs', 'vendors'] as const).map((key) => ({
      id: `certification-${key}`,
      label: labels.certification![key],
      path: `/certification/?tab=${key}`,
    }));
  }
  if (slug === 'ecosystem' && labels.ecosystem) {
    return (['cases', 'solutions'] as const).map((key) => ({
      id: `ecosystem-${key}`,
      label: labels.ecosystem![key],
      path: `/ecosystem/?tab=${key}`,
    }));
  }
  if (slug !== 'about') return [];
  return [
    {
      id: 'standard-domains',
      label: labels.domains,
      path: '/about/?section=domains',
    },
    {
      id: 'certification-scheme',
      label: labels.scheme,
      path: '/certification-scheme/',
    },
  ];
}

export function isNavigationChildActive(
  path: string,
  currentPath: string,
): boolean {
  const expected = new URL(path, 'https://navigation.invalid');
  const current = new URL(currentPath, 'https://navigation.invalid');
  if (!isNavigationItemActive(expected.pathname, current.pathname))
    return false;
  const expectedTab = expected.searchParams.get('tab');
  if (expectedTab) {
    const query = current.searchParams.get('tab');
    const selected = /\/resources\/?$/.test(current.pathname)
      ? getResourceTabKey(query, current.hash, [])
      : /\/ecosystem\/?$/.test(current.pathname)
        ? getEcosystemTabKey(query, current.hash)
        : getCertificationTabKey(query, current.hash, []);
    return selected === expectedTab;
  }
  return (
    isNavigationItemActive(expected.pathname, current.pathname) &&
    expected.searchParams.get('section') === current.searchParams.get('section')
  );
}

function normalizePath(value: string): string {
  const pathname = value.split(/[?#]/, 1)[0] || '/';
  return pathname === '/'
    ? '/'
    : `/${pathname.split('/').filter(Boolean).join('/')}/`;
}

export function reduceNavigationOpen(
  open: boolean,
  event: 'toggle' | 'escape' | 'route',
): boolean {
  return event === 'toggle' ? !open : false;
}

export function isNavigationItemActive(
  itemPath: string,
  currentPath: string,
): boolean {
  return normalizePath(itemPath) === normalizePath(currentPath);
}

export function getNavigationItemLabel(
  item: Pick<BakerySiteSettings['navigation'][number], 'slug' | 'title'>,
  homeLabel: string,
): string {
  return item.slug ? item.title : homeLabel;
}

export interface SiteMapItem {
  id: string;
  label: string;
  path: string;
  description: string;
  children?: SiteMapItem[];
}

export type SiteMapDestination = 'page' | 'section';
export type SiteMapDescriptionFormatter = (
  label: string,
  destination: SiteMapDestination,
) => string;

export function getSiteMapItems(
  navigation: BakerySiteSettings['navigation'],
  homeLabel: string,
  contactLabel: string,
  siteMapLabel = '',
  certificationTabLabels: Record<
    'bodies' | 'labs' | 'vendors',
    string
  > | null = null,
  describeLink: SiteMapDescriptionFormatter = (label) => label,
  aboutChildren: NavigationChildLink[] = [],
  sectionChildren: Record<string, NavigationChildLink[]> = {},
): SiteMapItem[] {
  return [
    ...navigation.map((item) => ({
      id: `page-${item.id}`,
      label: getNavigationItemLabel(item, homeLabel),
      path: item.slug ? `/${item.slug}/` : '/',
      description: describeLink(
        getNavigationItemLabel(item, homeLabel),
        'page',
      ),
      ...(item.slug === 'about' && aboutChildren.length
        ? {
            children: aboutChildren.map((child) => ({
              ...child,
              description: describeLink(
                child.label,
                child.path.startsWith('/about/') ? 'section' : 'page',
              ),
            })),
          }
        : {}),
      ...(item.slug === 'certification' && certificationTabLabels
        ? {
            children: (['bodies', 'labs', 'vendors'] as const).map((key) => ({
              id: `certification-${key}`,
              label: certificationTabLabels[key],
              path: `/certification/?tab=${key}#${
                key === 'vendors'
                  ? 'certified-list'
                  : `certification-panel-${key}`
              }`,
              description: describeLink(certificationTabLabels[key], 'section'),
            })),
          }
        : {}),
      ...(sectionChildren[item.slug]?.length
        ? {
            children: sectionChildren[item.slug]!.map((child) => ({
              ...child,
              description: describeLink(child.label, 'section'),
            })),
          }
        : {}),
    })),
    ...(siteMapLabel
      ? [
          {
            id: 'sitemap',
            label: siteMapLabel,
            path: '/sitemap/',
            description: describeLink(siteMapLabel, 'page'),
          },
        ]
      : []),
    {
      id: 'contact',
      label: contactLabel,
      path: '#contact',
      description: describeLink(contactLabel, 'section'),
    },
  ];
}

export function getContactLinks(contact: BakerySiteSettings['contact']): {
  phone: string | null;
  email: string | null;
} {
  return {
    phone: contact.phone_href || null,
    email: contact.email ? `mailto:${contact.email}` : null,
  };
}

export function getFooterLogoPresentation(
  logo: BakeryImage | null,
): FooterLogoPresentation | null {
  const rendition = logo?.meta.rendition;
  if (!logo || !rendition) {
    return null;
  }

  return {
    src: rendition.full_url || rendition.url,
    alt: rendition.alt || logo.title,
    width: rendition.width,
    height: rendition.height,
  };
}

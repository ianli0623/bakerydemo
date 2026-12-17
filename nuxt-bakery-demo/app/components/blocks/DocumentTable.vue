<script setup lang="ts">
import type { BakeryDocumentTableBlock } from '#shared/types/bakery';
import {
  getDocumentRowAnchor,
  getLinkPresentation,
} from '~/utils/stream-field';

const props = defineProps<{
  value: BakeryDocumentTableBlock['value'];
}>();

const { t } = useI18n();
const localePath = useLocalePath();
const documentRows = computed(() =>
  props.value.rows.map((row) => {
    let documentLink: { href: string; newTab: boolean } | null = null;
    if (row.link && row.link.kind !== 'disabled') {
      const link = getLinkPresentation(row.link, (path) => localePath(path));
      if (link.kind === 'internal')
        documentLink = { href: link.to, newTab: false };
      if (link.kind === 'external')
        documentLink = { href: link.href, newTab: link.newTab };
    }
    return { ...row, documentLink };
  }),
);
</script>

<template>
  <section
    :id="value.anchor_id || undefined"
    class="content-section document-section"
  >
    <h2 v-if="value.heading" class="section-title">
      {{ value.heading }}
    </h2>

    <div class="document-table-wrap document-table-wrap--files">
      <table class="document-table document-table--files">
        <caption>
          {{
            value.caption || value.heading
          }}
        </caption>
        <thead>
          <tr>
            <th scope="col">{{ t('documents.number') }}</th>
            <th scope="col">{{ t('documents.title') }}</th>
            <th scope="col">{{ t('documents.summary') }}</th>
            <th scope="col">{{ t('documents.status') }}</th>
            <th scope="col">{{ t('documents.link') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="(row, index) in documentRows"
            :key="`${row.number}-${row.title}-${index}`"
            :id="getDocumentRowAnchor(row.number)"
          >
            <td :data-label="t('documents.number')">{{ row.number }}</td>
            <th scope="row" :data-label="t('documents.title')">
              {{ row.title }}
            </th>
            <td :data-label="t('documents.summary')">{{ row.summary }}</td>
            <td :data-label="t('documents.status')">
              {{ row.status || '—' }}
            </td>
            <td :data-label="t('documents.link')">
              <a
                v-if="row.documentLink"
                :href="row.documentLink.href"
                :target="row.documentLink.newTab ? '_blank' : undefined"
                :rel="
                  row.documentLink.newTab ? 'noopener noreferrer' : undefined
                "
                :aria-label="`${t('documents.view')}: ${row.title}${row.documentLink.newTab ? t('documents.newTab') : ''}`"
                class="document-file-link"
              >
                {{ t('documents.view') }}
                <svg
                  v-if="row.documentLink.newTab"
                  aria-hidden="true"
                  viewBox="0 0 16 16"
                  width="14"
                  height="14"
                  fill="none"
                >
                  <path
                    d="M9 3h4v4M13 3 7 9M7 4H3v9h9V9"
                    stroke="currentColor"
                    stroke-width="1.4"
                    stroke-linecap="round"
                    stroke-linejoin="round"
                  />
                </svg>
              </a>
              <span v-else>—</span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>

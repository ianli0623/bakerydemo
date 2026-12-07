<script setup lang="ts">
import type { BakeryOrganizationTableBlock } from '#shared/types/bakery';
import ContentLink from './ContentLink.vue';

const props = defineProps<{ value: BakeryOrganizationTableBlock['value'] }>();
const { t } = useI18n();
const unitLabel = computed(() =>
  t(
    props.value.kind === 'bodies'
      ? 'organizations.bodyName'
      : 'organizations.labName',
  ),
);
const dateLabel = (date: string) => date.replaceAll('-', '/');
</script>

<template>
  <section :id="value.anchor_id" class="content-section organization-section">
    <h2 class="section-title">{{ value.heading }}</h2>
    <div class="document-table-wrap">
      <table class="document-table organization-table">
        <caption>
          {{
            value.heading
          }}
        </caption>
        <thead>
          <tr>
            <th scope="col">{{ t('organizations.number') }}</th>
            <th scope="col">{{ t('organizations.organization') }}</th>
            <th scope="col">{{ unitLabel }}</th>
            <th scope="col">{{ t('organizations.period') }}</th>
            <th scope="col">{{ t('organizations.contact') }}</th>
            <th scope="col">{{ t('organizations.phone') }}</th>
            <th scope="col">{{ t('organizations.email') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="(row, index) in value.rows"
            :key="`${row.accreditation_number}-${index}`"
          >
            <th scope="row" :data-label="t('organizations.number')">
              <ContentLink
                v-if="row.accreditation_url"
                :link="{
                  label: row.accreditation_number,
                  kind: 'external',
                  href: row.accreditation_url,
                  new_tab: true,
                }"
              />
              <span v-else>{{ row.accreditation_number }}</span>
            </th>
            <td :data-label="t('organizations.organization')">
              {{ row.organization }}
            </td>
            <td :data-label="unitLabel">{{ row.unit_name }}</td>
            <td :data-label="t('organizations.period')">
              <time :datetime="row.valid_from">{{
                dateLabel(row.valid_from)
              }}</time
              ><br />~<time :datetime="row.valid_until">{{
                dateLabel(row.valid_until)
              }}</time>
            </td>
            <td :data-label="t('organizations.contact')">{{ row.contact }}</td>
            <td :data-label="t('organizations.phone')">
              <div v-for="(phone, phoneIndex) in row.phones" :key="phoneIndex">
                {{ phone }}
              </div>
            </td>
            <td :data-label="t('organizations.email')">
              <a v-if="row.email" :href="`mailto:${row.email}`">{{
                row.email
              }}</a>
            </td>
          </tr>
          <tr v-if="!value.rows.length">
            <td colspan="7" class="organization-table__empty">
              {{ t('organizations.empty') }}
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>

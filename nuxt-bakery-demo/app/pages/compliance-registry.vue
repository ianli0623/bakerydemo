<script setup lang="ts">
import ComplianceRegistry from '~/components/ComplianceRegistry.vue';
const { t } = useI18n();
useSeoMeta({
  title: () => t('complianceRegistry.title'),
  description: () => t('complianceRegistry.introduction'),
});
</script>

<template>
  <main id="main-content" class="page-container registry-page">
    <header class="registry-hero">
      <p class="section-kicker">SEMI E187 COMPLIANCE</p>
      <h1>{{ t('complianceRegistry.title') }}</h1>
      <p>{{ t('complianceRegistry.introduction') }}</p>
    </header>
    <ComplianceRegistry />
  </main>
</template>

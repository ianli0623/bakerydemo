import { defineEventHandler, getQuery } from 'h3';
import type { BakeryNewsList } from '#shared/types/bakery';
import { fetchBakery } from '../../utils/bakery.ts';
import { getBakeryLocale } from '../../utils/bakery-locale.ts';

export default defineEventHandler(async (event): Promise<BakeryNewsList> => {
  const query = getQuery(event);
  return fetchBakery<BakeryNewsList>(event, '/api/v2/news/', {
    locale: getBakeryLocale(event),
    page: typeof query.page === 'string' ? query.page : '1',
  });
});

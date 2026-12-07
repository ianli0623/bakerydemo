import re

from django.core.exceptions import ObjectDoesNotExist
from django.core.paginator import Paginator
from django.http import Http404, JsonResponse
from django.views.decorators.http import require_GET
from wagtail.models import Site

from .i18n import (
    DEFAULT_LOCALE,
    TranslationUnavailable,
    UnsupportedLocale,
    resolve_locale,
    translated_page,
)
from .models import BilingualNews, SiteSettings
from .news_content import legacy_news_entries, serialize_news


@require_GET
def public_news(request):
    site = Site.find_for_request(request)
    if site is None:
        raise Http404
    locale_code = request.GET.get("locale", DEFAULT_LOCALE)
    try:
        locale = resolve_locale(locale_code)
        translated_page(site.root_page.specific, locale)
    except UnsupportedLocale as error:
        return JsonResponse({"error": str(error)}, status=400)
    except (ObjectDoesNotExist, TranslationUnavailable) as error:
        raise Http404 from error
    unified = SiteSettings.objects.filter(site=site, unified_news_enabled=True).exists()
    if unified:
        items = BilingualNews.objects.filter(site=site, live=True).select_related(
            "site__root_page", "internal_page_zh__locale", "internal_page_en__locale"
        )
    else:
        items = sorted(
            legacy_news_entries(site, locale),
            key=lambda item: item["date"],
            reverse=True,
        )
    raw_page = request.GET.get("page", "1")
    number = int(raw_page) if re.fullmatch(r"[1-9][0-9]{0,8}", raw_page) else 1
    paginator = Paginator(items, 15)
    page = paginator.get_page(number)
    result = [
        serialize_news(item, locale_code)
        if unified
        else {key: value for key, value in item.items() if key != "legacy"}
        for item in page.object_list
    ]
    return JsonResponse(
        {
            "source": "unified" if unified else "legacy",
            "items": result,
            "total_count": paginator.count,
            "page": page.number,
            "page_size": 15,
            "total_pages": paginator.num_pages,
        }
    )

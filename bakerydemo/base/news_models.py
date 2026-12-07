import re
from urllib.parse import urlsplit

from django.contrib.contenttypes.fields import GenericRelation
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from wagtail.admin.panels import FieldPanel, MultiFieldPanel
from wagtail.models import DraftStateMixin, Page, RevisionMixin

from .link_validation import HTTP_SCHEMES, validate_external_url
from .news_forms import BilingualNewsForm


class BilingualNews(DraftStateMixin, RevisionMixin, models.Model):
    live = models.BooleanField("已發布", default=False, editable=False)
    site = models.ForeignKey(
        "wagtailcore.Site", verbose_name="所屬網站", on_delete=models.CASCADE
    )
    date = models.DateField("消息日期", default=timezone.localdate)
    title_zh = models.CharField("中文標題", max_length=500, blank=True)
    title_en = models.CharField("英文標題", max_length=500, blank=True)
    category_zh = models.CharField("中文分類", max_length=100, blank=True)
    category_en = models.CharField("英文分類", max_length=100, blank=True)
    internal_page_zh = models.ForeignKey(
        "wagtailcore.Page",
        verbose_name="中文站內頁面",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    internal_page_en = models.ForeignKey(
        "wagtailcore.Page",
        verbose_name="英文站內頁面",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    external_url_zh = models.CharField("中文外部網址", max_length=2000, blank=True)
    external_url_en = models.CharField("英文外部網址", max_length=2000, blank=True)
    fragment_zh = models.CharField("中文頁面錨點", max_length=100, blank=True)
    fragment_en = models.CharField("英文頁面錨點", max_length=100, blank=True)
    legacy_key = models.CharField(
        max_length=64, blank=True, null=True, unique=True, editable=False
    )
    legacy_sources = models.JSONField(default=list, blank=True, editable=False)
    revisions = GenericRelation(
        "wagtailcore.Revision",
        content_type_field="base_content_type",
        object_id_field="object_id",
        related_query_name="bilingual_news",
        for_concrete_model=False,
    )
    base_form_class = BilingualNewsForm

    panels = [
        MultiFieldPanel([FieldPanel("site"), FieldPanel("date")], heading="共用設定"),
        MultiFieldPanel(
            [
                FieldPanel("title_zh"),
                FieldPanel("category_zh"),
                FieldPanel("internal_page_zh"),
                FieldPanel("external_url_zh"),
                FieldPanel("fragment_zh"),
            ],
            heading="中文消息",
        ),
        MultiFieldPanel(
            [
                FieldPanel("title_en"),
                FieldPanel("category_en"),
                FieldPanel("internal_page_en"),
                FieldPanel("external_url_en"),
                FieldPanel("fragment_en"),
            ],
            heading="英文消息",
        ),
    ]

    def __str__(self):
        return self.title_zh or self.title_en or "未命名消息（草稿）"

    def publication_status(self):
        if self.live:
            return "已發布（另有草稿）" if self.has_unpublished_changes else "已發布"
        return "草稿"

    publication_status.short_description = "發布狀態"

    def clean(self):
        super().clean()
        errors = {}
        for lang in ("zh", "en"):
            page = getattr(self, f"internal_page_{lang}")
            url = getattr(self, f"external_url_{lang}").strip()
            fragment = getattr(self, f"fragment_{lang}").strip()
            if page and url:
                errors[f"external_url_{lang}"] = "站內頁面與外部網址只能擇一設定。"
            if url:
                try:
                    normalized = validate_external_url(url)
                    if urlsplit(normalized).scheme.lower() not in HTTP_SCHEMES:
                        raise ValueError
                except ValueError:
                    errors[f"external_url_{lang}"] = (
                        "請填寫完整的 http:// 或 https:// 新聞網址。"
                    )
            if fragment and (
                not page or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", fragment)
            ):
                errors[f"fragment_{lang}"] = (
                    "請選擇站內頁面，錨點須以英文字母開頭，僅能含英文字母、數字、連字號或底線。"
                )
        if errors:
            raise ValidationError(errors)

    def page_is_public_for_language(self, page, language):
        return bool(
            page
            and page.live
            and page.specific._meta.model_name in ("homepage", "standardpage")
            and page.locale.language_code == language
            and not page.get_view_restrictions().exists()
            and Page.objects.descendant_of(self.site.root_page, inclusive=True)
            .filter(translation_key=page.translation_key)
            .exists()
        )

    def validate_for_publication(self):
        self.full_clean()
        errors = {}
        for lang, language in (("zh", "zh-hant"), ("en", "en")):
            for name in (f"title_{lang}", f"category_{lang}"):
                if not getattr(self, name).strip():
                    errors[name] = "中英文消息填寫完整後才能一起發布。"
            page = getattr(self, f"internal_page_{lang}")
            if page:
                if not self.page_is_public_for_language(page, language):
                    errors[f"internal_page_{lang}"] = (
                        "請選擇此網站對應語系的已發布公開首頁或標準內容頁。"
                    )
            elif not getattr(self, f"external_url_{lang}").strip():
                errors[f"external_url_{lang}"] = "請設定此語系的站內頁面或外部網址。"
        if errors:
            raise ValidationError(errors)

    def publish(self, revision, **kwargs):
        revision.as_object().validate_for_publication()
        return super().publish(revision, **kwargs)

    class Meta:
        verbose_name = "最新消息"
        verbose_name_plural = "最新消息"
        ordering = ["-date", "-pk"]

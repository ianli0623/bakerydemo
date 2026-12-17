import re
from urllib.parse import urlsplit

from django.core.exceptions import ValidationError
from wagtail.blocks import (
    CharBlock,
    ChoiceBlock,
    DateBlock,
    EmailBlock,
    ListBlock,
    PageChooserBlock,
    RegexBlock,
    RichTextBlock,
    StreamBlock,
    StructBlock,
    StructBlockValidationError,
    TextBlock,
)
from wagtail.embeds.blocks import EmbedBlock
from wagtail.images.blocks import ImageChooserBlock

from .block_preview import BlockStylePreviewMixin
from .card_dates import split_legacy_card_date
from .link_validation import HTTP_SCHEMES, validate_external_url


def get_image_api_representation(image, filter_spec=None):
    """
    Build the API representation for an image used in a StreamField block.

    When ``filter_spec`` is provided, also serialise a ``meta.rendition`` with
    the details of the rendered image (same keys as ``ImageRenditionField``).
    """
    representation = {
        "id": image.pk,
        "title": image.title,
        "meta": {
            "type": type(image)._meta.label,
            "download_url": image.file.url,
        },
    }
    if filter_spec:
        rendition = image.get_rendition(filter_spec)
        representation["meta"]["rendition"] = {
            "url": rendition.url,
            "full_url": rendition.full_url,
            "width": rendition.width,
            "height": rendition.height,
            "alt": rendition.alt,
        }
    return representation


class HeroSlideBlock(BlockStylePreviewMixin, StructBlock):
    preview_kind = "hero"

    image = ImageChooserBlock(label="輪播圖片", required=True)
    alt_text = CharBlock(
        label="圖片替代文字",
        required=True,
        max_length=500,
        help_text="請寫出圖片傳達的內容；圖片含文字時，需包含完整文字。",
    )

    def get_api_representation(self, value, context=None):
        image = value.get("image")
        return {
            "image": get_image_api_representation(image, "max-2100x749")
            if image
            else None,
            "alt_text": value.get("alt_text", ""),
        }

    class Meta:
        icon = "image"
        label = "輪播圖片"
        label_format = "{alt_text}"
        description = "首頁輪播圖片及供輔助工具讀取的圖片替代文字。"


class ContentLinkBlock(StructBlock):
    label = CharBlock(
        label="連結文字",
        required=False,
        help_text="不需要連結時請留空；設定連結目標時才需要填寫。",
    )
    internal_page = PageChooserBlock(
        label="站內頁面",
        required=False,
        help_text="選擇本站頁面；與外部網址擇一設定。",
    )
    external_url = CharBlock(
        label="外部網址",
        required=False,
        help_text="請填寫完整網址；使用外部網址時，請清除站內頁面及頁面錨點。",
    )
    fragment = CharBlock(
        label="頁面錨點",
        required=False,
        help_text="跳到站內頁面的指定區塊，不需加 #；只開啟整頁時請留空。",
    )

    class Meta:
        label = "連結"

    fragment_pattern = re.compile(r"[A-Za-z][A-Za-z0-9_-]*\Z")

    def clean(self, value):
        cleaned = super().clean(value)
        if not cleaned:
            return cleaned
        errors = {}
        label = cleaned["label"].strip()
        internal_page = cleaned["internal_page"]
        external_url = cleaned["external_url"].strip()
        fragment = cleaned["fragment"].strip()
        if (internal_page or external_url or fragment) and not label:
            errors["label"] = ValidationError("設定連結目標時必須填寫連結文字。")
        if internal_page and external_url:
            destination_error = ValidationError("站內頁面與外部網址只能擇一設定。")
            errors["internal_page"] = destination_error
            errors["external_url"] = destination_error
        if external_url:
            try:
                validate_external_url(external_url)
            except ValueError:
                errors["external_url"] = ValidationError(
                    "請填寫完整的 http://、https://、mailto: 或 tel: 網址。"
                )
        if fragment and not internal_page:
            errors["fragment"] = ValidationError("請先選擇站內頁面，再填寫頁面錨點。")
        elif fragment and not self.fragment_pattern.fullmatch(fragment):
            errors["fragment"] = ValidationError(
                "頁面錨點須以英文字母開頭，且只能包含英文字母、數字、連字號或底線。"
            )
        if errors:
            raise StructBlockValidationError(block_errors=errors)
        return cleaned

    def get_api_representation(self, value, context=None):
        if not value or not value.get("label"):
            return None
        internal_page = value["internal_page"]
        if internal_page and internal_page.url:
            href = urlsplit(internal_page.url).path or "/"
            fragment = value["fragment"].strip()
            if fragment:
                href = f"{href}#{fragment}"
            return {
                "label": value["label"],
                "kind": "internal",
                "href": href,
                "new_tab": False,
            }

        external_url = value["external_url"]
        if external_url:
            try:
                external_url = validate_external_url(external_url)
            except ValueError:
                external_url = ""
            if external_url:
                scheme = urlsplit(external_url).scheme.lower()
                return {
                    "label": value["label"],
                    "kind": "external",
                    "href": external_url,
                    "new_tab": scheme in HTTP_SCHEMES,
                }

        return {
            "label": value["label"],
            "kind": "disabled",
            "href": None,
            "new_tab": False,
        }


class CardBlock(StructBlock):
    number = CharBlock(label="編號", required=False)
    date = DateBlock(
        label="日期", required=True, required_on_save=True, format="%Y-%m-%d"
    )
    # Retain stored categories while hiding their editor and public display.
    eyebrow = CharBlock(label="分類標示", required=False)
    title = CharBlock(label="標題", required=True)
    summary = TextBlock(label="摘要", required=True)
    link = ContentLinkBlock(required=False)

    def to_python(self, value):
        return super().to_python(split_legacy_card_date(value))

    def bulk_to_python(self, values):
        return super().bulk_to_python(
            [split_legacy_card_date(value) for value in values]
        )

    def normalize(self, value):
        normalized = super().normalize(split_legacy_card_date(value))
        return self._to_struct_value(
            {
                **normalized,
                "date": self.child_blocks["date"].to_python(normalized.get("date")),
            }
        )

    class Meta:
        label = "卡片項目"
        form_template = "base/blocks/card_item_form.html"


class CardGridBlock(BlockStylePreviewMixin, StructBlock):
    preview_kind = "cards"

    eyebrow = CharBlock(label="分類標示", required=False)
    heading = CharBlock(label="區塊標題", required=True)
    introduction = TextBlock(label="區塊說明", required=False)
    display_mode = ChoiceBlock(
        label="顯示方式",
        choices=[("cards", "卡片排列"), ("news_list", "消息列表")],
        default="cards",
        help_text="消息列表顯示日期、標題及浮動摘要；欄數只適用於卡片排列。",
    )
    content_source = ChoiceBlock(
        label="消息列表內容來源",
        choices=[("local", "本區塊卡片項目"), ("site_news", "網站雙語消息來源")],
        default="local",
        form_attrs={"hidden": True},
        help_text="一般請使用本區塊卡片項目。網站雙語消息來源僅供已啟用統一雙語消息的網站使用。",
    )
    layout = ChoiceBlock(
        label="欄數",
        choices=[
            ("two", "兩欄"),
            ("three", "三欄"),
            ("four", "四欄"),
        ],
        default="three",
    )
    cards = ListBlock(CardBlock(), label="卡片項目", min_num=1)

    # Keep the stored field compatible while temporarily fixing the source to
    # this block's cards, including pages saved with the older website source.
    def get_form_state(self, value):
        state = super().get_form_state(value)
        state["content_source"] = self.child_blocks["content_source"].get_form_state(
            "local"
        )
        return state

    def clean(self, value):
        return super().clean({**value, "content_source": "local"})

    def get_api_representation(self, value, context=None):
        result = super().get_api_representation(value, context=context)
        result["content_source"] = "local"
        if value.get("display_mode") != "news_list":
            return result
        from wagtail.models import Site

        from .news_content import public_page_link

        request = (context or {}).get("request")
        site = Site.find_for_request(request) if request else None
        for card, serialized in zip(value["cards"], result["cards"], strict=True):
            raw_link = card.get("link")
            link = serialized.get("link")
            if not raw_link or not link:
                continue
            page = raw_link.get("internal_page")
            if page:
                href = (
                    public_page_link(
                        page,
                        site,
                        page.locale.language_code,
                        raw_link.get("fragment", "").strip(),
                    )
                    if site
                    else None
                )
                link.update(
                    kind="internal" if href else "disabled", href=href, new_tab=False
                )
            elif (
                link["kind"] == "external"
                and urlsplit(link["href"]).scheme.lower() not in HTTP_SCHEMES
            ):
                link.update(kind="disabled", href=None, new_tab=False)
        return result

    def get_context(self, value, parent_context=None):
        context = super().get_context(value, parent_context=parent_context)
        if value.get("display_mode") == "news_list":
            context["message_cards"] = self.get_api_representation(
                value, context=parent_context
            )["cards"]
        return context

    class Meta:
        icon = "grip"
        label = "卡片列表"
        template = "blocks/card_grid.html"
        form_template = "base/blocks/card_grid_form.html"
        description = "含標題的卡片列表，可設定各項目的連結與排列順序。"


class StandardPageCardGridBlock(CardGridBlock):
    resource_section = ChoiceBlock(
        label="導入資源顯示位置",
        choices=[("documents", "制度文件"), ("technical", "驗證流程與技術指南")],
        default="documents",
        help_text="僅適用於導入資源頁的附加卡片列表；其他頁面不受影響。",
    )


class DocumentRowBlock(StructBlock):
    number = CharBlock(label="編號", required=True)
    title = CharBlock(label="文件名稱", required=True)
    summary = TextBlock(label="規範重點", required=True)
    status = CharBlock(label="文件狀態", required=True)
    link = ContentLinkBlock(required=False)

    class Meta:
        label = "文件資料列"


class DocumentTableBlock(BlockStylePreviewMixin, StructBlock):
    preview_kind = "documents"

    heading = CharBlock(label="區塊標題", required=True)
    caption = CharBlock(label="表格說明", required=False)
    anchor_id = RegexBlock(
        r"[A-Za-z][A-Za-z0-9_-]*\Z",
        label="頁面錨點",
        help_text="以英文字母開頭，僅含英文字母、數字、連字號或底線，不需加 #。",
        error_messages={
            "invalid": "頁面錨點須以英文字母開頭，且只能包含英文字母、數字、連字號或底線。"
        },
    )
    rows = ListBlock(DocumentRowBlock(), label="文件資料列", min_num=1)

    def get_context(self, value, parent_context=None):
        context = super().get_context(value, parent_context=parent_context)
        context["document_rows"] = self.get_api_representation(
            value, context=parent_context
        )["rows"]
        return context

    class Meta:
        label = "文件表格"
        icon = "list-ul"
        template = "blocks/document_table.html"
        description = "以表格顯示編號、文件名稱、規範重點、文件狀態與獨立的文件連結。"


class ProcessStepBlock(StructBlock):
    number = CharBlock(label="步驟編號", required=True)
    title = CharBlock(label="步驟標題", required=True)
    summary = TextBlock(label="步驟說明", required=True)
    checklist = ListBlock(CharBlock(label="檢查項目"), label="檢查清單", required=False)
    resource_links = ListBlock(ContentLinkBlock(), label="相關資源連結", required=False)

    class Meta:
        label = "流程步驟項目"


class ProcessStepsBlock(BlockStylePreviewMixin, StructBlock):
    preview_kind = "process"

    heading = CharBlock(label="區塊標題", required=True)
    introduction = TextBlock(label="流程簡介", required=False)
    steps = ListBlock(ProcessStepBlock(), label="步驟列表", min_num=1)

    class Meta:
        label = "流程步驟"
        icon = "list-ol"
        template = "blocks/process_steps.html"
        description = "依序顯示流程步驟、檢查清單及相關資源連結。"


class OrganizationRowBlock(StructBlock):
    accreditation_number = RegexBlock(r"^[0-9]+$", label="TAF 認證編號")
    accreditation_url = CharBlock(label="TAF 認證連結", required=False)
    organization = CharBlock(label="機構名稱")
    unit_name = CharBlock(label="驗證機構／實驗室名稱")
    valid_from = DateBlock(label="認證有效起日")
    valid_until = DateBlock(label="認證有效迄日")
    contact = CharBlock(label="聯絡人")
    phones = ListBlock(CharBlock(label="電話"), label="連絡電話", min_num=1)
    email = EmailBlock(label="電子郵件", required=False)

    def clean(self, value):
        cleaned = super().clean(value)
        errors = {}
        url = cleaned["accreditation_url"].strip()
        if url:
            try:
                url = validate_external_url(url)
                if urlsplit(url).scheme not in HTTP_SCHEMES:
                    raise ValueError
            except ValueError:
                errors["accreditation_url"] = ValidationError(
                    "TAF 連結請使用完整的 http:// 或 https:// 網址。"
                )
        if cleaned["valid_until"] < cleaned["valid_from"]:
            errors["valid_until"] = ValidationError("有效迄日不可早於有效起日。")
        if errors:
            raise StructBlockValidationError(block_errors=errors)
        cleaned["accreditation_url"] = url
        return cleaned

    class Meta:
        label = "機構資料"
        label_format = "{accreditation_number}：{organization}"


class OrganizationTableBlock(BlockStylePreviewMixin, StructBlock):
    preview_kind = "organizations"

    kind = ChoiceBlock(
        choices=[("bodies", "合格驗證機構"), ("labs", "合格檢測實驗室")],
        label="表格類型",
    )
    heading = CharBlock(label="表格標題")
    anchor_id = RegexBlock(r"^[A-Za-z][A-Za-z0-9_-]*$", label="頁面錨點")
    rows = ListBlock(
        OrganizationRowBlock(), label="機構資料列", required=False, min_num=0
    )

    class Meta:
        label = "驗證機構／實驗室名單表格"
        icon = "table"
        template = "blocks/organization_table.html"
        description = "顯示驗證機構或實驗室的認證資料與聯絡資訊。"


class FaqItemBlock(StructBlock):
    question = CharBlock(label="問題", required=True)
    answer = RichTextBlock(
        label="答案", required=True, features=["bold", "italic", "link", "ol", "ul"]
    )
    source = CharBlock(label="規範出處", required=False)

    def get_api_representation(self, value, context=None):
        from .faq_api import render_faq_answer

        data = super().get_api_representation(value, context)
        data["answer"] = render_faq_answer(value["answer"], context)
        return data

    class Meta:
        label = "問答"
        label_format = "{question}"


class FaqCategoryBlock(StructBlock):
    title = CharBlock(label="分類名稱", required=True)
    items = ListBlock(FaqItemBlock(), label="問題列表", min_num=1)

    class Meta:
        label = "問答分類"
        label_format = "{title}"


class FaqGroupsBlock(BlockStylePreviewMixin, StructBlock):
    preview_kind = "faq"

    heading = CharBlock(label="區塊標題", required=True)
    categories = ListBlock(FaqCategoryBlock(), label="分類列表", min_num=1)

    class Meta:
        label = "常見問答"
        icon = "help"
        template = "blocks/faq_groups.html"
        description = "依分類顯示可展開的問題、答案及規範出處。"


class MetadataPairBlock(StructBlock):
    label = CharBlock(label="資訊名稱", required=True)
    value = CharBlock(label="資訊內容", required=True)

    class Meta:
        label = "案例資訊"


class SecurityControlBlock(StructBlock):
    title = CharBlock(label="措施標題", required=True)
    summary = TextBlock(label="措施說明", required=True)

    class Meta:
        label = "資安措施"


class CaseStudyBlock(BlockStylePreviewMixin, StructBlock):
    preview_kind = "case"

    case_label = CharBlock(label="案例分類", required=True)
    company = CharBlock(label="廠商名稱", required=True)
    product = CharBlock(label="產品名稱", required=True)
    certification_status = CharBlock(label="驗證狀態", required=True)
    summary = TextBlock(label="案例摘要", required=True)
    metadata = ListBlock(MetadataPairBlock(), label="案例資訊", min_num=1)
    equipment_image = ImageChooserBlock(label="設備圖片", required=True)
    equipment_caption = CharBlock(label="設備圖片說明", required=False)
    challenge_heading = CharBlock(label="挑戰標題", required=True)
    challenge = RichTextBlock(label="挑戰內容", required=True)
    solution_heading = CharBlock(label="解決方案標題", required=True)
    solution = RichTextBlock(label="解決方案內容", required=True)
    security_controls_heading = CharBlock(label="資安措施標題", required=True)
    security_controls = ListBlock(
        SecurityControlBlock(), label="資安措施列表", min_num=1
    )
    outcome_image = ImageChooserBlock(label="成果圖片", required=True)
    outcome_caption = CharBlock(label="成果圖片說明", required=False)

    def get_api_representation(self, value, context=None):
        data = super().get_api_representation(value, context)
        data["equipment_image"] = get_image_api_representation(
            value["equipment_image"], "max-1200x800"
        )
        data["outcome_image"] = get_image_api_representation(
            value["outcome_image"], "max-1200x800"
        )
        return data

    class Meta:
        label = "應用案例"
        icon = "doc-full"
        template = "blocks/case_study.html"
        description = "展示設備導入與驗證案例、挑戰、解決方案及資安措施。"


class CaptionedImageBlock(BlockStylePreviewMixin, StructBlock):
    """
    Custom `StructBlock` for utilizing images with associated caption and
    attribution data
    """

    preview_kind = "image"

    image = ImageChooserBlock(label="圖片", required=True)
    caption = CharBlock(label="圖片說明", required=False)
    attribution = CharBlock(label="圖片來源", required=False)

    def get_api_representation(self, value, context=None):
        data = super().get_api_representation(value, context)
        data["image"] = get_image_api_representation(value["image"], "fill-600x338")
        return data

    class Meta:
        label = "圖片區塊"
        icon = "image"
        template = "blocks/captioned_image_block.html"
        description = "顯示圖片，並可加上圖片說明及來源。"


class HeadingBlock(BlockStylePreviewMixin, StructBlock):
    """
    Custom `StructBlock` that allows the user to select h2 - h4 sizes for headings
    """

    preview_kind = "heading"

    heading_text = CharBlock(label="標題文字", classname="title", required=True)
    size = ChoiceBlock(
        label="標題層級",
        choices=[
            ("h2", "第二層標題（H2）"),
            ("h3", "第三層標題（H3）"),
            ("h4", "第四層標題（H4）"),
        ],
        blank=True,
        required=False,
    )

    class Meta:
        label = "標題區塊"
        icon = "title"
        template = "blocks/heading_block.html"
        preview_value = {"heading_text": "標準導入資源專區", "size": "h2"}
        description = "依內容層級設定第二、第三或第四層標題。"


class ThemeSettingsBlock(StructBlock):
    theme = ChoiceBlock(
        label="配色樣式",
        choices=[
            ("default", "預設"),
            ("highlight", "強調"),
        ],
        required=False,
        default="default",
    )
    text_size = ChoiceBlock(
        label="文字大小",
        choices=[
            ("default", "預設"),
            ("large", "大字"),
        ],
        required=False,
        default="default",
    )

    class Meta:
        label = "引用樣式"
        icon = "cog"


class BlockQuote(BlockStylePreviewMixin, StructBlock):
    """
    Custom `StructBlock` that allows the user to attribute a quote to the author
    """

    preview_kind = "quote"

    text = TextBlock(label="引用內容")
    attribute_name = CharBlock(blank=True, required=False, label="出處或作者")
    settings = ThemeSettingsBlock(label="引用樣式", collapsed=True)

    class Meta:
        label = "引用文字"
        icon = "openquote"
        template = "blocks/blockquote.html"
        preview_value = {
            "text": "以一致的資安標準，建立半導體供應鏈的信任基礎。",
            "attribute_name": "引言出處示範",
        }
        description = "顯示引言，並可註明出處或作者與調整樣式。"


class ParagraphBlock(BlockStylePreviewMixin, RichTextBlock):
    preview_kind = "paragraph"

    class Meta:
        label = "段落區塊"
        icon = "pilcrow"
        template = "blocks/paragraph_block.html"
        description = "編輯可包含粗體、清單及連結的段落內容。"


class MediaEmbedBlock(BlockStylePreviewMixin, EmbedBlock):
    preview_kind = "embed"

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("help_text", "請輸入影片或其他支援嵌入服務的完整網址。")
        super().__init__(*args, **kwargs)

    class Meta:
        label = "嵌入媒體"
        icon = "media"
        template = "blocks/embed_block.html"
        description = "以網址嵌入影片或其他媒體；預覽僅顯示樣式示意。"


# StreamBlocks
class BaseStreamBlock(StreamBlock):
    """
    Define the custom blocks that `StreamField` will utilize
    """

    heading_block = HeadingBlock()
    paragraph_block = ParagraphBlock()
    image_block = CaptionedImageBlock()
    block_quote = BlockQuote()
    card_grid = CardGridBlock()
    document_table = DocumentTableBlock()
    process_steps = ProcessStepsBlock()
    case_study = CaseStudyBlock()
    embed_block = MediaEmbedBlock()


class StandardPageStreamBlock(BaseStreamBlock):
    card_grid = StandardPageCardGridBlock()
    faq_groups = FaqGroupsBlock()
    organization_table = OrganizationTableBlock()

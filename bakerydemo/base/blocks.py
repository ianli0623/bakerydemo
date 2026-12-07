import re
from urllib.parse import urlsplit

from django.core.exceptions import ValidationError
from django.utils.functional import cached_property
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
from wagtail.images import get_image_model
from wagtail.images.blocks import ImageChooserBlock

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


class HeroSlideBlock(StructBlock):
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
    number = CharBlock(label="編號／日期", required=False)
    eyebrow = CharBlock(label="分類標示", required=False)
    title = CharBlock(label="標題", required=True)
    summary = TextBlock(label="摘要", required=True)
    link = ContentLinkBlock(required=False)

    class Meta:
        label = "卡片項目"


class CardGridBlock(StructBlock):
    eyebrow = CharBlock(label="分類標示", required=False)
    heading = CharBlock(label="區塊標題", required=True)
    introduction = TextBlock(label="區塊說明", required=False)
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

    class Meta:
        icon = "grip"
        label = "卡片列表"
        template = "blocks/card_grid.html"
        description = "含標題的卡片列表，可設定各項目的連結與排列順序。"


class DocumentRowBlock(StructBlock):
    number = CharBlock(required=True)
    title = CharBlock(required=True)
    summary = TextBlock(required=True)
    status = CharBlock(required=True)
    link = ContentLinkBlock(required=False)


class DocumentTableBlock(StructBlock):
    heading = CharBlock(required=True)
    caption = CharBlock(required=False)
    anchor_id = RegexBlock(
        r"[A-Za-z][A-Za-z0-9_-]*\Z",
        error_messages={
            "invalid": "Use letters, numbers, hyphens, and underscores only."
        },
    )
    rows = ListBlock(DocumentRowBlock(), min_num=1)

    class Meta:
        icon = "list-ul"
        template = "blocks/document_table.html"
        description = "A titled table of documents and optional links"


class ProcessStepBlock(StructBlock):
    number = CharBlock(required=True)
    title = CharBlock(required=True)
    summary = TextBlock(required=True)
    checklist = ListBlock(CharBlock(), required=False)
    resource_links = ListBlock(ContentLinkBlock(), required=False)


class ProcessStepsBlock(StructBlock):
    heading = CharBlock(required=True)
    introduction = TextBlock(required=False)
    steps = ListBlock(ProcessStepBlock(), min_num=1)

    class Meta:
        icon = "list-ol"
        template = "blocks/process_steps.html"
        description = "An ordered process with checklists and resource links"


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


class OrganizationTableBlock(StructBlock):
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


class FaqGroupsBlock(StructBlock):
    heading = CharBlock(label="區塊標題", required=True)
    categories = ListBlock(FaqCategoryBlock(), label="分類列表", min_num=1)

    class Meta:
        label = "常見問答"
        icon = "help"
        template = "blocks/faq_groups.html"


class MetadataPairBlock(StructBlock):
    label = CharBlock(required=True)
    value = CharBlock(required=True)


class SecurityControlBlock(StructBlock):
    title = CharBlock(required=True)
    summary = TextBlock(required=True)


class CaseStudyBlock(StructBlock):
    case_label = CharBlock(required=True)
    company = CharBlock(required=True)
    product = CharBlock(required=True)
    certification_status = CharBlock(required=True)
    summary = TextBlock(required=True)
    metadata = ListBlock(MetadataPairBlock(), min_num=1)
    equipment_image = ImageChooserBlock(required=True)
    equipment_caption = CharBlock(required=False)
    challenge_heading = CharBlock(required=True)
    challenge = RichTextBlock(required=True)
    solution_heading = CharBlock(required=True)
    solution = RichTextBlock(required=True)
    security_controls_heading = CharBlock(required=True)
    security_controls = ListBlock(SecurityControlBlock(), min_num=1)
    outcome_image = ImageChooserBlock(required=True)
    outcome_caption = CharBlock(required=False)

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
        icon = "doc-full"
        template = "blocks/case_study.html"
        description = "A detailed implementation and certification case study"


class CaptionedImageBlock(StructBlock):
    """
    Custom `StructBlock` for utilizing images with associated caption and
    attribution data
    """

    image = ImageChooserBlock(required=True)
    caption = CharBlock(required=False)
    attribution = CharBlock(required=False)

    @cached_property
    def preview_image(self):
        # Cache the image object for previews to avoid repeated queries
        return get_image_model().objects.last()

    def get_preview_value(self):
        return {
            **self.meta.preview_value,
            "image": self.preview_image,
            "caption": self.preview_image.description,
        }

    def get_api_representation(self, value, context=None):
        data = super().get_api_representation(value, context)
        data["image"] = get_image_api_representation(value["image"], "fill-600x338")
        return data

    class Meta:
        icon = "image"
        template = "blocks/captioned_image_block.html"
        preview_value = {"attribution": "The Wagtail Bakery"}
        description = "An image with optional caption and attribution"


class HeadingBlock(StructBlock):
    """
    Custom `StructBlock` that allows the user to select h2 - h4 sizes for headings
    """

    heading_text = CharBlock(classname="title", required=True)
    size = ChoiceBlock(
        choices=[
            ("h2", "H2"),
            ("h3", "H3"),
            ("h4", "H4"),
        ],
        blank=True,
        required=False,
    )

    class Meta:
        icon = "title"
        template = "blocks/heading_block.html"
        preview_value = {"heading_text": "Healthy bread types", "size": "h2"}
        description = "A heading with level two, three, or four"


class ThemeSettingsBlock(StructBlock):
    theme = ChoiceBlock(
        choices=[
            ("default", "Default"),
            ("highlight", "Highlight"),
        ],
        required=False,
        default="default",
    )
    text_size = ChoiceBlock(
        choices=[
            ("default", "Default"),
            ("large", "Large"),
        ],
        required=False,
        default="default",
    )

    class Meta:
        icon = "cog"
        label_format = "Theme: {theme}, Text size: {text_size}"


class BlockQuote(StructBlock):
    """
    Custom `StructBlock` that allows the user to attribute a quote to the author
    """

    text = TextBlock()
    attribute_name = CharBlock(blank=True, required=False, label="e.g. Mary Berry")
    settings = ThemeSettingsBlock(collapsed=True)

    class Meta:
        icon = "openquote"
        template = "blocks/blockquote.html"
        preview_value = {
            "text": (
                "If you read a lot you're well read / "
                "If you eat a lot you're well bread."
            ),
            "attribute_name": "Willie Wagtail",
        }
        description = "A quote with an optional attribution"


# StreamBlocks
class BaseStreamBlock(StreamBlock):
    """
    Define the custom blocks that `StreamField` will utilize
    """

    heading_block = HeadingBlock()
    paragraph_block = RichTextBlock(
        icon="pilcrow",
        template="blocks/paragraph_block.html",
        preview_value=(
            """
            <h2>Our bread pledge</h2>
            <p>As a bakery, <b>breads</b> have <i>always</i> been in our hearts.
            <a href="https://en.wikipedia.org/wiki/Staple_food">Staple foods</a>
            are essential for society, and – bread is the tastiest of all.
            We love to transform batters and doughs into baked goods with a firm
            dry crust and fluffy center.</p>
            """
        ),
        description="A rich text paragraph",
    )
    image_block = CaptionedImageBlock()
    block_quote = BlockQuote()
    card_grid = CardGridBlock()
    document_table = DocumentTableBlock()
    process_steps = ProcessStepsBlock()
    case_study = CaseStudyBlock()
    embed_block = EmbedBlock(
        help_text="Insert an embed URL e.g https://www.youtube.com/watch?v=SGJFWirQ3ks",
        icon="media",
        template="blocks/embed_block.html",
        preview_template="base/preview/static_embed_block.html",
        preview_value="https://www.youtube.com/watch?v=mwrGSfiB1Mg",
        description="An embedded video or other media",
    )


class StandardPageStreamBlock(BaseStreamBlock):
    faq_groups = FaqGroupsBlock()
    organization_table = OrganizationTableBlock()

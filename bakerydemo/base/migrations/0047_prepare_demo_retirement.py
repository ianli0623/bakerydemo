from django.db import migrations
from django.db.models import Q

DEMO_APPS = ("blog", "breads", "locations", "people", "recipes")
BASE_DEMO_MODELS = (
    "person",
    "gallerypage",
    "formpage",
    "formfield",
    "userapprovaltask",
    "userapprovaltaskstate",
)


def prepare_demo_retirement(apps, schema_editor):
    """Refuse to remove a schema that is still referenced by website content."""
    alias = schema_editor.connection.alias
    ContentType = apps.get_model("contenttypes", "ContentType")
    retired = ContentType.objects.using(alias).filter(
        Q(app_label__in=DEMO_APPS)
        | Q(app_label="base", model__in=BASE_DEMO_MODELS)
    )
    retired_ids = list(retired.values_list("pk", flat=True))
    Page = apps.get_model("wagtailcore", "Page")
    if Page.objects.using(alias).filter(content_type_id__in=retired_ids).exists():
        raise RuntimeError(
            "示範頁型仍有頁面，已停止移除。請先備份並將需保留的頁面轉為標準內容頁，"
            "或明確清理示範頁面後再執行 migration。"
        )
    ReferenceIndex = apps.get_model("wagtailcore", "ReferenceIndex")
    if (
        ReferenceIndex.objects.using(alias)
        .filter(to_content_type_id__in=retired_ids)
        .exclude(content_type_id__in=retired_ids)
        .exists()
    ):
        raise RuntimeError("網站內容仍引用示範資料，已停止移除；請先處理引用。")
    if (
        apps.get_model("base", "UserApprovalTask").objects.using(alias).exists()
        or apps.get_model("base", "UserApprovalTaskState").objects.using(alias).exists()
    ):
        raise RuntimeError("仍有自訂使用者審核任務，已停止移除；請先移轉審核流程。")


class Migration(migrations.Migration):
    dependencies = [
        ("base", "0046_separate_card_date"),
        ("blog", "0016_separate_card_date"),
        ("breads", "0018_separate_card_date"),
        ("locations", "0016_separate_card_date"),
        ("people", "0011_separate_card_date"),
        ("recipes", "0012_separate_card_date"),
    ]

    # A database backup is required for rollback after the following table removals.
    operations = [migrations.RunPython(prepare_demo_retirement)]

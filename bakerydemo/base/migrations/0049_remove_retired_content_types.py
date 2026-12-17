from django.db import migrations
from django.db.models import Q


def remove_retired_content_types(apps, schema_editor):
    ContentType = apps.get_model("contenttypes", "ContentType")
    ContentType.objects.using(schema_editor.connection.alias).filter(
        Q(app_label__in=("blog", "breads", "locations", "people", "recipes"))
        | Q(
            app_label="base",
            model__in=(
                "person",
                "gallerypage",
                "formpage",
                "formfield",
                "userapprovaltask",
                "userapprovaltaskstate",
            ),
        )
    ).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("base", "0048_remove_formpage_image_remove_formpage_page_ptr_and_more"),
        ("blog", "0017_remove_blogpage_image_remove_blogpage_page_ptr_and_more"),
        ("breads", "0019_remove_breadpage_ingredients_and_more"),
        ("locations", "0017_remove_locationpage_image_and_more"),
        ("people", "0012_remove_personpage_image_remove_personpage_location_and_more"),
        ("recipes", "0013_remove_recipepage_page_ptr_and_more"),
    ]

    operations = [migrations.RunPython(remove_retired_content_types)]

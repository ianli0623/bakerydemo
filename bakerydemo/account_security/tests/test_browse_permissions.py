import json
from io import BytesIO
from tempfile import TemporaryDirectory

from bs4 import BeautifulSoup
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.files.base import ContentFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image as PILImage
from wagtail.admin.models import EditingSession
from wagtail.documents import get_document_model
from wagtail.images import get_image_model
from wagtail.models import (
    Collection,
    GroupCollectionPermission,
    GroupPagePermission,
    Page,
    PageSubscription,
    Revision,
    Site,
)
from wagtail.users.models import UserProfile

from bakerydemo.account_security.services import sync_password_change
from bakerydemo.base.models import (
    HomePage,
    LocalizedSiteContent,
    SiteSettings,
    StandardPage,
)


def permission(app, codename):
    return Permission.objects.get(content_type__app_label=app, codename=codename)


class BrowsePermissionsTests(TestCase):
    @classmethod
    def setUpClass(cls):
        media = TemporaryDirectory()
        cls.addClassCleanup(media.cleanup)
        cls.enterClassContext(override_settings(MEDIA_ROOT=media.name))
        super().setUpClass()

    @classmethod
    def setUpTestData(cls):
        cls.admin = get_user_model().objects.create_superuser(
            "browse-admin", "browse-admin@example.com", "Browse-Admin-1!"
        )
        cls.viewer = get_user_model().objects.create_user(
            "browse-reader",
            "browse-reader@example.com",
            "Browse-Reader-1!",
            is_staff=True,
        )
        for user in [cls.admin, cls.viewer]:
            sync_password_change(user, must_change_password=False)
        cls.group = Group.objects.create(name="可自由命名的查閱群組")
        cls.viewer.groups.add(cls.group)
        cls.group.permissions.add(permission("wagtailadmin", "access_admin"))
        cls.root = Page.get_first_root_node()
        cls.section = cls.root.add_child(
            instance=StandardPage(title="授權頁面", slug="browse-section")
        )
        cls.child = cls.section.add_child(
            instance=StandardPage(title="授權子頁", slug="browse-child")
        )
        cls.outside = cls.root.add_child(
            instance=StandardPage(title="未授權頁面", slug="browse-private")
        )
        cls.site = Site.objects.get(is_default_site=True)
        cls.content = LocalizedSiteContent.objects.create(
            site=cls.site, locale=cls.site.root_page.locale, site_name="網站唯讀內容"
        )
        cls.navigation = SiteSettings.objects.create(site=cls.site)
        cls.collection_root = Collection.get_first_root_node()
        cls.collection = cls.collection_root.add_child(name="授權集合")
        cls.child_collection = cls.collection.add_child(name="授權子集合")
        cls.other_collection = cls.collection_root.add_child(name="未授權集合")
        cls.document = get_document_model().objects.create(
            title="可讀文件",
            collection=cls.child_collection,
            file=ContentFile(b"example document", name="readable.txt"),
        )
        cls.other_document = get_document_model().objects.create(
            title="私有文件",
            collection=cls.other_collection,
            file=ContentFile(b"private document", name="private.txt"),
        )
        image = BytesIO()
        PILImage.new("RGB", (8, 8), "navy").save(image, "PNG")
        cls.image = get_image_model().objects.create(
            title="可讀圖片",
            collection=cls.child_collection,
            file=ContentFile(image.getvalue(), name="readable.png"),
        )
        cls.other_image = get_image_model().objects.create(
            title="私有圖片",
            collection=cls.other_collection,
            file=ContentFile(image.getvalue(), name="private.png"),
        )

    def setUp(self):
        self.client.force_login(self.viewer)

    def allow_object(self, app, model):
        self.group.permissions.add(permission(app, "view_" + model))

    def allow_page(self):
        GroupPagePermission.objects.create(
            group=self.group,
            page=self.section,
            permission=permission("wagtailcore", "view_page"),
        )

    def allow_collection(self, app, model):
        GroupCollectionPermission.objects.create(
            group=self.group,
            collection=self.collection,
            permission=permission(app, "view_" + model),
        )

    def group_data(self, name="新瀏覽群組"):
        data = {"name": name, "permissions": []}
        for prefix in [
            "page_permissions",
            "document_permissions",
            "image_permissions",
            "collection_permissions",
        ]:
            data.update(
                {
                    prefix + "-TOTAL_FORMS": "0",
                    prefix + "-INITIAL_FORMS": "0",
                    prefix + "-MAX_NUM_FORMS": "1000",
                }
            )
        return data

    def test_group_editor_has_a_separate_browse_column_for_objects_and_scopes(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("wagtailusers_groups:add"))
        soup = BeautifulSoup(response.content, "html.parser")
        section = soup.select_one("#object-permissions-section")
        self.assertIn(
            "瀏覽", [cell.get_text(strip=True) for cell in section.select("thead th")]
        )
        for app, model in [
            ("auth", "user"),
            ("auth", "group"),
            ("base", "localizedsitecontent"),
            ("base", "sitesettings"),
        ]:
            self.assertIsNotNone(
                section.select_one(
                    f'input[name="permissions"][value="{permission(app, "view_" + model).pk}"]'
                )
            )
        panels = {
            panel.prefix: panel for panel in response.context["permission_panels"]
        }
        for prefix, codename in [
            ("page_permissions", "view_page"),
            ("document_permissions", "view_document"),
            ("image_permissions", "view_image"),
            ("collection_permissions", "view_collection"),
        ]:
            with self.subTest(prefix=prefix):
                self.assertTrue(
                    panels[prefix]
                    .empty_form.fields["permissions"]
                    .queryset.filter(codename=codename)
                    .exists()
                )
                self.assertIn("瀏覽", panels[prefix].as_admin_panel())

    def test_saving_object_browse_grants_admin_access_without_editing_permissions(self):
        self.client.force_login(self.admin)
        data = self.group_data()
        data["permissions"] = [str(permission("auth", "view_user").pk)]
        response = self.client.post(reverse("wagtailusers_groups:add"), data)
        self.assertEqual(response.status_code, 302)
        group = Group.objects.get(name=data["name"])
        self.assertSetEqual(
            set(group.permissions.values_list("codename", flat=True)),
            {"view_user", "access_admin"},
        )

    def test_browse_checkboxes_align_with_their_headers_in_all_scope_tables(self):
        self.allow_page()
        for app, model in [
            ("wagtaildocs", "document"),
            ("wagtailimages", "image"),
            ("wagtailcore", "collection"),
        ]:
            self.allow_collection(app, model)
        self.client.force_login(self.admin)
        response = self.client.get(
            reverse("wagtailusers_groups:edit", args=[self.group.pk])
        )
        soup = BeautifulSoup(response.content, "html.parser")
        for prefix, expected in [
            (
                "page_permissions",
                [
                    "view_page",
                    "add_page",
                    "bulk_delete_page",
                    "change_page",
                    "lock_page",
                    "publish_page",
                    "unlock_page",
                ],
            ),
            (
                "document_permissions",
                ["view_document", "add_document", "change_document", "choose_document"],
            ),
            (
                "image_permissions",
                ["view_image", "add_image", "change_image", "choose_image"],
            ),
            (
                "collection_permissions",
                [
                    "view_collection",
                    "add_collection",
                    "change_collection",
                    "delete_collection",
                ],
            ),
        ]:
            with self.subTest(prefix=prefix):
                row = soup.select_one("#inline_child_" + prefix + "-0")
                boxes = row.select('input[name="' + prefix + '-0-permissions"]')
                values = [box["value"] for box in boxes]
                if prefix != "page_permissions":
                    lookup = {
                        str(item.pk): item.codename
                        for item in Permission.objects.filter(pk__in=values)
                    }
                    values = [lookup[value] for value in values]
                self.assertEqual(values, expected)
                self.assertTrue(boxes[0].has_attr("checked"))
                self.assertFalse(any(box.has_attr("checked") for box in boxes[1:]))

    def test_saving_scoped_browse_permissions_persists_all_four_types(self):
        self.client.force_login(self.admin)
        data = self.group_data()
        for prefix, codename, target in [
            ("page_permissions", "view_page", self.section),
            ("document_permissions", "view_document", self.collection),
            ("image_permissions", "view_image", self.collection),
            ("collection_permissions", "view_collection", self.collection),
        ]:
            data[prefix + "-TOTAL_FORMS"] = "1"
            data[
                prefix
                + "-0-"
                + ("page" if prefix == "page_permissions" else "collection")
            ] = str(target.pk)
            app = {
                "document_permissions": "wagtaildocs",
                "image_permissions": "wagtailimages",
                "collection_permissions": "wagtailcore",
            }.get(prefix)
            data[prefix + "-0-permissions"] = [
                str(permission(app, codename).pk) if app else codename
            ]
        response = self.client.post(reverse("wagtailusers_groups:add"), data)
        self.assertEqual(response.status_code, 302)
        group = Group.objects.get(name=data["name"])
        self.assertSetEqual(
            set(group.page_permissions.values_list("permission__codename", flat=True)),
            {"view_page"},
        )
        self.assertSetEqual(
            set(
                group.collection_permissions.values_list(
                    "permission__codename", flat=True
                )
            ),
            {"view_document", "view_image", "view_collection"},
        )
        self.assertSetEqual(
            set(group.permissions.values_list("codename", flat=True)), {"access_admin"}
        )

    def test_objects_can_be_read_without_exposing_password_hashes(self):
        for app, model in [
            ("auth", "user"),
            ("auth", "group"),
            ("base", "localizedsitecontent"),
            ("base", "sitesettings"),
        ]:
            self.allow_object(app, model)
        for kind, obj in [
            ("users", self.admin),
            ("groups", self.group),
            ("site-content", self.content),
            ("navigation", self.navigation),
        ]:
            with self.subTest(kind=kind):
                response = self.client.get(f"/admin/browse/{kind}/{obj.pk}/")
                self.assertEqual(response.status_code, 200)
                self.assertIsNone(
                    BeautifulSoup(response.content, "html.parser").select_one(
                        "[data-read-only]"
                    )
                )
                self.assertNotContains(response, self.admin.password)
                self.assertIsNone(
                    BeautifulSoup(response.content, "html.parser").select_one(
                        'form[method="post"]'
                    )
                )

    def test_page_browse_inherits_to_children_and_hides_other_branches(self):
        self.allow_page()
        response = self.client.get("/admin/browse/pages/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "授權子頁")
        self.assertNotContains(response, "未授權頁面")
        self.assertEqual(
            self.client.get(f"/admin/browse/pages/{self.outside.pk}/").status_code, 404
        )
        self.assertEqual(
            self.client.get(f"/admin/browse/pages/{self.child.pk}/").status_code, 200
        )

    def test_readonly_list_and_detail_have_visible_page_headings(self):
        self.allow_page()
        for path in ["/admin/browse/pages/", f"/admin/browse/pages/{self.child.pk}/"]:
            with self.subTest(path=path):
                response = self.client.get(path)
                soup = BeautifulSoup(response.content, "html.parser")
                heading = soup.select_one("h1")
                self.assertIsNotNone(heading)
                self.assertTrue(heading.get_text(strip=True))
                self.assertIsNone(soup.select_one("[data-read-only]"))
                self.assertIsNone(soup.select_one('form[role="search"]'))

    def test_native_page_readonly_screen_has_only_a_back_action(self):
        self.allow_page()
        path = reverse("wagtailadmin_pages:edit", args=[self.child.pk])
        before = (
            Revision.objects.count(),
            EditingSession.objects.count(),
            PageSubscription.objects.count(),
        )
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.head(path).status_code, 200)
        detail = response
        soup = BeautifulSoup(detail.content, "html.parser")
        footer = soup.select_one("footer[data-browse-actions]")
        self.assertIsNotNone(footer)
        self.assertEqual(len(footer.select("a, button, input")), 1)
        back = footer.select_one("a")
        self.assertEqual(back.get_text(strip=True), "返回")
        self.assertEqual(back["href"], "/admin/browse/pages/")
        self.assertIsNone(soup.select_one('form[method="post"]'))
        self.assertIsNotNone(
            soup.select_one('[data-read-only-editor] input[name="title"]')
        )
        self.assertEqual(
            (
                Revision.objects.count(),
                EditingSession.objects.count(),
                PageSubscription.objects.count(),
            ),
            before,
        )

    def test_native_image_list_has_no_add_or_upload_links_for_browse_only_users(self):
        self.allow_collection("wagtailimages", "image")
        self.group.collection_permissions.create(
            collection=self.collection,
            permission=permission("wagtailimages", "choose_image"),
        )
        for name in ("index", "index_results"):
            with self.subTest(route=name):
                response = self.client.get(
                    reverse("wagtailimages:" + name), {"q": "可讀", "p": "1"}
                )
                self.assertEqual(response.status_code, 200)
                listing = response
                self.assertContains(listing, "可讀圖片")
                self.assertNotContains(listing, "私有圖片")
                soup = BeautifulSoup(listing.content, "html.parser")
                self.assertIsNotNone(soup.select_one("ul.listing.horiz.images"))
                self.assertIsNotNone(soup.select_one("a.image-choice figure img"))
                for route in ("add", "add_multiple"):
                    self.assertIsNone(
                        soup.select_one(
                            f'a[href="{reverse("wagtailimages:" + route)}"]'
                        )
                    )
                self.assertIsNone(soup.select_one('form[method="post"]'))

    def test_native_image_detail_is_readonly_with_a_back_action(self):
        self.allow_collection("wagtailimages", "image")
        response = self.client.get(reverse("wagtailimages:edit", args=[self.image.pk]))
        self.assertRedirects(
            response,
            reverse("account_security_browse_detail", args=["images", self.image.pk]),
        )
        soup = BeautifulSoup(self.client.get(response.url).content, "html.parser")
        footer = soup.select_one("footer[data-browse-actions]")
        self.assertIsNotNone(footer)
        self.assertEqual(len(footer.select("a, button, input")), 1)
        self.assertEqual(footer.select_one("a").get_text(strip=True), "返回")
        self.assertIsNotNone(soup.select_one('img[alt="可讀圖片"]'))

    def test_document_browse_keeps_native_table_search_sorting_and_file_links(self):
        self.allow_collection("wagtaildocs", "document")
        for path in (
            reverse("wagtaildocs:index"),
            reverse("wagtaildocs:index_results"),
            reverse("account_security_browse_index", args=["documents"]),
        ):
            with self.subTest(path=path):
                response = self.client.get(path, {"q": "可讀", "ordering": "title"})
                self.assertEqual(response.status_code, 200)
                self.assertTemplateUsed(
                    response, "wagtaildocs/documents/index_results.html"
                )
                soup = BeautifulSoup(response.content, "html.parser")
                self.assertIsNotNone(soup.select_one("table.listing"))
                self.assertContains(response, "可讀文件")
                self.assertContains(response, "readable.txt")
                self.assertContains(response, self.child_collection.name)
                self.assertNotContains(response, "私有文件")
                self.assertIsNotNone(soup.select_one(f'a[href="{self.document.url}"]'))
                self.assertIsNotNone(soup.select_one('th a[href*="ordering=-title"]'))
                for route in ("add", "add_multiple"):
                    self.assertIsNone(
                        soup.select_one(f'a[href="{reverse("wagtaildocs:" + route)}"]')
                    )
                self.assertNotIn("bulk-actions.js", response.content.decode())
                if path != reverse("wagtaildocs:index_results"):
                    self.assertIsNotNone(soup.select_one('input[name="q"]'))

    def test_document_collection_filter_never_exposes_other_collections(self):
        self.allow_collection("wagtaildocs", "document")
        path = reverse("wagtaildocs:index")
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200)
        soup = BeautifulSoup(response.content, "html.parser")
        options = soup.select('select[name="collection_id"] option')
        self.assertIn(
            str(self.child_collection.pk), {option["value"] for option in options}
        )
        self.assertNotIn(
            str(self.other_collection.pk), {option["value"] for option in options}
        )
        for collection, visible in (
            (self.child_collection, True),
            (self.collection, False),
            (self.other_collection, False),
        ):
            response = self.client.get(path, {"collection_id": collection.pk})
            self.assertEqual(response.status_code, 200)
            self.assertNotContains(response, "私有文件")
            if visible:
                self.assertContains(response, "可讀文件")
        empty = self.client.get(path, {"q": "不存在的檔案"})
        self.assertEqual(empty.status_code, 200)
        self.assertNotIn('href="None"', empty.content.decode())

    def test_document_browse_uses_native_twenty_item_pagination(self):
        self.allow_collection("wagtaildocs", "document")
        get_document_model().objects.bulk_create(
            [
                get_document_model()(
                    title=f"文件 {index:02d}",
                    file=self.document.file.name,
                    collection=self.child_collection,
                )
                for index in range(20)
            ]
        )
        first = self.client.get(reverse("wagtaildocs:index"), {"ordering": "title"})
        second = self.client.get(
            reverse("wagtaildocs:index"), {"ordering": "title", "p": "2"}
        )
        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(first.context["paginator"].count, 21)
        self.assertEqual(len(first.context["object_list"]), 20)
        self.assertEqual(len(second.context["object_list"]), 1)
        self.assertNotContains(second, "私有文件")

    def test_native_document_title_opens_readonly_detail_with_back(self):
        self.allow_collection("wagtaildocs", "document")
        response = self.client.get(reverse("wagtaildocs:edit", args=[self.document.pk]))
        self.assertRedirects(
            response,
            reverse(
                "account_security_browse_detail", args=["documents", self.document.pk]
            ),
        )
        detail = self.client.get(response.url)
        soup = BeautifulSoup(detail.content, "html.parser")
        footer = soup.select_one("footer[data-browse-actions]")
        self.assertIsNotNone(footer)
        self.assertEqual(footer.get_text(strip=True), "返回")
        self.assertIsNotNone(soup.select_one(f'a[href="{self.document.url}"]'))
        self.assertIsNone(soup.select_one("form[method=post],form[method=POST]"))
        self.assertEqual(
            self.client.get(
                reverse("wagtaildocs:edit", args=[self.other_document.pk])
            ).status_code,
            404,
        )

    def test_document_mixed_permissions_keep_native_editing_for_editable_collection(
        self,
    ):
        self.allow_collection("wagtaildocs", "document")
        for code in ("add_document", "change_document"):
            GroupCollectionPermission.objects.create(
                group=self.group,
                collection=self.other_collection,
                permission=permission("wagtaildocs", code),
            )
        readonly = self.client.get(reverse("wagtaildocs:edit", args=[self.document.pk]))
        self.assertEqual(readonly.status_code, 302)
        editable = self.client.get(
            reverse("wagtaildocs:edit", args=[self.other_document.pk])
        )
        self.assertEqual(editable.status_code, 200)
        self.assertIsNotNone(
            BeautifulSoup(editable.content, "html.parser").select_one(
                "form[method=POST],form[method=post]"
            )
        )
        index = self.client.get(reverse("wagtaildocs:index"))
        self.assertIsNotNone(
            BeautifulSoup(index.content, "html.parser").select_one(
                f'a[href="{reverse("wagtaildocs:add_multiple")}"]'
            )
        )

    def test_document_administrator_retains_native_add_entry(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("wagtaildocs:index"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "wagtaildocs/documents/index.html")
        self.assertIsNotNone(
            BeautifulSoup(response.content, "html.parser").select_one(
                f'a[href="{reverse("wagtaildocs:add_multiple")}"]'
            )
        )

    def test_document_browse_still_rejects_native_writes(self):
        self.allow_collection("wagtaildocs", "document")
        before = get_document_model().objects.count()
        for route, args in (
            ("add", []),
            ("add_multiple", []),
            ("edit", [self.document.pk]),
            ("delete", [self.document.pk]),
        ):
            response = self.client.post(
                reverse("wagtaildocs:" + route, args=args), {"title": "不可修改"}
            )
            self.assertIn(response.status_code, (302, 403))
        self.assertEqual(get_document_model().objects.count(), before)
        self.document.refresh_from_db(fields=["title"])
        self.assertEqual(self.document.title, "可讀文件")

    def test_document_native_list_preserves_admin_language_and_private_cache_policy(
        self,
    ):
        self.allow_collection("wagtaildocs", "document")
        profile = UserProfile.get_for_user(self.viewer)
        profile.preferred_language = "en"
        profile.save(update_fields=["preferred_language"])
        response = self.client.get(reverse("wagtaildocs:index"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Documents")
        self.assertIn("no-store", response["Cache-Control"])

    def test_document_native_list_requires_admin_access_as_well_as_browse(self):
        self.allow_collection("wagtaildocs", "document")
        self.group.permissions.clear()
        for route in ("index", "index_results"):
            response = self.client.get(
                reverse("wagtaildocs:" + route), HTTP_X_REQUESTED_WITH="XMLHttpRequest"
            )
            self.assertEqual(response.status_code, 403)

    def test_native_readonly_routes_cannot_access_objects_outside_the_granted_scope(
        self,
    ):
        self.allow_page()
        self.allow_collection("wagtailimages", "image")
        for route, pk in (
            ("wagtailadmin_pages:edit", self.outside.pk),
            ("wagtailimages:edit", self.other_image.pk),
        ):
            with self.subTest(route=route):
                self.assertEqual(
                    self.client.get(reverse(route, args=[pk])).status_code, 404
                )

    def test_mixed_permissions_keep_native_editing_only_for_authorised_objects(self):
        self.allow_page()
        self.allow_collection("wagtailimages", "image")
        GroupPagePermission.objects.create(
            group=self.group,
            page=self.outside,
            permission=permission("wagtailcore", "change_page"),
        )
        GroupCollectionPermission.objects.create(
            group=self.group,
            collection=self.other_collection,
            permission=permission("wagtailimages", "change_image"),
        )
        for route, readonly, editable in (
            ("wagtailadmin_pages:edit", self.child.pk, self.outside.pk),
            ("wagtailimages:edit", self.image.pk, self.other_image.pk),
        ):
            with self.subTest(route=route):
                expected = 200 if route == "wagtailadmin_pages:edit" else 302
                self.assertEqual(
                    self.client.get(reverse(route, args=[readonly])).status_code,
                    expected,
                )
                response = self.client.get(reverse(route, args=[editable]))
                self.assertEqual(response.status_code, 200)
                soup = BeautifulSoup(response.content, "html.parser")
                self.assertIsNotNone(
                    soup.select_one('form[method="POST"], form[method="post"]')
                )
                self.assertIsNone(soup.select_one("footer[data-browse-actions]"))

    def test_readonly_homepage_keeps_all_native_panels_carousel_and_draft_values(self):
        home = self.root.add_child(
            instance=HomePage(
                title="完整唯讀首頁",
                slug="complete-readonly-home",
                hero_text="完整主視覺介紹",
                hero_slides=[
                    ("slide", {"image": self.image, "alt_text": "完整輪播替代文字"})
                ],
                body=[("paragraph_block", "<p>完整內容區塊</p>")],
                seo_title="完整搜尋標題",
                search_description="完整搜尋描述",
            )
        )
        GroupPagePermission.objects.create(
            group=self.group,
            page=home,
            permission=permission("wagtailcore", "view_page"),
        )
        home.body = [("paragraph_block", "<p>尚未發布的完整內容區塊</p>")]
        home.save_revision()
        before = Revision.objects.count()
        for path in (
            reverse("wagtailadmin_pages:edit", args=[home.pk]),
            reverse("account_security_browse_detail", args=["pages", home.pk]),
        ):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                self.assertTemplateUsed(response, "wagtailadmin/pages/edit.html")
                soup = BeautifulSoup(response.content, "html.parser")
                text = response.content.decode() + "".join(
                    json.dumps(json.loads(script.get_text()), ensure_ascii=False)
                    for script in soup.select('script[type="application/json"]')
                )
                body_data = json.loads(
                    soup.select_one("#body")["data-w-block-arguments-value"]
                )
                paragraph = json.loads(body_data[0][0]["value"])
                self.assertEqual(
                    paragraph["blocks"][0]["text"], "尚未發布的完整內容區塊"
                )
                for value in (
                    "首頁輪播圖片",
                    "完整輪播替代文字",
                    "完整搜尋標題",
                    "完整搜尋描述",
                ):
                    self.assertTrue(
                        value in text or json.dumps(value)[1:-1] in text,
                        value,
                    )
                self.assertIsNotNone(soup.select_one('[role="tablist"]'))
                self.assertGreaterEqual(len(soup.select('[role="tabpanel"]')), 2)
                self.assertEqual(
                    set(response.context["form"].fields),
                    set(home.get_edit_handler().get_form_class().base_fields),
                )
                self.assertIsNone(
                    soup.select_one('form[method="POST"],form[method="post"]')
                )
        self.assertEqual(Revision.objects.count(), before)
        home.refresh_from_db()
        self.assertEqual(home.hero_text, "完整主視覺介紹")
        self.assertIn("完整內容區塊", str(home.body))

    def test_readonly_image_gallery_keeps_native_search_ordering_and_list_layout(self):
        self.allow_collection("wagtailimages", "image")
        path = reverse("wagtailimages:index")
        gallery = self.client.get(path, {"ordering": "title"})
        self.assertEqual(gallery.status_code, 200)
        self.assertTemplateUsed(gallery, "wagtailimages/images/index.html")
        soup = BeautifulSoup(gallery.content, "html.parser")
        self.assertNotIn("bulk-actions.js", gallery.content.decode())
        self.assertIsNotNone(soup.select_one('input[name="q"]'))
        self.assertIsNotNone(soup.select_one('select[name="ordering"]'))
        self.assertIsNotNone(soup.select_one("#layout-switch-control"))
        self.assertIsNotNone(soup.select_one("ul.listing.horiz.images"))
        listing = self.client.get(
            path, {"layout": "list", "ordering": "title", "q": "可讀"}
        )
        self.assertEqual(listing.status_code, 200)
        self.assertContains(listing, "可讀圖片")
        self.assertNotContains(listing, "私有圖片")
        self.assertIsNotNone(
            BeautifulSoup(listing.content, "html.parser").select_one("table.listing")
        )
        empty = self.client.get(path, {"q": "沒有這張圖片"})
        self.assertNotContains(empty, reverse("wagtailimages:add_multiple"))

    def test_readonly_image_collection_filter_uses_only_authorised_collections(self):
        self.allow_collection("wagtailimages", "image")
        path = reverse("wagtailimages:index")
        for collection in (self.collection, self.child_collection):
            response = self.client.get(path, {"collection_id": collection.pk})
            self.assertEqual(response.status_code, 200)
            if collection == self.child_collection:
                self.assertContains(response, "可讀圖片")
            else:
                self.assertNotContains(response, "可讀圖片")
            self.assertNotContains(response, "私有圖片")
        response = self.client.get(path, {"collection_id": self.other_collection.pk})
        self.assertNotContains(response, "私有圖片")

    def test_administrators_keep_native_page_actions_and_image_add_links(self):
        self.client.force_login(self.admin)
        page = self.client.get(reverse("wagtailadmin_pages:edit", args=[self.child.pk]))
        self.assertEqual(page.status_code, 200)
        soup = BeautifulSoup(page.content, "html.parser")
        self.assertIsNotNone(soup.select_one("button.action-save"))
        self.assertIsNone(soup.select_one("footer[data-browse-actions]"))
        images = self.client.get(reverse("wagtailimages:index"))
        self.assertEqual(images.status_code, 200)
        self.assertIsNotNone(
            BeautifulSoup(images.content, "html.parser").select_one(
                f'a[href="{reverse("wagtailimages:add_multiple")}"]'
            )
        )

    def test_native_browse_only_posts_still_cannot_change_content(self):
        self.allow_page()
        self.allow_collection("wagtailimages", "image")
        before = (
            Revision.objects.count(),
            Page.objects.count(),
            get_image_model().objects.count(),
        )
        for data in (
            {"title": "偽造草稿", "action-save-draft": ""},
            {"title": "偽造發布", "action-publish": ""},
            {"title": "偽造自動儲存", "action-autosave": "true"},
        ):
            response = self.client.post(
                reverse("wagtailadmin_pages:edit", args=[self.child.pk]), data
            )
            self.assertIn(response.status_code, (302, 403))
            if response.status_code == 302:
                self.assertEqual(response.url, reverse("wagtailadmin_home"))
        for path in (
            reverse("wagtailimages:edit", args=[self.image.pk]),
            reverse("wagtailimages:add"),
            reverse("wagtailimages:add_multiple"),
        ):
            self.assertIn(
                self.client.post(path, {"title": "偽造圖片"}).status_code, (302, 403)
            )
        self.child.refresh_from_db()
        self.image.refresh_from_db(fields=["title"])
        self.assertEqual(self.child.title, "授權子頁")
        self.assertEqual(self.image.title, "可讀圖片")
        self.assertEqual(
            (
                Revision.objects.count(),
                Page.objects.count(),
                get_image_model().objects.count(),
            ),
            before,
        )

    def test_draft_detail_and_preview_are_read_only_and_scoped(self):
        self.allow_page()
        self.child.title = "未發佈草稿標題"
        self.child.save_revision()
        before = Revision.objects.count()
        self.assertContains(
            self.client.get(f"/admin/browse/pages/{self.child.pk}/"), "未發佈草稿標題"
        )
        preview = self.client.get(f"/admin/browse/pages/{self.child.pk}/preview/")
        self.assertEqual(preview.status_code, 200)
        self.assertContains(preview, "未發佈草稿標題")
        self.assertEqual(
            self.client.get(
                f"/admin/browse/pages/{self.outside.pk}/preview/"
            ).status_code,
            404,
        )
        self.assertEqual(Revision.objects.count(), before)
        self.child.refresh_from_db()
        self.assertEqual(self.child.title, "授權子頁")

    def test_collection_browse_inherits_and_blocks_outside_ids_and_search(self):
        for app, model in [
            ("wagtaildocs", "document"),
            ("wagtailimages", "image"),
            ("wagtailcore", "collection"),
        ]:
            self.allow_collection(app, model)
        for kind, visible, hidden in [
            ("documents", self.document, self.other_document),
            ("images", self.image, self.other_image),
            ("collections", self.child_collection, self.other_collection),
        ]:
            with self.subTest(kind=kind):
                response = self.client.get(f"/admin/browse/{kind}/")
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, str(visible))
                self.assertNotContains(response, str(hidden))
                self.assertEqual(
                    self.client.get(f"/admin/browse/{kind}/{hidden.pk}/").status_code,
                    404,
                )
                search = self.client.get(f"/admin/browse/{kind}/", {"q": str(hidden)})
                self.assertEqual(search.status_code, 200)
                # Native media listings omit the table entirely for empty
                # results. Verify the scoped result data for both layouts.
                results = (
                    search.context["object_list"]
                    if kind in {"documents", "images"}
                    else search.context["items"].object_list
                )
                self.assertEqual(list(results), [])
                matching = self.client.get(
                    f"/admin/browse/{kind}/", {"q": str(visible)}
                )
                self.assertEqual(matching.status_code, 200)
                matching_results = (
                    matching.context["object_list"]
                    if kind in {"documents", "images"}
                    else matching.context["items"].object_list
                )
                self.assertIn(visible.pk, [item.pk for item in matching_results])
                self.assertEqual(
                    self.client.get(f"/admin/browse/{kind}/{visible.pk}/").status_code,
                    200,
                )

    def test_ungranted_object_and_collection_types_are_forbidden(self):
        self.allow_object("auth", "user")
        for kind in [
            "groups",
            "site-content",
            "navigation",
            "pages",
            "documents",
            "images",
            "collections",
        ]:
            with self.subTest(kind=kind):
                response = self.client.get(f"/admin/browse/{kind}/")
                self.assertEqual(response.status_code, 302)
                self.assertEqual(response.url, reverse("wagtailadmin_home"))

    def test_browse_views_reject_all_mutation_methods(self):
        self.allow_object("auth", "user")
        for method in ["post", "put", "patch", "delete"]:
            for path in [
                "/admin/browse/users/",
                f"/admin/browse/users/{self.admin.pk}/",
            ]:
                with self.subTest(method=method, path=path):
                    self.assertEqual(
                        getattr(self.client, method)(
                            path, {"username": "forged"}
                        ).status_code,
                        405,
                    )
        self.admin.refresh_from_db()
        self.assertEqual(self.admin.username, "browse-admin")

    def test_direct_native_mutations_are_denied_even_when_all_browse_permissions_exist(
        self,
    ):
        for app, model in [
            ("auth", "user"),
            ("auth", "group"),
            ("base", "localizedsitecontent"),
            ("base", "sitesettings"),
        ]:
            self.allow_object(app, model)
        self.allow_page()
        for app, model in [
            ("wagtaildocs", "document"),
            ("wagtailimages", "image"),
            ("wagtailcore", "collection"),
        ]:
            self.allow_collection(app, model)
        paths = [
            reverse("wagtailusers_users:edit", args=[self.admin.pk]),
            reverse("wagtailusers_users:delete", args=[self.admin.pk]),
            reverse("wagtailusers_groups:edit", args=[self.group.pk]),
            reverse("wagtailusers_groups:delete", args=[self.group.pk]),
            reverse("wagtailadmin_pages:edit", args=[self.child.pk]),
            reverse("wagtailadmin_pages:delete", args=[self.child.pk]),
            reverse("wagtaildocs:edit", args=[self.document.pk]),
            reverse("wagtaildocs:delete", args=[self.document.pk]),
            reverse("wagtailimages:edit", args=[self.image.pk]),
            reverse("wagtailimages:delete", args=[self.image.pk]),
            reverse("wagtailadmin_collections:edit", args=[self.collection.pk]),
            reverse("wagtailadmin_collections:delete", args=[self.collection.pk]),
            reverse(
                "wagtailsettings:edit", args=["base", "sitesettings", self.site.pk]
            ),
            reverse(
                "wagtailsnippets_base_localizedsitecontent:edit", args=[self.content.pk]
            ),
            reverse(
                "wagtailsnippets_base_localizedsitecontent:delete",
                args=[self.content.pk],
            ),
            reverse("wagtailusers_users:add"),
            reverse("wagtailusers_groups:add"),
            reverse("wagtaildocs:add"),
            reverse("wagtailimages:add"),
            reverse("wagtailadmin_collections:add"),
        ]
        before = (
            get_user_model().objects.count(),
            Group.objects.count(),
            Page.objects.count(),
            Revision.objects.count(),
        )
        for path in paths:
            with self.subTest(path=path):
                response = self.client.post(
                    path, {"title": "偽造修改", "name": "偽造修改"}
                )
                self.assertIn(response.status_code, [302, 403, 404])
                if response.status_code == 302:
                    self.assertEqual(response.url, reverse("wagtailadmin_home"))
        self.assertEqual(
            (
                get_user_model().objects.count(),
                Group.objects.count(),
                Page.objects.count(),
                Revision.objects.count(),
            ),
            before,
        )
        self.child.refresh_from_db()
        self.document.refresh_from_db()
        self.assertEqual(self.child.title, "授權子頁")
        self.assertEqual(self.document.title, "可讀文件")

    def test_native_user_bulk_deletion_is_denied(self):
        self.allow_object("auth", "user")
        path = reverse("wagtail_bulk_action", args=["auth", "user", "delete"])
        response = self.client.post(path + f"?id={self.admin.pk}", {"action": "delete"})
        self.assertIn(response.status_code, [302, 403])
        if response.status_code == 302:
            self.assertEqual(response.url, reverse("wagtailadmin_home"))
        self.assertTrue(get_user_model().objects.filter(pk=self.admin.pk).exists())

    def test_another_group_edit_permission_still_allows_editing(self):
        self.allow_object("auth", "group")
        editors = Group.objects.create(name="另一個編輯群組")
        editors.permissions.add(permission("auth", "change_group"))
        self.viewer.groups.add(editors)
        response = self.client.get(
            reverse("wagtailusers_groups:edit", args=[self.group.pk])
        )
        self.assertEqual(response.status_code, 200)

    def test_sidebar_links_browse_only_users_to_read_only_lists(self):
        self.allow_object("auth", "user")
        self.allow_object("base", "sitesettings")
        self.allow_page()
        self.allow_collection("wagtailimages", "image")
        response = self.client.get("/admin/")
        self.assertEqual(response.status_code, 200)
        for kind in ["users", "navigation", "pages", "images"]:
            self.assertContains(response, f"/admin/browse/{kind}/")

    def test_mixed_page_permissions_keep_both_editing_and_scoped_browse(self):
        self.allow_page()
        GroupPagePermission.objects.create(
            group=self.group,
            page=self.outside,
            permission=permission("wagtailcore", "change_page"),
        )
        self.assertEqual(
            self.client.get(
                reverse("wagtailadmin_pages:edit", args=[self.outside.pk])
            ).status_code,
            200,
        )
        response = self.client.get("/admin/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "/admin/browse/pages/")
        self.assertNotContains(self.client.get("/admin/browse/pages/"), "未授權頁面")

    def test_revoking_view_permission_takes_effect_for_an_existing_session(self):
        self.allow_object("auth", "user")
        self.assertEqual(self.client.get("/admin/browse/users/").status_code, 200)
        self.group.permissions.remove(permission("auth", "view_user"))
        response = self.client.get("/admin/browse/users/")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("wagtailadmin_home"))

    def test_read_only_cannot_publish_copy_move_lock_or_bulk_delete_pages(self):
        self.allow_page()
        paths = [
            reverse("wagtailadmin_pages:" + action, args=[self.child.pk])
            for action in ["unpublish", "copy", "lock", "unlock"]
        ]
        paths.append(
            reverse(
                "wagtailadmin_pages:move_confirm", args=[self.child.pk, self.outside.pk]
            )
        )
        paths.append(
            reverse("wagtail_bulk_action", args=["wagtailcore", "page", "delete"])
            + f"?id={self.child.pk}"
        )
        count = Page.objects.count()
        for path in paths:
            with self.subTest(path=path):
                response = self.client.post(
                    path,
                    {
                        "action-publish": "Publish",
                        "title": "偽造新增頁面",
                        "new_parent_page": self.outside.pk,
                    },
                )
                self.assertIn(response.status_code, [302, 403, 404])
                if response.status_code == 302:
                    self.assertIn(
                        response.url, [reverse("wagtailadmin_home"), path.split("?")[0]]
                    )
        self.child.refresh_from_db()
        self.assertEqual(self.child.get_parent().pk, self.section.pk)
        self.assertFalse(self.child.locked)
        self.assertTrue(self.child.live)
        self.assertEqual(Page.objects.count(), count)

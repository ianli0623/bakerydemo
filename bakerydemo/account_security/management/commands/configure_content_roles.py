from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand
from django.db import transaction
from wagtail.models import (
    Collection,
    GroupCollectionPermission,
    GroupPagePermission,
    Page,
)

from bakerydemo.account_security.content_roles import DEVELOPER, SUPERVISOR


class Command(BaseCommand):
    help = "Inspect or configure Developer edit-all and Supervisor read-only roles."

    def add_arguments(self, parser):
        parser.add_argument(
            "--apply", action="store_true", help="Apply the role grants."
        )

    def handle(self, *args, **options):
        if options["apply"]:
            with transaction.atomic():
                developer, _ = Group.objects.get_or_create(name=DEVELOPER)
                supervisor, _ = Group.objects.get_or_create(name=SUPERVISOR)
                access = Permission.objects.get(
                    content_type__app_label="wagtailadmin", codename="access_admin"
                )
                developer.permissions.add(access)
                GroupPagePermission.objects.get_or_create(
                    group=developer,
                    page=Page.get_first_root_node(),
                    permission=Permission.objects.get(
                        content_type__app_label="wagtailcore", codename="change_page"
                    ),
                )
                for app_label, codename in (
                    ("wagtailimages", "choose_image"),
                    ("wagtaildocs", "choose_document"),
                ):
                    GroupCollectionPermission.objects.get_or_create(
                        group=developer,
                        collection=Collection.get_first_root_node(),
                        permission=Permission.objects.get(
                            content_type__app_label=app_label, codename=codename
                        ),
                    )
                # Never add publish / user / settings grants to Developer.
                supervisor.permissions.set([access])
                GroupPagePermission.objects.filter(group=supervisor).delete()
                GroupCollectionPermission.objects.filter(group=supervisor).delete()
        self.stdout.write(
            "Applied roles."
            if options["apply"]
            else "Inspection only; use --apply to change grants."
        )
        for group in Group.objects.filter(name__in=(DEVELOPER, SUPERVISOR)):
            self.stdout.write(f"{group.name}: {group.user_set.count()} users")
        conflicts = Group.objects.filter(name=SUPERVISOR).values_list("user", flat=True)
        developer = Group.objects.filter(name=DEVELOPER).first()
        if developer:
            count = developer.user_set.filter(pk__in=conflicts).count()
            self.stdout.write(f"Conflicting role memberships: {count}")
        supervisor = Group.objects.filter(name=SUPERVISOR).first()
        if supervisor:
            self.stdout.write(
                f"Supervisor accounts with administrator flag: {supervisor.user_set.filter(is_superuser=True).count()}"
            )

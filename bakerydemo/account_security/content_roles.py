"""Named content roles; Supervisor restrictions override incidental grants."""

DEVELOPER = "Developer"
SUPERVISOR = "Supervisor"
CONTENT_ROLES = (DEVELOPER, SUPERVISOR)


def is_supervisor(user):
    return user.is_authenticated and user.groups.filter(name=SUPERVISOR).exists()


def can_review_content(user):
    return (
        user.is_authenticated
        and user.is_active
        and (user.is_superuser or user.groups.filter(name__in=CONTENT_ROLES).exists())
    )

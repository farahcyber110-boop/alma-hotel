"""Accounts and groups are superuser-only, even for staff holding the model permissions."""

import pytest
from django.contrib.auth.models import Group, Permission

from apps.accounts.models import User
from apps.payments.services import FAILURE_GROUP

pytestmark = pytest.mark.django_db


@pytest.fixture
def group():
    return Group.objects.create(name="Existing")


@pytest.fixture
def staff_with_group_permissions(client, group):
    staff = User.objects.create_user("staff@example.test", "x-Long-pass-123", full_name="Staff")
    staff.is_staff = True
    staff.save()
    staff.user_permissions.set(
        Permission.objects.filter(content_type__app_label="auth", content_type__model="group")
    )
    staff.groups.add(group)
    client.force_login(staff)
    return staff


def urls(group):
    base = "/admin/auth/group/"
    return [
        base,
        f"{base}add/",
        f"{base}{group.pk}/change/",
        f"{base}{group.pk}/delete/",
        f"{base}{group.pk}/history/",
    ]


def test_staff_cannot_open_group_pages(client, staff_with_group_permissions, group):
    for url in urls(group):
        assert client.get(url).status_code == 403, url
    assert "/admin/auth/group/" not in client.get("/admin/").content.decode()


def group_names():
    """Groups apart from the one a migration creates for simulated payment failures."""
    return list(Group.objects.exclude(name=FAILURE_GROUP).values_list("name", flat=True))


def test_staff_cannot_mutate_groups(client, staff_with_group_permissions, group):
    every_permission = list(Permission.objects.values_list("pk", flat=True))
    posts = [
        ("/admin/auth/group/add/", {"name": "Sneaky", "permissions": every_permission}),
        (
            f"/admin/auth/group/{group.pk}/change/",
            {"name": "Renamed", "permissions": every_permission},
        ),
        (f"/admin/auth/group/{group.pk}/delete/", {"post": "yes"}),
        (
            "/admin/auth/group/",
            {"action": "delete_selected", "_selected_action": [group.pk], "post": "yes"},
        ),
    ]
    for url, data in posts:
        assert client.post(url, data).status_code == 403, url
    assert group_names() == ["Existing"]
    assert not group.permissions.exists()


def test_superuser_manages_groups(client, group):
    client.force_login(
        User.objects.create_superuser("root@example.test", "x-Long-pass-123", full_name="Root")
    )
    for url in urls(group):
        assert client.get(url).status_code == 200, url
    assert client.post("/admin/auth/group/add/", {"name": "New"}).status_code == 302
    change = f"/admin/auth/group/{group.pk}/change/"
    assert client.post(change, {"name": "Renamed"}).status_code == 302
    assert client.post(f"/admin/auth/group/{group.pk}/delete/", {"post": "yes"}).status_code == 302
    assert group_names() == ["New"]


def test_signing_in_at_the_admin_login_address_opens_the_admin(client):
    User.objects.create_superuser("root@example.test", "x-Long-pass-123", full_name="Root")
    data = {"username": "root@example.test", "password": "x-Long-pass-123"}
    response = client.post("/admin/login/", data)
    assert (response.status_code, response.url) == (302, "/admin/")

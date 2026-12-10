# Copyright (c) 2023-present Plane Software, Inc. and contributors
# SPDX-License-Identifier: AGPL-3.0-only
# See the LICENSE file for details.

"""Rich-filter ``assignee_id`` lookups, including ``None`` for work items without an assignee."""

import pytest
from django.utils import timezone

from plane.db.models import Issue, IssueAssignee, Project, ProjectMember, User
from plane.utils.filters.filterset import IssueFilterSet


@pytest.fixture
def project(db, workspace, create_user):
    project = Project.objects.create(
        name="Assignee Filter Project",
        identifier="AFP",
        workspace=workspace,
        created_by=create_user,
    )
    ProjectMember.objects.create(project=project, member=create_user, role=20, is_active=True)
    return project


@pytest.fixture
def users(db, project, create_user):
    other = User.objects.create(email="other@plane.so", username="other")
    member = ProjectMember.objects.create(project=project, member=other, role=15, is_active=True)
    return {"a": create_user, "b": other, "b_membership": member}


@pytest.fixture
def issues(db, project, users, create_user):
    def issue(name, *user_keys):
        obj = Issue.objects.create(name=name, project=project, workspace=project.workspace, created_by=create_user)
        for key in user_keys:
            IssueAssignee.objects.create(issue=obj, assignee=users[key], project=project, workspace=project.workspace)
        return obj

    created = {
        "to_a": issue("to_a", "a"),
        "to_b": issue("to_b", "b"),
        "to_a_and_b": issue("to_a_and_b", "a", "b"),
        "unassigned": issue("unassigned"),
        "unassigned_from_a": issue("unassigned_from_a", "a"),
    }
    # Removing an assignee soft-deletes the link row.
    IssueAssignee.objects.filter(issue=created["unassigned_from_a"]).update(deleted_at=timezone.now())
    return created


UNASSIGNED = {"unassigned", "unassigned_from_a"}


def _filter(project, data):
    qs = Issue.objects.filter(project=project)
    fs = IssueFilterSet(data=data, queryset=qs)
    assert fs.is_valid(), fs.errors
    names = list(fs.qs.values_list("name", flat=True))
    # A set would hide duplicate rows; the filter must return every work item once.
    assert len(names) == len(set(names)), names
    return set(names)


@pytest.mark.unit
class TestAssigneeFilter:
    def test_exact_assignee(self, project, users, issues):
        assert _filter(project, {"assignee_id": str(users["a"].id)}) == {"to_a", "to_a_and_b"}

    def test_in_assignees(self, project, users, issues):
        value = f"{users['a'].id},{users['b'].id}"
        assert _filter(project, {"assignee_id__in": value}) == {"to_a", "to_b", "to_a_and_b"}

    def test_exact_none_returns_unassigned_items(self, project, issues):
        assert _filter(project, {"assignee_id": "None"}) == UNASSIGNED
        assert _filter(project, {"assignee_id__exact": "None"}) == UNASSIGNED

    def test_in_none_only(self, project, issues):
        assert _filter(project, {"assignee_id__in": "None"}) == UNASSIGNED

    def test_in_none_or_assignee(self, project, users, issues):
        value = f"None,{users['b'].id}"
        assert _filter(project, {"assignee_id__in": value}) == {"to_b", "to_a_and_b"} | UNASSIGNED

    def test_inactive_member_still_counts_as_assignee(self, project, users, issues):
        # The list and board keep showing assignees who left the project, so the filter does too.
        ProjectMember.objects.filter(pk=users["b_membership"].pk).update(is_active=False)
        assert _filter(project, {"assignee_id": "None"}) == UNASSIGNED

    def test_invalid_value_is_rejected(self, project, issues):
        fs = IssueFilterSet(data={"assignee_id__in": "None,not-a-uuid"}, queryset=Issue.objects.filter(project=project))
        assert not fs.is_valid()

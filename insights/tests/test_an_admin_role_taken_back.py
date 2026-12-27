# //// Neoffice — added file (no upstream equivalent): an admin holds the role `Insights Admin` and sits in the Admin team,
# //// which mirrors it, and every process answers the same (see is_admin and clear_cache in insights_team.py).
"""An `Insights Admin` role given or taken back counts at once, in every process."""

from contextlib import contextmanager
from copy import deepcopy

import frappe
import frappe.utils.caching

from insights.api.user import get_teams as get_teams_page
from insights.api.user import update_team
from insights.api.workbooks import get_workbooks
from insights.insights.doctype.insights_team import insights_team
from insights.insights.doctype.insights_team.insights_team import (
    get_allowed_resources_for_user,
    get_teams,
    is_admin,
)
from insights.tests.base import InsightsIntegrationTestCase
from insights.tests.factories import DT, create_user, delete_users

LEAVER = "leaver_admin@test.com"
KEEPER = "keeper_admin@test.com"
NEWCOMER = "newcomer_admin@test.com"
TEAM = "Taken Back Squad"


def members_of(team_name):
    return {member.user for member in frappe.get_doc(DT.TEAM, team_name).team_members}


def swap_admin_role(email, *others):
    """Save the User as an administrator does it on the form: the role goes, `others` may come."""
    user = frappe.get_doc("User", email)
    user.set("roles", [row for row in user.roles if row.role != "Insights Admin"])
    user.append_roles(*others)
    user.save(ignore_permissions=True)


@contextmanager
def seen_by_another_process():
    """What a second worker holds in its own memory: everything this one had learnt before the block."""
    learnt = deepcopy({key: dict(kept) for key, kept in frappe.utils.caching._SITE_CACHE.items()})
    yield
    for key, kept in learnt.items():
        frappe.utils.caching._SITE_CACHE[key].update(kept)
    a_new_request()


@contextmanager
def answered_late_by_another_request():
    """A request that began before the block reads the old rows to its end, and stores what it read after the commit."""
    shared = {key: frappe.cache.get(key) for key in frappe.cache.get_keys(insights_team.__name__)}
    with seen_by_another_process():
        yield
        frappe.db.after_commit.run()
        for key, answer in shared.items():
            frappe.cache.set(key, answer)


def a_new_request():
    """A request starts with nothing learnt: neither its own answers nor its copy of redis."""
    frappe.local.cache = {}
    frappe.local.request_cache.clear()


class TestAnAdminRoleTakenBack(InsightsIntegrationTestCase):
    def setUp(self):
        super().setUp()
        for email in (LEAVER, KEEPER):
            create_user(email, roles="Insights Admin")
        self.addCleanup(delete_users, LEAVER, KEEPER, NEWCOMER)
        self.assertLessEqual({LEAVER, KEEPER}, members_of("Admin"))

    def assert_not_an_admin(self, email):
        self.assertFalse(is_admin(email))
        self.assertNotIn(email, members_of("Admin"))

    def assert_refused(self, email):
        self.assertFalse(is_admin(email))
        with self.as_user(email), self.assertRaises(frappe.PermissionError):
            get_workbooks()

    # @feature settings.team-manage
    def test_the_person_reads_no_workbook_and_leaves_the_admin_team(self):
        with self.as_user(LEAVER):
            get_workbooks()

        swap_admin_role(LEAVER, "Report Manager")

        self.assert_refused(LEAVER)
        self.assertNotIn(LEAVER, members_of("Admin"))
        self.assertIn(KEEPER, members_of("Admin"))

    # @feature settings.team-manage
    def test_naming_another_admin_changes_nothing_for_the_person(self):
        swap_admin_role(LEAVER)
        create_user(NEWCOMER, roles="Insights Admin")

        self.assertIn(NEWCOMER, members_of("Admin"))
        self.assertNotIn("Insights Admin", frappe.get_roles(LEAVER))
        self.assert_refused(LEAVER)

    # @feature settings.team-manage
    def test_a_row_of_the_team_without_the_role_gives_nothing(self):
        swap_admin_role(LEAVER)
        team = frappe.get_doc(DT.TEAM, "Admin")
        team.append("team_members", {"user": LEAVER}).db_insert()
        insights_team.clear_cache()
        self.assertIn(LEAVER, members_of("Admin"))

        self.assert_refused(LEAVER)

        # the next save of the team drops the row
        create_user(NEWCOMER, roles="Insights Admin")
        self.assertNotIn(LEAVER, members_of("Admin"))
        self.assertNotIn("Insights Admin", frappe.get_roles(LEAVER))

    # @feature settings.team-manage
    def test_an_admin_added_to_the_team_still_gets_the_role(self):
        create_user(NEWCOMER, roles="Insights User")
        # the role is written on the User, which an Insights Admin alone may not save
        self.save_admin_team(members_of("Admin") | {NEWCOMER})

        self.assertIn("Insights Admin", frappe.get_roles(NEWCOMER))
        self.assertTrue(is_admin(NEWCOMER))

    # @feature settings.team-manage
    def test_a_person_taken_out_of_the_admin_team_is_out_at_once(self):
        self.assertIn("Insights Admin", frappe.get_roles(LEAVER))
        with self.as_user(KEEPER):
            self.save_admin_team(members_of("Admin") - {LEAVER})

        self.assertNotIn("Insights Admin", frappe.get_roles(LEAVER))
        self.assert_refused(LEAVER)

    # @feature settings.team-manage
    def test_administrator_stays_in_the_admin_team(self):
        self.assertIn("Administrator", members_of("Admin"))
        # as on_change receives it from a save that left Administrator no Insights role
        user = frappe.get_doc("User", "Administrator")
        user.set("roles", [row for row in user.roles if not row.role.startswith("Insights")])
        insights_team.update_admin_team(user)

        self.assertIn("Administrator", members_of("Admin"))
        self.assertTrue(is_admin("Administrator"))

    # @feature settings.team-manage
    def test_every_process_knows_a_new_admin_and_one_who_left(self):
        create_user(NEWCOMER, roles="Insights User")
        self.assertTrue(is_admin(LEAVER))
        self.assertFalse(is_admin(NEWCOMER))

        with seen_by_another_process():
            swap_admin_role(LEAVER, "Insights User")
            create_user(NEWCOMER, roles="Insights Admin")

        self.assertFalse(is_admin(LEAVER))
        self.assertTrue(is_admin(NEWCOMER))

    # @feature settings.team-manage
    def test_every_process_knows_what_a_team_still_gives(self):
        source = self.source_of_a_team(LEAVER)
        swap_admin_role(LEAVER, "Insights User")
        self.set_team_permissions(1)
        self.assertEqual(get_teams(LEAVER), [TEAM])
        self.assertEqual(get_allowed_resources_for_user(DT.DATA_SOURCE, LEAVER), [source])

        with seen_by_another_process():
            frappe.delete_doc(DT.TEAM, TEAM, force=True, ignore_permissions=True)

        self.assertEqual(get_teams(LEAVER), [])
        self.assertEqual(get_allowed_resources_for_user(DT.DATA_SOURCE, LEAVER), [])

    # @feature settings.team-manage
    def test_an_answer_of_before_the_change_does_not_outlive_it(self):
        """A request in progress during a save still reads the old rows after it, and must not answer for the next ones."""
        self.source_of_a_team(LEAVER)
        create_user(NEWCOMER, roles="Insights User")
        self.assertEqual(set(get_teams(LEAVER)), {"Admin", TEAM})
        self.assertTrue(is_admin(LEAVER))
        self.assertFalse(is_admin(NEWCOMER))

        with answered_late_by_another_request():
            frappe.delete_doc(DT.TEAM, TEAM, force=True, ignore_permissions=True)
            create_user(NEWCOMER, roles="Insights Admin")

        self.assertEqual(get_teams(LEAVER), ["Admin"])
        self.assertTrue(is_admin(NEWCOMER))

    # @feature settings.team-manage
    def test_a_role_given_back_puts_the_person_back_in_the_admin_team(self):
        self.assertTrue(is_admin(LEAVER))
        with answered_late_by_another_request():
            swap_admin_role(LEAVER, "Insights User")
        self.assert_not_an_admin(LEAVER)

        frappe.get_doc("User", LEAVER).add_roles("Insights Admin")

        self.assertIn(LEAVER, members_of("Admin"))
        a_new_request()
        self.assertTrue(is_admin(LEAVER))

    # @feature settings.team-manage
    def test_a_person_who_asks_during_the_save_is_an_admin_after_it(self):
        """Frappe forgets the roles of a person before the commit. Whoever asks for them in between reads the old rows."""
        create_user(NEWCOMER, roles="Insights User")
        for change, expected in (
            (lambda: frappe.get_doc("User", NEWCOMER).add_roles("Insights Admin"), True),
            (lambda: swap_admin_role(NEWCOMER), False),
        ):
            before = frappe.get_roles(NEWCOMER)
            change()
            frappe.cache.hset("roles", NEWCOMER, before)
            frappe.db.after_commit.run()

            a_new_request()
            self.assertEqual("Insights Admin" in frappe.get_roles(NEWCOMER), expected)
            self.assertEqual(is_admin(NEWCOMER), expected)

    # @feature settings.team-manage
    def test_a_former_admin_keeps_no_list_of_sources_and_tables(self):
        self.set_team_permissions(1)
        kinds = (DT.DATA_SOURCE, DT.TABLE)
        for kind in kinds:
            self.assertEqual(
                set(get_allowed_resources_for_user(kind, LEAVER)), set(frappe.get_all(kind, pluck="name"))
            )

        with answered_late_by_another_request():
            swap_admin_role(LEAVER, "Insights User")

        for kind in kinds:
            self.assertEqual(get_allowed_resources_for_user(kind, LEAVER), [])

    # @feature settings.team-manage
    def test_a_save_undone_leaves_no_answer_behind(self):
        """Within one request, an answer read from rows that were rolled back goes with them."""
        create_user(NEWCOMER, roles="Insights User")
        frappe.db.savepoint("before_the_change")
        create_user(NEWCOMER, roles="Insights Admin")
        self.assertTrue(is_admin(NEWCOMER))

        frappe.db.rollback(save_point="before_the_change")
        frappe.clear_document_cache("User", NEWCOMER)
        frappe.db.after_rollback.run()

        self.assertNotIn(NEWCOMER, insights_team.admin_team_members())

    def save_admin_team(self, members):
        grants = next(team for team in get_teams_page() if team["name"] == "Admin")
        update_team(
            {
                "name": "Admin",
                "team_name": "Admin",
                "team_members": [{"user": member} for member in sorted(members)],
                "team_permissions": grants.get("team_permissions") or [],
            }
        )

    def source_of_a_team(self, member):
        source = (
            frappe.db.get_value(DT.DATA_SOURCE, {"is_site_db": 1})
            or frappe.get_all(DT.DATA_SOURCE, pluck="name", limit=1)[0]
        )
        frappe.get_doc(
            {
                "doctype": DT.TEAM,
                "team_name": TEAM,
                "team_members": [{"user": member}],
                "team_permissions": [{"resource_type": DT.DATA_SOURCE, "resource_name": source}],
            }
        ).insert(ignore_permissions=True)
        self.addCleanup(
            lambda: frappe.db.exists(DT.TEAM, TEAM)
            and frappe.delete_doc(DT.TEAM, TEAM, force=True, ignore_permissions=True)
        )
        return source

# //// Neoffice — added file (no upstream equivalent). The control behind the decision of the
# //// 2026-12-12 merge (v3.52.1): our own gate on shares and sources (neoffice-maintenance#1195) is
# //// replaced by upstream's `visibility` model, so this file pins what the model must still refuse.
"""An account that is not an Insights user reads no more than an anonymous visitor.

Upstream opens a dashboard or a chart to every signed-in account at the levels `Roles`
(the role must be held) and `Everyone`, and to anybody at `Public`. Three kinds of reader
are told apart here, as the project's rule asks for each change of permissions:

- the visitor (`Guest`), who reads `Public` content and nothing else;
- the portal account (`Website User`), a customer, who is a signed-in account but not a
  desk account: it reads exactly what the visitor reads, never less, never more;
- the desk account with no Insights role (`System User`), who also reads the content shared
  with `Everyone` and with a role it holds.

Neither reads a workbook, a query, a data source, a team or the data store, whatever is
shared with them: a share names an Insights user, and a person who left Insights keeps
the row until the role goes (a hook) or the migrate runs its patch. Two stacks read a
document and both are held here: Insights' own (`may_read`, which the app's pages and
dashboards use) and frappe's document API (`frappe.has_permission`, `frappe.client.get`),
which honours a share after the controller has refused.
"""

import frappe

from insights.patches.retire_shares_of_accounts_without_an_insights_role import execute as retire_shares
from insights.permissions import SHARED_DOCTYPES, has_doc_permission
from insights.resolver import SharedWithRoles, may_read, resolve_for_read
from insights.tests.base import InsightsIntegrationTestCase
from insights.tests.factories import (
    DT,
    as_user,
    create_test_chart,
    create_test_dashboard,
    create_test_query,
    create_test_workbook,
    create_user,
    delete_users,
    delete_workbooks,
)

OWNER = "reader_control_owner@test.com"
PORTAL = "reader_control_portal@test.com"
STAFF = "reader_control_staff@test.com"
HOLDER = "reader_control_holder@test.com"
GUEST = "Guest"
DESK_ROLE = "Reader Control Desk"
TITLE = "Reader Control Workbook"

PRIVATE_DOCTYPES = (DT.WORKBOOK, DT.QUERY, DT.DATA_SOURCE, DT.TABLE, DT.TEAM)
LEVELS = ("Private", "Roles", "Everyone", "Public")


class TestAReaderNeverSeesMoreThanAVisitor(InsightsIntegrationTestCase):
    @classmethod
    def before_class(cls):
        cls.cleanup()
        cls.make_desk_role()
        create_user(OWNER, first_name="Reader", last_name="Owner", roles="Insights User")
        create_user(PORTAL, first_name="Reader", last_name="Portal", user_type="Website User")
        # a desk account whose only role opens the desk: no Insights role
        create_user(STAFF, first_name="Reader", last_name="Staff", roles=DESK_ROLE)

        workbook = create_test_workbook(OWNER, title=TITLE)
        cls.workbook = workbook.name
        cls.query = create_test_query(OWNER, workbook.name, title="Reader Control Query").name
        cls.content = {}
        for level in LEVELS:
            chart = create_test_chart(OWNER, workbook.name, cls.query, title=f"Reader Control {level} Chart")
            dashboard = create_test_dashboard(
                OWNER, workbook.name, chart.name, title=f"Reader Control {level} Dashboard"
            )
            for doc in (chart, dashboard):
                doc.visibility = level
                doc.set("visible_to_roles", [{"role": "Desk User"}] if level == "Roles" else [])
                doc.save(ignore_permissions=True)
            cls.content[level] = {DT.CHART: chart.name, DT.DASHBOARD: dashboard.name}

        # the workbook is open to the organisation, and every item is shared with the two accounts
        frappe.share.add(
            DT.WORKBOOK, workbook.name, everyone=1, read=1, notify=0, flags={"ignore_share_permission": True}
        )
        for user in (PORTAL, STAFF):
            for doctype, name in [(DT.WORKBOOK, workbook.name), (DT.QUERY, cls.query)] + [
                (doctype, name) for level in cls.content.values() for doctype, name in level.items()
            ]:
                # written as the row of a person who used Insights once: the share dialog refuses these
                frappe.get_doc(
                    {
                        "doctype": "DocShare",
                        "share_doctype": doctype,
                        "share_name": name,
                        "user": user,
                        "read": 1,
                    }
                ).db_insert()
        cls.rows_before = cls.shares_of(PORTAL, STAFF)
        # the rows are what a migrate of the old data finds; the patch removes them
        retire_shares()
        cls.rows_after = cls.shares_of(PORTAL, STAFF)

    @classmethod
    def make_desk_role(cls):
        if not frappe.db.exists("Role", DESK_ROLE):
            frappe.get_doc({"doctype": "Role", "role_name": DESK_ROLE, "desk_access": 1}).insert(
                ignore_permissions=True
            )

    @classmethod
    def shares_of(cls, *users):
        # frappe keeps a share of the User document itself for each account: only the ones on Insights content count
        return frappe.db.count("DocShare", {"user": ["in", users], "share_doctype": ["in", SHARED_DOCTYPES]})

    @classmethod
    def after_class(cls):
        cls.cleanup()

    @classmethod
    def cleanup(cls):
        for name in frappe.get_all(DT.WORKBOOK, filters={"title": ["like", f"{TITLE}%"]}, pluck="name"):
            frappe.db.delete("DocShare", {"share_doctype": DT.WORKBOOK, "share_name": name})
        frappe.db.delete("DocShare", {"user": ["in", [PORTAL, STAFF, HOLDER]]})
        delete_workbooks(title_prefix=TITLE)
        delete_users(OWNER, PORTAL, STAFF, HOLDER)
        if frappe.db.exists("Role", DESK_ROLE):
            frappe.delete_doc("Role", DESK_ROLE, force=True, ignore_permissions=True)

    def levels_read_by(self, user, doctype):
        """The levels whose `doctype` document `user` reads through Insights' own check.

        frappe's document API refuses all of them to these accounts: it has no role to
        read the doctype with, and the shares that could stand in for one were removed.
        """
        read = set()
        for level, names in self.content.items():
            name = names[doctype]
            document = frappe.get_doc(doctype, name)
            if may_read(document, user):
                read.add(level)
            with as_user(user):
                self.assertFalse(
                    frappe.has_permission(doctype, "read", doc=name, user=user),
                    f"{user} opens {doctype} {level} through frappe's document API",
                )
                try:
                    listed = frappe.get_list(doctype, filters={"name": name}, pluck="name")
                except frappe.PermissionError:
                    listed = []
                self.assertEqual(listed, [], f"{user} lists {doctype} {level} through frappe")
        return read

    def test_the_accounts_are_what_the_cases_say(self):
        self.assertEqual(frappe.db.get_value("User", PORTAL, "user_type"), "Website User")
        self.assertEqual(frappe.db.get_value("User", STAFF, "user_type"), "System User")
        for user in (PORTAL, STAFF):
            self.assertFalse({"Insights User", "Insights Admin"} & set(frappe.get_roles(user)))

    def test_the_old_rows_of_accounts_without_the_role_are_gone_after_the_patch(self):
        self.assertGreater(self.rows_before, 0)
        self.assertEqual(self.rows_after, 0)
        # and it is safe to run again
        retire_shares()
        self.assertEqual(self.shares_of(PORTAL, STAFF), 0)

    def test_a_share_goes_when_its_person_loses_the_insights_role(self):
        holder = create_user(
            HOLDER, first_name="Reader", last_name="Holder", roles=[DESK_ROLE, "Insights User"]
        )
        private = self.content["Private"][DT.CHART]
        frappe.share.add(
            DT.CHART, private, user=HOLDER, read=1, notify=0, flags={"ignore_share_permission": True}
        )
        with as_user(HOLDER):
            self.assertTrue(frappe.has_permission(DT.CHART, "read", doc=private, user=HOLDER))

        holder.remove_roles("Insights User")

        self.assertEqual(self.shares_of(HOLDER), 0)
        with as_user(HOLDER):
            self.assertFalse(frappe.has_permission(DT.CHART, "read", doc=private, user=HOLDER))

    def test_a_visitor_reads_public_content_only(self):
        for doctype in (DT.CHART, DT.DASHBOARD):
            self.assertEqual(self.levels_read_by(GUEST, doctype), {"Public"}, doctype)

    def test_a_portal_account_reads_what_a_visitor_reads(self):
        """A signed-in account never sees less than a visitor, and a customer never sees more."""
        for doctype in (DT.CHART, DT.DASHBOARD):
            self.assertEqual(
                self.levels_read_by(PORTAL, doctype), self.levels_read_by(GUEST, doctype), doctype
            )

    def test_a_portal_account_is_refused_with_the_words_a_visitor_gets(self):
        """The refusal of a board shared with roles names them to a desk account, who can ask an admin for one."""
        dashboard = self.content["Roles"][DT.DASHBOARD]
        doc = frappe.get_doc(DT.DASHBOARD, dashboard)
        doc.set("visible_to_roles", [{"role": "Report Manager"}])
        doc.save(ignore_permissions=True)
        self.addCleanup(self.share_with_the_desk_again, dashboard)

        refusals = {}
        for user in (GUEST, PORTAL, STAFF):
            with as_user(user), self.assertRaises(frappe.PermissionError) as raised:
                resolve_for_read(DT.DASHBOARD, dashboard)
            refusals[user] = (type(raised.exception), str(raised.exception))

        self.assertEqual(refusals[PORTAL], refusals[GUEST])
        self.assertIs(refusals[STAFF][0], SharedWithRoles)

    @staticmethod
    def share_with_the_desk_again(dashboard):
        doc = frappe.get_doc(DT.DASHBOARD, dashboard)
        doc.set("visible_to_roles", [{"role": "Desk User"}])
        doc.save(ignore_permissions=True)

    def test_a_desk_account_without_an_insights_role_reads_what_is_open_to_it(self):
        for doctype in (DT.CHART, DT.DASHBOARD):
            self.assertEqual(self.levels_read_by(STAFF, doctype), {"Roles", "Everyone", "Public"}, doctype)

    def test_a_share_names_an_insights_user_so_it_opens_nothing_to_these_accounts(self):
        """Every private item above is shared with both accounts, and neither reads it."""
        for user in (PORTAL, STAFF):
            for doctype in (DT.CHART, DT.DASHBOARD):
                private = self.content["Private"][doctype]
                self.assertFalse(
                    has_doc_permission(frappe.get_doc(doctype, private), "read", user),
                    f"{user} reads the private {doctype} through a share",
                )

    def test_nothing_else_of_insights_is_readable_by_them(self):
        """The probe is what the browser sends: `frappe.client.get_list`, from their own session."""
        from frappe.client import get, get_list

        for user in (PORTAL, STAFF, GUEST):
            with as_user(user):
                for doctype in PRIVATE_DOCTYPES:
                    try:
                        rows = get_list(doctype, fields=["name"], limit_page_length=5)
                    except frappe.PermissionError:
                        rows = []
                    self.assertEqual(rows, [], f"{user} lists {doctype}")

                for doctype, name in ((DT.WORKBOOK, self.workbook), (DT.QUERY, self.query)):
                    with self.assertRaises(frappe.PermissionError, msg=f"{user} opens {doctype}"):
                        get(doctype, name)

    def test_the_organisation_share_of_a_workbook_does_not_reach_them(self):
        for user in (PORTAL, STAFF):
            with as_user(user):
                try:
                    listed = frappe.get_list(DT.WORKBOOK, pluck="name")
                except frappe.PermissionError:
                    listed = []
                self.assertNotIn(self.workbook, listed)
                with self.assertRaises(frappe.PermissionError):
                    frappe.get_doc(DT.WORKBOOK, self.workbook).check_permission("read")

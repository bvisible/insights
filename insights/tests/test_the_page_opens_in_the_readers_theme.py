# //// Neoffice — added file (no upstream equivalent): the tests of `page_theme` in `www/_insights.py`.
"""A page of Insights opens in the reader's desk theme, and light for a visitor."""

import frappe

from insights.tests.base import InsightsIntegrationTestCase
from insights.tests.factories import as_user, create_user, delete_users
from insights.www._insights import get_context

READER = "page_theme_reader@test.com"


class TestThePageOpensInTheReadersTheme(InsightsIntegrationTestCase):
    def setUp(self):
        super().setUp()
        create_user(READER, roles="Insights User")

    def tearDown(self):
        delete_users(READER)
        super().tearDown()

    def theme_for(self, user):
        with as_user(user):
            context = frappe._dict()
            get_context(context)
            return context.boot["page_theme"]

    def test_the_page_says_the_readers_desk_theme(self):
        for desk_theme, page_theme in (
            ("Dark", "dark"),
            ("Automatic", "system"),
            ("Light", "light"),
            ("", "light"),
        ):
            with self.subTest(desk_theme):
                frappe.db.set_value("User", READER, "desk_theme", desk_theme)
                self.assertEqual(self.theme_for(READER), page_theme)

    def test_a_visitor_reads_a_light_page(self):
        # whatever the account of the visitors holds: the server draws a dashboard's picture as one
        before = frappe.db.get_value("User", "Guest", "desk_theme")
        frappe.db.set_value("User", "Guest", "desk_theme", "Dark")
        self.addCleanup(frappe.db.set_value, "User", "Guest", "desk_theme", before)
        self.assertEqual(self.theme_for("Guest"), "light")

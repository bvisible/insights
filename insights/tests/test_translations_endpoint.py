# //// Neoffice — added file (no upstream equivalent): the screens of Insights read Insights' own catalogue first
# //// (neoffice-maintenance#1195).
"""`get_all_translations` merges every installed app, last one winning. An app
installed after Insights that translates the same English word another way took
the word from Insights' screens: « Open » read « Ouvert » on the template library.
"""

from unittest.mock import patch

import frappe
from frappe.tests import UnitTestCase

from insights.api import translations

EVERY_APP = {"Open": "Ouvert", "Close": "Fermer", "Sales Invoice": "Facture de vente"}
INSIGHTS = {"Open": "Ouvrir"}
PERSON = {"Close": "Clore"}


def own_catalogue(language, apps=None):
    return INSIGHTS if apps == ["insights"] else EVERY_APP


class TestTranslationsEndpoint(UnitTestCase):
    # create=True: the module before the fix imports neither, and must fail on the words, not on the patch
    def call(self, asked="get_translations"):
        with (
            patch.object(translations, "get_all_translations", return_value=dict(EVERY_APP)),
            patch.object(translations, "get_translations_from_apps", side_effect=own_catalogue, create=True),
            patch.object(translations, "get_user_translations", return_value=dict(PERSON), create=True),
            patch.object(frappe.db, "get_single_value", return_value="fr"),
            patch.object(frappe.db, "get_value", return_value="fr"),
        ):
            return getattr(translations, asked)()

    def test_insights_words_beat_another_apps(self):
        self.assertEqual(self.call()["Open"], "Ouvrir")

    def test_a_word_insights_does_not_have_stays(self):
        self.assertIn("Close", self.call())

    def test_a_translation_written_on_the_site_still_wins(self):
        self.assertEqual(self.call()["Close"], "Clore")

    def test_the_page_brings_the_words_of_insights_and_no_others(self):
        # the same words as the catalogue that arrives later: nothing changes on screen when it does
        self.assertEqual(self.call("get_page_words"), {"Open": "Ouvrir", "Close": "Clore"})

    def test_the_page_has_the_fields_of_the_list_filters(self):
        fields = ("Title", "Workbook", "Query", "Data Source", "Table", "Chart", "Dashboard")
        self.assertEqual([word for word in fields if word not in translations._own_words()], [])

    def test_a_word_said_in_a_context_is_asked_with_it(self):
        self.assertIn("Created By:A filter field", translations._own_words())

    def test_the_page_carries_them(self):
        from insights.www._insights import get_context

        context = frappe._dict()
        with patch("insights.www._insights.get_page_words", return_value={"Open": "Ouvrir"}):
            get_context(context)
        self.assertEqual(context.boot["translatedMessages"], {"Open": "Ouvrir"})

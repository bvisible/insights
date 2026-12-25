# //// Neoffice — added file (no upstream equivalent). The picture of a dashboard belongs to Administrator once it is drawn,
# //// so the person who drew it could not draw it again (see `create_preview_file`).
"""Whoever changes a dashboard gets its picture drawn again, the first time and the times after."""

import io
from pathlib import Path
from unittest.mock import patch

import frappe
from PIL import Image

from insights.insights.doctype.insights_dashboard_v3 import insights_dashboard_v3 as dashboard_module
from insights.tests.base import InsightsIntegrationTestCase
from insights.tests.factories import DT, as_user, create_test_dashboard, create_test_workbook, delete_users
from insights.tests.permissions_utils import USER_1, USER_2, create_test_users

EDITOR = USER_1
SOMEBODY_ELSE = USER_2


def picture(color: str) -> bytes:
    image = io.BytesIO()
    Image.new("RGB", (2, 2), color).save(image, "JPEG")
    return image.getvalue()


class TestAnEditorDrawsThePreviewAgain(InsightsIntegrationTestCase):
    SAVEPOINT = "test_an_editor_draws_the_preview_again"

    @classmethod
    def before_class(cls):
        create_test_users()

    @classmethod
    def after_class(cls):
        delete_users(EDITOR, SOMEBODY_ELSE)

    def board(self) -> str:
        workbook = create_test_workbook(EDITOR, title="Drawn Again Workbook").name
        name = create_test_dashboard(EDITOR, workbook, title="Drawn Again Dashboard", items=[]).name
        # the rows go with the savepoint, the picture on the disk does not
        picture_on_disk = frappe.get_site_path(
            "private", "files", f"{name}{dashboard_module.PREVIEW_FILE_SUFFIX}"
        )
        self.addCleanup(Path(picture_on_disk).unlink, missing_ok=True)
        return name

    def draw(self, dashboard: str, color: str) -> str:
        """What the job queued by a change of the dashboard does, as the person who changed it."""
        with as_user(EDITOR), patch.object(dashboard_module, "get_page_preview", return_value=picture(color)):
            return frappe.get_doc(DT.DASHBOARD, dashboard).generate_dashboard_preview()

    def file_of(self, dashboard: str):
        return frappe.get_doc(
            "File", {"file_name": f"{dashboard}{dashboard_module.PREVIEW_FILE_SUFFIX}", "is_private": 1}
        )

    def test_the_second_change_draws_the_picture_again(self):
        dashboard = self.board()
        first = self.draw(dashboard, "red")
        self.assertEqual(self.file_of(dashboard).owner, "Administrator")

        second = self.draw(dashboard, "blue")

        self.assertNotEqual(first, second, "the address changes, or a browser keeps showing the old picture")
        self.assertEqual(frappe.db.get_value(DT.DASHBOARD, dashboard, "preview_image"), second)
        with open(self.file_of(dashboard).get_full_path(), "rb") as drawn:
            self.assertEqual(drawn.read(), picture("blue"))
        self.assertEqual(self.file_of(dashboard).owner, "Administrator")

    def test_a_file_somebody_made_under_this_name_is_not_taken_over(self):
        dashboard = self.board()
        with as_user(SOMEBODY_ELSE):
            theirs = frappe.get_doc(
                {
                    "doctype": "File",
                    "file_name": f"{dashboard}{dashboard_module.PREVIEW_FILE_SUFFIX}",
                    "is_private": 1,
                    "content": picture("green"),
                }
            ).insert()

        with self.assertRaises(frappe.PermissionError):
            self.draw(dashboard, "red")

        self.assertEqual(frappe.db.get_value("File", theirs.name, "owner"), SOMEBODY_ELSE)
        self.assertFalse(frappe.db.get_value(DT.DASHBOARD, dashboard, "preview_image"))

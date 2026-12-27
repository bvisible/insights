# Copyright (c) 2022, Frappe Technologies Pvt. Ltd. and Contributors
# GNU GPLv3 License. See license.txt


import frappe

from insights.api.translations import get_page_words  # //// Neoffice — added import, see the boot below
from insights.hooks import insights_path

no_cache = 1


# //// Neoffice — added function: the light or the dark the page opens in. Upstream opens it light for everybody;
# //// `helpers/page_theme.ts` reads this one, for the pages the cockpit is not on (a workbook, a shared dashboard).
def page_theme() -> str:
    """The reader's desk theme, « system » for Automatic. Light for a visitor, who has none.

    The server draws the picture of a dashboard as a visitor too: a thumbnail stays light whoever saved it.
    """
    if frappe.session.user == "Guest":
        return "light"
    desk_theme = frappe.db.get_value("User", frappe.session.user, "desk_theme")
    return {"Dark": "dark", "Automatic": "system"}.get(desk_theme, "light")


def get_context(context):
    try:
        from frappe.integrations.frappe_providers.frappecloud_billing import is_fc_site
    except ImportError:

        def is_fc_site():
            return False

    csrf_token = frappe.sessions.get_csrf_token()
    context.boot = {
        "csrf_token": csrf_token,
        "site_name": frappe.local.site,
        "is_fc_site": is_fc_site(),
        "socketio_port": frappe.conf.get("socketio_port"),
        "insights_path": f"/{insights_path}",
        # //// Neoffice — the reader's language. The page is `<html lang="en">` for everybody and upstream writes
        # //// « 2 weeks ago » whatever the language; `helpers/timeAgo.ts` reads it (neoffice-maintenance#1354).
        "user_lang": frappe.local.lang or "en",
        # //// Neoffice — see the function
        "page_theme": page_theme(),
        # //// Neoffice — see the function: `translation.ts` reads `window.translatedMessages`
        "translatedMessages": get_page_words(),
    }

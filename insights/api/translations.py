from contextlib import suppress  # //// Neoffice — added import, for get_translations below
from functools import lru_cache  # //// Neoffice — added import, for _own_words below

import frappe
from frappe.gettext.translate import get_catalog  # //// Neoffice — added import, for _own_words below

# //// Neoffice — added imports (get_translations_from_apps, get_user_translations), for get_translations below.
from frappe.translate import get_all_translations, get_translations_from_apps, get_user_translations


# //// Neoffice — the reason on the def line is ours: open to guests, the guard of new web methods asks why (#1195)
@frappe.whitelist(allow_guest=True, methods=["GET"])
def get_translations():  # permission-check: ok the site's catalogue of interface words, the same for every visitor; no record is read
    language = None
    if frappe.session.user != "Guest":
        language = frappe.db.get_value("User", frappe.session.user, "language")
    if not language:
        language = frappe.db.get_single_value("System Settings", "language")
    # //// Neoffice — the screens of Insights read Insights' own catalogue first. `get_all_translations` merges every
    # //// installed app, and an app installed after Insights that gives the same English word another sense wins: the
    # //// « Open » button of the template library read « Ouvert » (an open state) instead of Insights' « Ouvrir »
    # //// (neoffice-maintenance#1195). A translation a person wrote on the site (Translation doctype) still wins.
    translations = dict(get_all_translations(language))
    if not language:
        return translations
    translations.update(get_translations_from_apps(language, apps=["insights"]))
    with suppress(Exception):
        translations.update(get_user_translations(language))
    return translations


# //// Neoffice — added function: the words Insights writes, as its screens ask for them. One reading per process: the
# //// file changes only with the code. A word the template does not have still comes with the whole catalogue.
@lru_cache(maxsize=1)
def _own_words() -> tuple[str, ...]:
    words = {}
    for message in get_catalog("insights"):
        source = message.id[0] if isinstance(message.id, list | tuple) else message.id
        if source:
            words[source] = None
            if message.context:
                words[f"{source}:{message.context}"] = None
    return tuple(words)


# //// Neoffice — added function: Insights' own words come in the page (`www/_insights.py`). Upstream only fetches them
# //// once the page runs, with the 100,000 others of the site: a word a screen reads once, while it is set up (the
# //// fields of a list's filter, the fields of a connection, the operators), was read before they arrived and stayed in
# //// English (neoffice-maintenance#1354). To drop once upstream waits for the words, or sends them in the page.
def get_page_words() -> dict[str, str]:
    """What `get_translations` answers to this reader, for the words of Insights only."""
    translations = get_translations()
    return {word: translations[word] for word in _own_words() if translations.get(word)}

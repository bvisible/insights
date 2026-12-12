# //// Neoffice — added file (no upstream equivalent). Upstream tests are written against Frappe
# //// v16 and CI runs only there; ours runs on Frappe v15 too. What a test reaches for that v15
# //// spells differently or lacks lives here, so a test names the thing and not the version.
# //// To delete when the fleet runs Frappe v16: every helper below then forwards to v16 alone.
"""The few Frappe v16 names the upstream tests use, with their Frappe v15 equivalent."""

import frappe
from werkzeug.datastructures import Headers

# the busy answer of a full data store: the class Frappe v16 raises, or the shim the app raises on v15
from insights.compat import ServiceUnavailableError

try:
    from frappe.tests.utils import patch_hooks
except ImportError:  # Frappe v16 has it as a method of its test case; the tests that need it are v15 ones

    def patch_hooks(overridden_hooks):
        raise NotImplementedError("this Frappe has no patch_hooks helper")


def forget_db_tables() -> None:
    """Drop the cached list of the site's tables (a test that renames a table needs it)."""
    if (client_cache := getattr(frappe, "client_cache", None)) is not None:
        client_cache.delete_value("db_tables")
    else:
        frappe.cache.delete_key("db_tables")


def forget_table_columns(table: str) -> None:
    """Drop the cached columns of `table` (`tabInsights Chart v3`, for instance)."""
    if (client_cache := getattr(frappe, "client_cache", None)) is not None:
        client_cache.delete_value(f"table_columns::{table}")
    else:
        frappe.cache.hdel("table_columns", table)


def forget_defaults(user: str) -> None:
    """Drop the cached defaults of `user`."""
    if (client_cache := getattr(frappe, "client_cache", None)) is not None:
        client_cache.delete_value(f"defaults::{user}")
    else:
        from frappe.cache_manager import clear_defaults_cache

        clear_defaults_cache(user)


def new_response_headers() -> Headers:
    """Empty response headers for a request a test makes by hand.

    Frappe v16 always has `frappe.local.response_headers`; v15 has it only while it
    answers a request, and the app reads it only when it is there.
    """
    existing = getattr(frappe.local, "response_headers", None)
    return existing.__class__() if existing is not None else Headers()


# Our sites, and the CI bench, run with server scripts off (insights/tests/base.py explains). A
# test that runs a script query, or reads a sandbox's refusals, has nothing to read there.
import unittest  # noqa: E402

from frappe.utils.safe_exec import is_safe_exec_enabled  # noqa: E402

needs_server_scripts = unittest.skipUnless(
    is_safe_exec_enabled(), "the test runs a script query, and server scripts are off on our sites"
)


def operational_errors() -> tuple[type[Exception], ...]:
    """The classes a refused SQL statement raises: Frappe v16 raises mysqlclient's, Frappe v15 pymysql's,
    and the ibis backend that runs a native query always raises mysqlclient's."""
    errors = [frappe.db.OperationalError]
    try:
        import MySQLdb

        errors.append(MySQLdb.OperationalError)
    except ImportError:
        pass
    return tuple(errors)

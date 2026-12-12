# //// Neoffice — added import, for the subTest override below.
import contextlib
import inspect
import sys
from contextlib import ExitStack
from typing import ClassVar
from unittest.mock import patch

import frappe
from frappe.database.database import Database
from frappe.tests import IntegrationTestCase
from frappe.utils import background_jobs

# //// Neoffice — added import, used by _callTestMethod and subTest below.
from frappe.utils.safe_exec import ServerScriptNotEnabled

from insights.insights.doctype.insights_data_source_v3 import data_warehouse
from insights.insights.doctype.insights_data_source_v3.connectors import duckdb
from insights.tests.factories import as_user, is_visible

# //// Neoffice — added, the skip reason of _callTestMethod and subTest below.
SERVER_SCRIPTS_OFF = "the fixture needs server scripts (server_script_enabled), off on our sites"


def get_whitelisted_caller():
    """The innermost whitelisted function on the call stack.

    Innermost, because `run_doc_method` accepts GET and Frappe checks the
    document method it dispatches to on its own.
    """
    functions = {inspect.unwrap(fn).__code__: fn for fn in frappe.whitelisted}
    frame = sys._getframe(2)
    while frame:
        if fn := functions.get(frame.f_code):
            return fn
        frame = frame.f_back


def watch_get_writes(writes: list[str]) -> ExitStack:
    """Record every write that a GET request would keep.

    Frappe rolls back the database after a GET request, and drops the jobs
    enqueued after commit with it. So a cross-site link to an endpoint changes
    nothing unless the endpoint commits, enqueues a job that does not wait for
    the commit, or writes to DuckDB. Such an endpoint must accept only POST.
    """

    def record(write):
        fn = get_whitelisted_caller()
        if (
            fn
            and fn.__module__.startswith("insights.")
            and "GET" in frappe.allowed_http_methods_for_whitelisted_func[fn]
        ):
            writes.append(f"{fn.__module__}.{fn.__qualname__} {write} but accepts GET")

    def watch(owner, name, write, is_write=lambda *args, **kwargs: True):
        original = getattr(owner, name)

        def watcher(*args, **kwargs):
            if is_write(*args, **kwargs):
                record(write)
            return original(*args, **kwargs)

        return patch.object(owner, name, watcher)

    def opens_for_write(path, read_only=True, *args, **kwargs):
        return not read_only

    def runs_without_commit(*args, enqueue_after_commit=False, **kwargs):
        return not enqueue_after_commit

    stack = ExitStack()
    stack.enter_context(watch(Database, "commit", "commits"))
    stack.enter_context(watch(background_jobs, "enqueue", "enqueues a job", runs_without_commit))
    stack.enter_context(watch(frappe, "enqueue", "enqueues a job", runs_without_commit))
    for module in (duckdb, data_warehouse):
        stack.enter_context(watch(module, "open_local_duckdb", "writes to DuckDB", opens_for_write))
    return stack


class InsightsIntegrationTestCase(IntegrationTestCase):
    SAVEPOINT = None
    COMMIT_AFTER_CLASS_SETUP = True
    COMMIT_AFTER_CLASS_TEARDOWN = True
    COMMIT_AFTER_TEST_SETUP = False
    COMMIT_AFTER_TEST_TEARDOWN = False

    @classmethod
    def before_class(cls):
        pass

    @classmethod
    def after_class(cls):
        pass

    def before_test(self):
        pass

    def after_test(self):
        pass

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.get_writes = []
        cls.addClassCleanup(watch_get_writes(cls.get_writes).close)
        with as_user("Administrator"):
            cls.before_class()
            if cls.COMMIT_AFTER_CLASS_SETUP:
                # A suite's fixture rows are read back by a data source's own
                # connection — Site DB opens its own `ibis.mysql.connect`, which
                # cannot see this transaction.
                frappe.db.commit()  # nosemgrep
        cls.assert_no_get_writes()

    @classmethod
    def assert_no_get_writes(cls):
        writes, cls.get_writes[:] = list(dict.fromkeys(cls.get_writes)), []
        if writes:
            raise AssertionError("Pass methods=['POST'] to their whitelist decorator:\n" + "\n".join(writes))

    @classmethod
    def tearDownClass(cls):
        try:
            with as_user("Administrator"):
                cls.after_class()
                if cls.COMMIT_AFTER_CLASS_TEARDOWN:
                    # setUpClass committed, so the runner's rollback would leave
                    # the fixtures behind; the cleanup has to commit too.
                    frappe.db.commit()  # nosemgrep
        finally:
            super().tearDownClass()

    def setUp(self):
        super().setUp()
        # //// Neoffice — added. run_doc_method appends to frappe.response.docs, which a
        # //// request sets up; under our frappe's test runner an earlier test can leave
        # //// frappe.response without it, and 12 tests died on AttributeError depending on
        # //// the order they ran in. Drop once our frappe fork's test runner sets it.
        response = getattr(frappe.local, "response", None)
        if response is None:
            frappe.local.response = frappe._dict(docs=[])
        elif response.get("docs") is None:
            response["docs"] = []
        self.original_user = frappe.session.user
        self.addCleanup(frappe.set_user, self.original_user)
        frappe.set_user("Administrator")
        self.addCleanup(self.assert_no_get_writes)
        self.before_test()
        if self.SAVEPOINT:
            frappe.db.savepoint(self.SAVEPOINT)
        elif self.COMMIT_AFTER_TEST_SETUP:
            # Same reason as setUpClass: the data source's own connection reads
            # what before_test seeded.
            frappe.db.commit()  # nosemgrep

    def tearDown(self):
        try:
            frappe.set_user("Administrator")
            if self.SAVEPOINT:
                frappe.db.rollback(save_point=self.SAVEPOINT)
            self.after_test()
            if self.COMMIT_AFTER_TEST_TEARDOWN and not self.SAVEPOINT:
                # setUp committed, so after_test's cleanup has to commit as well.
                frappe.db.commit()  # nosemgrep
        finally:
            super().tearDown()

    # //// Neoffice — added. Our sites, and the CI bench, run with server scripts off
    # //// (server_script_enabled: 0). A script query goes through safe_exec, which then
    # //// refuses: 26 tests whose fixture is a script query died on ServerScriptNotEnabled
    # //// before reaching what they test. Such a test is skipped where safe_exec is off
    # //// and still runs where it is on.
    def _callTestMethod(self, method):
        try:
            return super()._callTestMethod(method)
        except ServerScriptNotEnabled:
            self.skipTest(SERVER_SCRIPTS_OFF)

    # //// Neoffice — added, same reason as _callTestMethod, for a fixture a test's own setUp builds.
    def _callSetUp(self):
        try:
            super()._callSetUp()
        except ServerScriptNotEnabled:
            self.skipTest(SERVER_SCRIPTS_OFF)

    # //// Neoffice — added. Frappe v16's test case has patch_hooks(); Frappe v15 has the same
    # //// thing as a function of frappe.tests.utils. To delete when the fleet runs Frappe v16.
    def patch_hooks(self, overridden_hooks):
        if (own := getattr(super(), "patch_hooks", None)) is not None:
            return own(overridden_hooks)
        from frappe.tests.utils import patch_hooks

        return patch_hooks(overridden_hooks)

    # //// Neoffice — added, same reason as _callTestMethod: an error inside a subTest is
    # //// recorded by the subTest itself and never reaches _callTestMethod.
    @contextlib.contextmanager
    def subTest(self, msg=None, **params):
        with super().subTest(msg, **params):
            try:
                yield
            except ServerScriptNotEnabled:
                self.skipTest(SERVER_SCRIPTS_OFF)

    def as_user(self, user):
        return as_user(user)

    def set_team_permissions(self, enabled):
        """Turn `enable_permissions` on or off for one test.

        The setting scopes data sources and tables to teams. It has never scoped
        a workbook's contents, so a rule over those has to hold either way. The
        allowed-resource lookup is site-cached, so the cache goes with it.
        """
        from insights.insights.doctype.insights_team.insights_team import clear_cache

        original = frappe.db.get_single_value("Insights Settings", "enable_permissions")
        frappe.db.set_single_value("Insights Settings", "enable_permissions", enabled)
        clear_cache()
        self.addCleanup(clear_cache)
        self.addCleanup(frappe.db.set_single_value, "Insights Settings", "enable_permissions", original)

    def descriptions(self, result):
        """The `description` column of a result, sorted.

        The test tables have one text column, so a sorted list of it is how
        these suites compare the rows a read returned.
        """
        return sorted(row["description"] for row in result["rows"])

    def make_status_permlevel(self):
        """Put `ToDo.status` behind permlevel 1, which no role here holds."""
        self.set_status_property("permlevel", 1, "Int")

    def make_status_masked(self):
        """Mask `ToDo.status`. No role here holds the mask permission."""
        self.set_status_property("mask", 1, "Check")

    def set_status_property(self, property, value, property_type):
        setter = frappe.get_doc(
            {
                "doctype": "Property Setter",
                "doctype_or_field": "DocField",
                "doc_type": "ToDo",
                "field_name": "status",
                "property": property,
                "value": value,
                "property_type": property_type,
            }
        ).insert(ignore_permissions=True)
        frappe.clear_cache(doctype="ToDo")

        def restore():
            frappe.delete_doc("Property Setter", setter.name, force=True, ignore_permissions=True)
            frappe.clear_cache(doctype="ToDo")

        self.addCleanup(restore)

    def assert_visible_to(self, user, doctype, name, message=None):
        with self.as_user(user):
            self.assertTrue(
                is_visible(doctype, name),
                message or f"{doctype} {name} should be visible to {user}",
            )

    def assert_not_visible_to(self, user, doctype, name, message=None):
        with self.as_user(user):
            self.assertFalse(
                is_visible(doctype, name),
                message or f"{doctype} {name} should not be visible to {user}",
            )


class FakeDataSource(dict):
    """Enough of a data source for a connector to read."""

    DEFAULTS: ClassVar[dict] = {
        "host": "db.internal",
        "port": 5432,
        "username": "svc",
        "database_name": "analytics",
        "schema": "",
        "connection_string": None,
        "use_ssl": 1,
        "ssl_ca": None,
    }

    def __init__(self, **fields):
        super().__init__(self.DEFAULTS | fields)

    def __getattr__(self, name):
        return self.get(name)

    def __setattr__(self, name, value):
        self[name] = value

    # //// Neoffice — our connectors read the connection string and the service-account key
    # //// through get_password(fieldname), so the fake answers for a field name as well.
    def get_password(self, fieldname="password", raise_exception=False):
        return "secret" if fieldname == "password" else self.get(fieldname)

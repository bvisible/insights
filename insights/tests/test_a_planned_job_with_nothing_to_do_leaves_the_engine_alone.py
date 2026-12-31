# //// Neoffice — added file (no upstream equivalent): the test of insights/planned_jobs.py.
"""A background worker keeps what its jobs load. The engine of Insights (ibis, pandas, pyarrow, duckdb) weighs more than
100 MB there, and the planned jobs of Insights run every few minutes on every site: the engine is loaded for a job that has
something to do, never before."""

import sys
from contextlib import contextmanager
from unittest.mock import patch

import frappe
from frappe.utils import add_to_date, now_datetime

from insights import hooks
from insights.tests.base import InsightsIntegrationTestCase

ENGINE = {"ibis", "pandas", "pyarrow", "duckdb"}
# what gives each job something to do
WORK = {
    "send_alerts": ("Insights Alert", {"disabled": 0}),
    "sync_tables": ("Insights Table v3", {"stored": 1}),
    "update_failed_sync_status": ("Insights Table Import Log", {"status": "In Progress"}),
    "run_scheduled_imports": ("Insights Table Import Job", {"enabled": 1, "schedule": "0 * * * *"}),
}


def planned_jobs() -> dict[str, str]:
    """The planned jobs by name. Not the weekly one: it opens the data store, which is its work."""
    return {
        method.rpartition(".")[2]: method
        for when, methods in hooks.scheduler_events.items()
        if when != "weekly"
        for method in methods
    }


class RefuseTheEngine:
    @staticmethod
    def find_spec(name, path=None, target=None):
        if name.partition(".")[0] in ENGINE:
            raise AssertionError(f"{name} is loaded")


@contextmanager
def a_worker_that_just_started():
    """Nothing of Insights is loaded yet, and its engine cannot be."""
    with patch.dict(sys.modules), patch.object(sys, "meta_path", [RefuseTheEngine, *sys.meta_path]):
        for name in list(sys.modules):
            if name.partition(".")[0] in {"insights", *ENGINE}:
                del sys.modules[name]
        yield


class TestPlannedJobs(InsightsIntegrationTestCase):
    # these tests empty whole doctypes, the table list of Site DB among them, and the class commits when it ends: without this,
    # a test played later found tabToDo unlisted, on the days the order put it there
    SAVEPOINT = "test_planned_jobs"

    def test_no_job_loads_the_engine_on_a_site_where_it_has_nothing_to_do(self):
        jobs = planned_jobs()
        self.assertEqual(set(jobs), {*WORK, "run_site_scan"})
        for doctype, _ in WORK.values():
            frappe.db.delete(doctype)
        for name, job in jobs.items():
            with self.subTest(job=name), a_worker_that_just_started():
                frappe.get_attr(job)()

    def test_a_job_with_something_to_do_is_the_one_of_upstream(self):
        upstream = {
            "send_alerts": "insights.insights.doctype.insights_alert.insights_alert",
            "sync_tables": "insights.api.data_store",
            "run_scheduled_imports": "insights.insights.doctype.insights_table_import_job.insights_table_import_job",
        }
        for name, module in upstream.items():
            doctype, values = WORK[name]
            with self.subTest(job=name), patch(f"{module}.{name}") as job:
                frappe.db.delete(doctype)
                frappe.get_attr(planned_jobs()[name])()
                job.assert_not_called()
                frappe.get_doc({"doctype": doctype, "name": f"work for {name}", **values}).db_insert()
                frappe.get_attr(planned_jobs()[name])()
                job.assert_called_once_with()

    def test_an_import_that_stopped_is_still_said_failed(self):
        doctype, values = WORK["update_failed_sync_status"]
        frappe.db.delete(doctype)
        stopped = {"name": "an import that stopped", "creation": add_to_date(now_datetime(), days=-1)}
        frappe.get_doc({"doctype": doctype, **stopped, **values}).db_insert()
        frappe.get_attr(planned_jobs()["update_failed_sync_status"])()
        self.assertEqual(frappe.db.get_value(doctype, stopped["name"], "status"), "Failed")

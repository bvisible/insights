# //// Neoffice — added file (no upstream equivalent). Upstream's hooks.py names its planned jobs where they are written, in
# //// modules that import the whole engine (ibis, pandas, pyarrow, duckdb). Our background workers run their jobs without a
# //// process per job (neoffice-maintenance#3599) and keep what a job loads: more than 100 MB in each, on every site, for jobs
# //// that run every few minutes and, where no table is stored and no alert is on, find nothing to do. The weekly cleaning
# //// stays upstream's: it opens the data store. To drop once upstream's jobs load the engine when they use it.
"""The planned jobs of Insights: each looks for something to do, then calls the job of upstream, which loads the engine."""

import frappe


def send_alerts():
    if frappe.db.exists("Insights Alert", {"disabled": 0}):
        from insights.insights.doctype.insights_alert.insights_alert import send_alerts

        send_alerts()


def sync_tables():
    if frappe.db.exists("Insights Table v3", {"stored": 1}):
        from insights.api.data_store import sync_tables

        sync_tables()


def update_failed_sync_status():
    if frappe.db.exists("Insights Table Import Log", {"status": "In Progress"}):
        from insights.api.data_store import update_failed_sync_status

        update_failed_sync_status()


def run_scheduled_imports():
    if frappe.db.exists("Insights Table Import Job", {"enabled": 1, "schedule": ("is", "set")}):
        from insights.insights.doctype.insights_table_import_job.insights_table_import_job import (
            run_scheduled_imports,
        )

        run_scheduled_imports()


def run_site_scan():
    try:
        from frappe.utils.telemetry import is_pulse_enabled
    except ImportError:  # our Frappe 15 has nowhere to send the scan
        return
    if is_pulse_enabled():
        from insights.telemetry_scan import run_site_scan

        run_site_scan()

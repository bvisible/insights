# Copyright (c) 2022, Frappe Technologies Pvt. Ltd. and contributors
# For license information, please see license.txt

import frappe
import ibis
from ibis.backends.sql.compilers.bigquery import BigQueryCompiler

from .compilers import StarExceptDropColumns


class InsightsBigQueryCompiler(StarExceptDropColumns, BigQueryCompiler):
    pass


def get_bigquery_connection(data_source):
    project_id = data_source.bigquery_project_id
    dataset_id = data_source.bigquery_dataset_id
    # //// Neoffice — read through get_password(): the service-account key is now a
    # //// Password field (it is a private key, and any Insights User could read it
    # //// from the table). get_password() returns the in-memory value for an unsaved
    # //// document, so "Test connection" still works while creating the source.
    # //// (drop once frappe/insights ships the same fix; it is prepared on our branch
    # //// upstream/security-hardening-2026-09, not proposed upstream yet)
    credentials = data_source.get_password("bigquery_service_account_key", raise_exception=False)

    try:
        from google.oauth2 import service_account
    except ImportError:
        raise ImportError("Please install google-auth to use BigQuery as a data source")

    credentials = service_account.Credentials.from_service_account_info(frappe.parse_json(credentials))

    db = ibis.bigquery.connect(
        project_id=project_id,
        dataset_id=dataset_id,
        credentials=credentials,
    )
    db.compiler = InsightsBigQueryCompiler()
    return db

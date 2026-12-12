# //// Neoffice — added file (no upstream equivalent): the rows `drop_shares_of_an_account_without_an_insights_role`
# //// would have removed the day the role went, for the roles that went before it existed.
import frappe

from insights.permissions import SHARED_DOCTYPES, users_holding_an_insights_role


def execute():
    """Remove the shares that name an account with no Insights role.

    Insights reads a dashboard or a chart for such an account through its visibility level and never through a
    share, so the row opens nothing there. frappe's own document API honours it after the controller has refused:
    `frappe.client.get` returned a query to a portal account. A share with everyone is not touched.
    """
    holders = users_holding_an_insights_role() | {"Administrator"}
    DocShare = frappe.qb.DocType("DocShare")
    stale = (
        DocShare.share_doctype.isin(SHARED_DOCTYPES)
        & DocShare.user.isnotnull()
        & (DocShare.user != "")
        & (DocShare.everyone == 0)
        & DocShare.user.notin(list(holders))
    )
    removed = frappe.qb.from_(DocShare).select(frappe.query_builder.functions.Count("*")).where(stale).run()[0][0]
    frappe.qb.from_(DocShare).delete().where(stale).run()
    print(f"retire_shares_of_accounts_without_an_insights_role: {removed} share(s) removed")

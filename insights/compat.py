# Frappe v16 has these and Frappe v15 does not. Insights v3 runs on both, and CI
# tests only v16, so code that needs one imports it from here.
import frappe
from frappe.utils import cint

try:
    from frappe.exceptions import ServiceUnavailableError
except ImportError:

    class ServiceUnavailableError(Exception):
        http_status_code = 503

    # //// Neoffice — Frappe 16 does not snapshot a ServiceUnavailableError into the Error Log, and a busy answer is not an
    # //// error: the request handler of Frappe v15 would write one row for each. Its own list of exceptions to skip (it
    # //// carries SessionStopped for the same reason) takes ours. To drop with the class above at the move to Frappe 16.
    from frappe.utils import error as _frappe_error

    _frappe_error.EXCLUDE_EXCEPTIONS = (*_frappe_error.EXCLUDE_EXCEPTIONS, ServiceUnavailableError)


try:
    from frappe.utils import get_currency_precision
except ImportError:

    def get_currency_precision() -> int | None:
        # as Frappe v15's own `fmt_money` reads it
        return cint(frappe.db.get_default("currency_precision")) or None


# //// Neoffice — added: whether a Date field was left blank. Frappe reads a blank one as 0001-01-01, and the test
# //// `get_date_str(value) != "0001-01-01"` never matches on Linux, where strftime("%Y") prints year 1 as `1`, so every
# //// blank fiscal-year start read as a real date and the fiscal functions answered 0001-01-01. Compare the year.
def is_unset_date(value) -> bool:
    from frappe.utils import getdate

    return not value or getdate(value).year < 2


__all__ = ["ServiceUnavailableError", "get_currency_precision", "is_unset_date"]

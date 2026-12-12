# Copyright (c) 2022, Frappe Technologies Pvt. Ltd. and contributors
# For license information, please see license.txt

# //// Neoffice — upstream's own import, read by its InsightsPostgresCompiler below: kept next to ours.
from collections import Counter

# //// Neoffice — was `from urllib.parse import quote_plus`: quoting the whole DSN
# //// broke it, so only its user-info part is escaped now (see quote_dsn_credentials).
# //// (drop once frappe/insights ships the same fix; it is prepared on our branch
# //// upstream/security-hardening-2026-09, not proposed upstream yet)
from urllib.parse import parse_qsl, quote, unquote, urlparse, urlsplit, urlunsplit

import frappe
import ibis.expr.schema as sch
import sqlglot as sg
from ibis.backends.postgres import Backend as PostgresBackend
from ibis.backends.sql.compilers.postgres import PostgresCompiler

from .ssl import ca_certificate_file


class InsightsPostgresCompiler(PostgresCompiler):
    # PostgreSQL aborts on a zero divisor; MariaDB returns NULL
    def visit_Divide(self, op, *, left, right):
        return super().visit_Divide(op, left=left, right=self.f.nullif(right, 0))

    def visit_FloorDivide(self, op, *, left, right):
        return super().visit_FloorDivide(op, left=left, right=self.f.nullif(right, 0))

    def visit_Modulus(self, op, *, left, right):
        return super().visit_Modulus(op, left=left, right=self.f.nullif(right, 0))


class InsightsPostgresBackend(PostgresBackend):
    def _get_schema_using_query(self, query: str) -> sch.Schema:
        """The columns of native SQL, read off a zero-row run of it.

        ibis creates a temporary view over the query instead, which a read-only
        server such as a hot-standby replica refuses. This writes nothing.
        """
        subquery = sg.parse_one(query, read=self.dialect).subquery("_insights_columns")
        empty_result = sg.select("*").from_(subquery).limit(0).sql(self.dialect)

        con = self.con
        with con.cursor() as cursor, con.transaction():
            cursor.execute(empty_result)
            names = [column.name for column in cursor.description]
            if repeated := [name for name, count in Counter(names).items() if count > 1]:
                frappe.throw(
                    frappe._(
                        "The query returns more than one column named {0}. Give each column its own name with AS."
                    ).format(", ".join(repeated))
                )

            oids = [column.type_code for column in cursor.description]
            mods = [cursor.pgresult.fmod(i) for i in range(len(names))]
            # name types as `get_schema` does: format_type, and 'enum' for any enum
            type_names = cursor.execute(
                """\
SELECT CASE WHEN t.typtype = 'e' THEN 'enum' ELSE pg_catalog.format_type(c.oid, c.mod) END
FROM unnest(%(oids)s::oid[], %(mods)s::int4[]) WITH ORDINALITY AS c(oid, mod, position)
INNER JOIN pg_catalog.pg_type t ON t.oid = c.oid
ORDER BY c.position""",
                {"oids": oids, "mods": mods},
            ).fetchall()

        # a view's columns are never NOT NULL, so `get_schema` on the view said nullable too
        type_mapper = self.compiler.type_mapper
        return sch.Schema(
            {
                name: type_mapper.from_string(type_name, nullable=True)
                for name, (type_name,) in zip(names, type_names, strict=True)
            }
        )


# //// Neoffice — added helpers, upstream defect (frappe/insights): upstream ran
# //// quote_plus() over the WHOLE DSN, which percent-encodes "://", "@" and "/" too.
# //// "postgresql%3A%2F%2Fuser..." is no longer a URL, so ibis.connect() failed on
# //// every connection string — the field was unusable. Only the user-info part of
# //// the URL can hold characters that need escaping, so escape that part alone and
# //// leave the scheme, host, port and database untouched. quote(unquote(x)) keeps
# //// the operation idempotent: a DSN that is already correctly escaped ("p%40ss")
# //// is not escaped twice into "p%2540ss".
# //// (drop once frappe/insights ships the same fix; it is prepared on our branch
# //// upstream/security-hardening-2026-09, not proposed upstream yet)
def quote_userinfo_part(part: str) -> str:
    return quote(unquote(part), safe="")


def quote_dsn_credentials(connection_string: str) -> str:
    parts = urlsplit(connection_string)
    if "@" not in parts.netloc:
        return connection_string

    userinfo, _, hostinfo = parts.netloc.rpartition("@")
    username, separator, password = userinfo.partition(":")
    userinfo = quote_userinfo_part(username) + separator + quote_userinfo_part(password)

    return urlunsplit(parts._replace(netloc=f"{userinfo}@{hostinfo}"))


def get_postgres_connection(data_source):
    db = _connect(data_source)
    db.compiler = InsightsPostgresCompiler()
    return db


def _connect(data_source):
    if data_source.connection_string:
        # //// Neoffice — read through get_password(): `connection_string` is now a
        # //// Password field (it carries the database user and its password, and any
        # //// Insights User could read it from the table). get_password() returns the
        # //// in-memory value for an unsaved document, so "Test connection" on a data
        # //// source being created still works. The user-info part is escaped here (idempotent),
        # //// then upstream's backend reads it.
        # //// (drop once frappe/insights ships the same fix; it is prepared on our branch
        # //// upstream/security-hardening-2026-09, not proposed upstream yet)
        conn_string = quote_dsn_credentials(
            data_source.get_password("connection_string", raise_exception=False)
        )
        # //// Neoffice — upstream's backend takes the parsed URL; the DSN above is already escaped.
        url = urlparse(conn_string)
        return InsightsPostgresBackend()._from_url(
            url, **{"connect_timeout": 5, **dict(parse_qsl(url.query))}
        )

    password = data_source.get_password(raise_exception=False)
    data_source.port = int(data_source.port or 5432)

    with ca_certificate_file(data_source) as ca_certificate:
        ssl_options = {}
        if data_source.use_ssl:
            # "require" encrypts and accepts any certificate, so any host that
            # can answer for this one passes. A CA on the data source is how an
            # admin asks for more than that.
            ssl_options = (
                {"sslmode": "verify-full", "sslrootcert": ca_certificate}
                if ca_certificate
                else {"sslmode": "require"}
            )

        return InsightsPostgresBackend().connect(
            host=data_source.host,
            port=data_source.port,
            user=data_source.username,
            password=password,
            database=data_source.database_name,
            schema=data_source.schema,
            connect_timeout=5,
            **ssl_options,
        )

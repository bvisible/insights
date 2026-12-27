# Neoffice fork markers

Every change this fork makes to code we did not write carries a `//// Neoffice`
comment saying **why** (see `CLAUDE.md`, rule "mark every change to code that is
not ours"). At the next upstream merge, `grep -rn "////"` must give the complete
map of our divergence.

This file is the other half of that map: it records the **base** the markers are
measured against, and every divergence that **cannot carry a comment** — JSON,
PO/POT, images, lock files, generated build artifacts, and hunks whose syntax
has no room for a comment.

---

## insights

Fork `bvisible/insights`, branch **`version-15`** · upstream `frappe/insights`
(default branch `develop`; release branches `version-3`, `version-3-hotfix`;
legacy `main`).

### The base — and the proof

**Current base (2026-12-25), from which the next merge starts:**

```
BASE = 92b117a039cf0fbb075f3c39661140f4d83474dc
     = "chore(release): bumped to v3.52.2" (tag v3.52.2, upstream/version-3, 2026-12-22)
```

The tag is contained in our `version-15` since the merge of 2026-12-25
(`git merge-base --is-ancestor v3.52.2 origin/version-15` holds), so the next
merge-base is that tag. The base below is the one of 2026-09-04, kept as history.

```
BASE = 2a44ecbb321298faed024708d29936f120f7357e
     = "Merge pull request #790 from mterceno/fix-delete-workbooks-with-folders"
       upstream/develop, 2026-02-09
```

**No upstream branch tip and no upstream tag is contained in our `version-15`**
(`git merge-base --is-ancestor <tip> origin/version-15` fails for every ref under
`refs/remotes/upstream/`). So the base is the plain merge-base, not a swallowed
upstream tip — unlike `webshop` (which contained upstream's tip) or `wiki`
(whose base was the tip of `upstream/version-3`). The merge-base is the *same*
commit for `develop`, `version-3` and `version-3-hotfix`; `main` is a stale 2024
lineage and is not the parent.

Distance from BASE, measured 2026-09-04:

| branch | ahead of BASE |
|---|---|
| `origin/version-15` (ours) | **43** |
| `upstream/develop` | 1041 |
| `upstream/version-3` | 1105 |
| `upstream/version-3-hotfix` | 1076 |

**Attribution.** `git rev-list origin/version-15 ^BASE ^upstream/develop
^upstream/version-3 ^upstream/version-3-hotfix ^upstream/main` returns exactly
**43** commits — the same 43 as `^BASE` alone, i.e. nothing of upstream's leaks
into the range. Authors: Jérémy Christillin 34, our build bot
(`github-actions[bot]`, the commit-the-build and i18n pushes) 9. **Zero**
`(cherry picked from commit …)` lines: this fork carries no backport, so no
marker in the tree says "drop at the merge".

`git blame` (without `-w`) on every unmarked hunk pointed at one of those 43
commits, except the two removal-only hunks of `frontend/components.d.ts`
(a regenerated file — see below).

### The 2026-09-24 merge — `upstream/version-3` (v3.14.1), not `develop`

> History. The state since the merge of 2026-12-12 is in its record below; where the two disagree, the record wins.

```
MERGED = eaf6ecddb059199c4f5c8b8aee40496196dac15b
       = "chore(release): bumped to v3.14.1", upstream/version-3, 2026-09-19
```

From this merge on, the fork follows **`upstream/version-3`** (see `CLAUDE.md`). The next
merge-base is `MERGED`, and `git merge upstream/version-3` is the sync.

**Why not `develop`.** A first attempt merged `upstream/develop` (12989a96) and was aborted:
develop now targets Frappe *develop*. Its frontend links `@framework/ui` to `../../frappe/ui`
and imports `telemetry` and `components/TrialBanner` from it, which exist only in Frappe
develop (frappe/frappe `version-15` has a smaller `ui/`, our fork `bvisible/frappe` has none),
so the SPA cannot be built against our frappe; upstream's own CI tests develop on Frappe
develop. `version-3` is the line upstream releases for v15, with the same security fixes, the
four prebuilt workbook templates and the desk nudge towards them.

How each conflict was resolved (1153 upstream commits since `2a44ecbb`, 19 conflicted files):

| file | resolution |
|---|---|
| `insights/api/__init__.py`, `insights/api/data_sources.py`, `insights_query_v3.py` | **upstream's**: `check_stored_document()`, `get_permitted_ibis_table()` and `check_referenced_query_access()` replace our three fixes of 2026-09-04. Our `check_if_latest()` staleness half is dropped (not a security property). Upstream refuses an export with an unreadable dependency where ours skipped it; `test_security.py` asserts the refusal. |
| `ibis_utils.py` | upstream's `apply_sql()`, plus **our CTE guard re-expressed** as `check_cte_shadowing()`, called before `_get_sql_table_names()`. `extract_sql_table_refs()` still drops every reference named like a CTE on version-3 *and* develop; `test_upstream_still_drops_tables_named_like_a_cte` is the canary that says when to drop the guard. |
| `insights_data_source_v3.json` | upstream's (with its new `ssl_ca` field) + our `Password` fieldtype on `connection_string` and `bigquery_service_account_key` |
| `insights/patches.txt` | upstream's new entries, our two added patches appended, `copy_data_sources` / `force_sync_tables` still commented (the marker now says why: the first opens with `frappe.db.delete("Insights Data Source v3")`) |
| `pyproject.toml` | upstream's: its sqlglot/ibis window is now ours, so our explanatory comment went |
| `insights/locale/fr.po` | ours merged with upstream's by `msgcat --use-first ours theirs`: 713 entries, 685 translated. `main.pot` is upstream's; regenerate both on a bench (`generate-pot-file`, `update-po-files`) |
| `insights/tests/test_permissions.py` | upstream's real suite (`base.py`, `factories.py`, `permissions_utils.py` now exist) |
| `test_sql_builder.py`, `test_insights_data_source.py` | deletion kept: dead v2 tests (see below) |
| `frontend/components.d.ts` | deleted: upstream now gitignores the generated file |
| `.gitignore` | upstream's new block; ours still un-ignores the build artifacts. The `CLAUDE.md` note went: upstream no longer ignores it |
| `charts/helpers.ts` | upstream's option builders + `chartTheme()`: the x axis keeps upstream's fiscal-year formatter *and* our label colour; the rewritten funnel is re-hued to clay (`hsl(23 60.6% …)`) and its tooltip, labels and separators follow the theme; the new sankey labels too |
| `dashboard/Dashboard.vue`, `DashboardList.vue`, `settings/Settings.vue` | upstream's: it now wraps these strings in `__()` itself. Only DashboardList's tab title is still ours |
| `settings/PermissionsSettings.vue`, `GeneralSettings.vue` | upstream's, re-wrapped in `__()` (the new "Allow Data Download" and "Demo Data" items included); weekday options get a translated label with the English value |

Added in the same merge, each carrying its marker:

- `insights/telemetry_scan.py` — the import of `is_pulse_enabled` is guarded: our frappe fork
  predates Pulse telemetry and the module is a daily scheduler job. The SPA's Pulse client
  already degrades to "off" when `frappe.utils.telemetry.pulse.client.boot_config` is missing.
- `insights/public/js/insights_nudge.bundle.js` — the dashboard titles of the desk nudge are
  translated at render time.
- `frontend/src2/index.css` — the clay accent block is now also here (see "One defect that
  changes the merge" below: it is fixed).
- `frontend/src2/charts/colors.ts` — the `GRADIENT_COLORS` marker says nobody reads it any more.
- Runtime shims upstream ships for older Frappe, checked against osiris (frappe
  `08fbcd537d`): `frappe.concurrency_limiter` and `frappe.utils.preview` are missing on our
  fork, and upstream falls back on its own for both.

Found by testing the merge on osiris, fixed on the merge branch:

- `ibis_utils.IbisQueryBuilder.use_live_connection` became a property: a site whose data
  store is off reads its sources live (`4517bcee`). Upstream sends any query saved with the
  flag off to DuckDB, and since `55afbd6f` that includes native SQL, transpiled from MariaDB:
  on osiris 24 of the 58 native queries saved with the flag off failed (measured by replaying
  upstream's path on each: 13 a DATE compared with a string, 8 non-aggregated GROUP BY columns,
  2 `FIELD()`, 1 other). Only programmatic queries carry the doctype default 0; the editor
  creates them live.
  Nora now creates its queries live too (nora `8cea2f50`).
- `insights_nudge.bundle.js` — one `__()` call per line (`0292a0fd`): the gettext extractor
  skips a call whose string starts on the next line, so the nudge sentence and "Dismiss" never
  reached the catalogue; "Open" carries a context (bare, it took the desk's "Ouvert").
- `ibis/utils.py` `validate_types` and `insights_workbook.on_trash` — `frappe.log_error` gets a
  short title and the exception as message (`6dea53c5`): our frappe caps an Error Log title at
  140 characters, so a long exception raised from inside the handler.
- `test_security.py` F3 names its dependency through a `source` operation (`c548c5c1`):
  upstream dropped the `linked_queries` column.

The full suite on a throwaway site (`subtest.local`, 2026-09-24): 732 tests, 3 failures and
48 errors, none from our changes — 26 need server scripts (disabled on our sites), 12 need a
`frappe.response.docs` our frappe only sets inside a request, 7 exercise the public-link
path that runs as its publisher (our frappe checks the session user in `get_list`), 5 are
test order or features of a newer frappe, and 1 is intended:
`test_an_insights_admin_still_reads_the_credentials` expects the DSN in clear, ours is a
`Password` field.

### The 2026-12-12 merge — `upstream/version-3` (v3.52.1), whole

```
MERGED = bae35a929378a6ea4da41c010c2bf7133c503a06
       = "chore(release): bumped to v3.52.1", upstream/version-3, 2026-12-11
BEFORE = 558def658edd3189c9408040fda4f1c8135e8e24 (our v3.49 renumbering and the test_connection fix)
```

The next merge-base is `MERGED`. **The whole line is merged, never a pick-up** (Jérémy, 12.12): what upstream
needs beyond Frappe 15 is made to hold by a shim of ours, each carrying its marker and the words « drop at the
move to Frappe 16 ». 1040 upstream commits, 40 conflicting paths.

Two decisions of 12.12 (the reasons are in the vault note 491):

1. **Our access control on shares and sources (neoffice-maintenance#1195) is replaced by upstream's `visibility`
   model**, plus one explicit rule in `insights/permissions.py`: an account that is not an Insights user (a
   desk account with no Insights role, or a portal account) reads no workbook, no query, no data source, no team
   grant, no share and no ownership. It reads a dashboard or a chart only through its visibility; a portal
   account reads exactly what an anonymous visitor reads. `test_a_reader_never_sees_more_than_a_visitor.py` plays
   the three identities. A role-less desk account now reads the content shared with `Everyone`, which is upstream's
   meaning of the level (the patch `set_visibility_from_org_shares` turns each organisation-wide share into it).
2. **The front build keeps « the CI builds and commits it »** (never on an instance): `build-frontend.yml` checks out
   our frappe `version-15` beside the repository (`@framework/ui` links to `../../frappe/ui`), builds with Node 22 and
   commits `insights/public/frontend/` and `insights/www/_insights.html`.

How each conflict was resolved:

| file | resolution |
|---|---|
| `insights/permissions.py` | upstream's (1702 lines) with the role-less rule above added in `InsightsPermissions` (`role_less`, `reads_as_guest`) and the helpers `holds_insights_role`, `deny_without_insights_role` (used by the workbook controller) and `is_portal_account`. Our `docs is None` guard of `has_doc_permission` is dropped: upstream's builders always return a query |
| `insights_chart_v3.py`, `insights_dashboard_v3.py` | our `has_permission` override removed (visibility readers must pass); the dashboard keeps our two preview shims below |
| `insights_workbook.py` | keeps our `has_permission` (a workbook has no visibility) + upstream's `prepare_for_import` |
| `insights_data_source_v3.py`, `insights_team.py`, `insights_table_v3.py` | upstream's; our two stale-member blocks of the team and the `DatabaseQuery(doctype, user=user)` of `get_permission_query` (#1546) kept with their markers |
| `ibis_utils.py` | upstream's `apply_sql()`; **our CTE guard `check_cte_shadowing()` is gone**: upstream's `real_table_refs()` reads a CTE only inside its own query block (checked on osiris with sqlglot 30.17: `WITH tabUser AS (SELECT * FROM tabUser) SELECT * FROM tabUser` names `tabUser`). The canary is now `test_a_cte_named_after_a_table_still_binds_that_table` |
| `connectors/postgresql.py` | upstream's `InsightsPostgresBackend`, with our `quote_dsn_credentials()` and `get_password("connection_string")` in front of it |
| `insights/patches.txt` | upstream's 30 new lines; `copy_data_sources` and `force_sync_tables` stay commented (the first opens with `frappe.db.delete("Insights Data Source v3")`); our two added patches kept |
| `insights/api/templates.py`, `workbook_templates/**`, `insights_nudge.bundle.js`, `test_workbook_templates.py`, `requalify_workbook_templates` | **upstream's deletion**: the template library is replaced by workbooks that an app ships as standard documents (`insights/standard.py`). Our four ERP templates (accounting, purchasing, sales, stock) and the desk nudge towards them are gone until our erpnext ships them as standard workbooks (open point, see the vault note) |
| v2 doctype `Insights Data Source` (`.json`, `.py`, `sources/frappe_db.py`), `frontend/index_v2.html` | upstream's deletion (v2 is gone). Their tables stay in the database; the pre-upgrade patch `check_legacy_v2_data_before_upgrade` stops a migrate that would orphan v2 dashboards |
| `insights/locale/fr.po`, `main.pot` | `scripts/translate/po_merge3.py`: 1052 French entries of ours kept, 0 lost, checked entry by entry; only the header is upstream's |
| `frontend/src2/charts/colors.ts`, `charts/helpers.ts` | **upstream's**: charts are drawn by frappe-ui through `charts/adapter/*` now. Our dark-mode `chartTheme()`, the clay default colour and the clay funnel / map ramps are not carried over (to look at on screen, not verified) |
| `charts/components/NumberChart.vue` | deleted upstream (cards come from `charts/adapter/number.ts`); our copy, kept by the merge for its `label`, imported nothing and still imported the deleted `Sparkline.vue`: removed. Our « Negative is better » fix is upstream's now (`deltaOf`); our optional `label` of a number column is re-applied in `adapter/number.ts` |
| `App.vue` | upstream's layout and `UpgradeWizard`; the cockpit sidebar stays at every width and upstream's `MobileTabBar` is not mounted |
| `router.ts` | upstream's reader routes; our `NoPermission` page stays reachable by its path but nothing redirects to it |
| `WorkbookNavbarActions.vue` | upstream's, with « View Lineage » still for admins (the server still answers it to them only) |
| `settings/*.vue`, `QueryInfo.vue`, `SchemaExplorer.vue`, `DashboardCard.vue`, `QueryDataTable.vue` | upstream's, our `__()` wrapping re-applied on the strings it still hardcodes; the removed « Apply User Permissions » setting and the « Load Preview » button are gone |
| `CLAUDE.md` | upstream's version-3 now ships a `CLAUDE.md` that is a symlink to `AGENTS.md`: ours stays a regular file and imports `@AGENTS.md` |
| `.gitignore`, `package.json`, `frontend/package.json`, `vite.config.js`, `index.html`, `build-frontend.yml` | see the rows of « What cannot carry a comment » |

Shims for Frappe 15 (each marked, each to drop at the move to Frappe 16):

| where | what | why |
|---|---|---|
| `insights_dashboard_v3.py` `get_page_preview`, `get_page_preview_via_service` | no in-process capture and no service configured returns `None` instead of failing | `frappe.utils.preview.get_preview_from_url` (with `width`, `full_page`, `wait_until`) does not exist on Frappe 15 and no Chromium runs on our servers; the dashboard preview image is therefore not produced (not a regression: the previous fork had none by default) |
| `insights_table_v3.py` `get_permission_query` | `DatabaseQuery(doctype, user=user)` | Frappe 15 builds the conditions of a list for the session user; #1546 |
| `vite.config.js` | rollup-only settings dropped (`maxParallelFileOps`, `external`) | rolldown has none of them and the build runs on a CI runner |
| `frontend/sharedWords.js` (added file), one line of `vite.config.js`, one of `tailwind.config.js` | the words of Frappe's shared list filter (`@framework/ui/Filter`: « Filter », « Add Filter », the operators…, and the operators of `@framework/ui/QuickFilter`) and of the frappe-ui controls a value is chosen with (lists, calendar) go through `__` while the app is built | upstream writes them in English in its code. The file stays Frappe's because Commera reads the same one and replaces the same words when it is built (its own `sharedWords.js`). `src2/translation.test.ts` goes red when a merge of frappe changes one of these words. To drop once upstream translates them (neoffice-maintenance#1354). The same file puts a condition of that window on two lines on a phone (`PHONE_CONDITION`): upstream's fixed columns took the value and the cross out of a 390 px screen. From 640 px up nothing changes. To drop once upstream's window holds on a phone |
| `get_page_words` in `insights/api/translations.py`, `translatedMessages` in the boot of `www/_insights.py`, `translationPlugin` of `src2/translation.ts` | the page brings Insights' own words in the reader's language (about 35 KB compressed); the whole catalogue of the site is fetched after, as before | upstream only fetches the catalogue once the page runs: a word a screen reads once, while it is set up, stayed in English on a first opening (the fields of a list's filter, of a connection, the operators: about 200 words of 30 files). One place instead of a `computed` in each of these files. To drop once upstream sends the words in the page or waits for them (neoffice-maintenance#1354) |
| `frontend/src2/helpers/page_theme.ts` (added file), one line of `main.ts`, `components/Code.vue`, the first script of `index.html`, `page_theme` in `www/_insights.py` | a page is light or dark as the reader's desk theme says (User.desk_theme, sent in the page), and light for a visitor | upstream opens Insights light until its own switch is turned, and our menu does not show that switch: a workbook or a shared dashboard, where the cockpit is not mounted, stayed light beside a dark desk. It replaces the block we had at the top of `main.ts`, which ran before upstream's default and was undone by it. Nothing is written under frappe-ui's `theme` key, which CRM, Helpdesk and the courses read. Delete it if upstream follows User.desk_theme (26.12.2026) |
| `frontend` build | the islands build skips itself | our frappe `version-15` has no `ui/vite/island`: `yarn build:islands` tests for it (upstream's own guard) |
| `telemetry_scan.py` | the import of `is_pulse_enabled` is guarded (unchanged) | our frappe predates Pulse |
| `permissions.py` `drop_shares_of_an_account_without_an_insights_role` (hook `User.on_change`) and `patches/retire_shares_of_accounts_without_an_insights_role.py` | the shares that name an account with no Insights role are removed, when its role goes and once for the rows that exist | frappe reads a share *after* the controller has refused, on 15 and 16: `frappe.client.get` returned a query to a portal account holding a stale share. Found by the three-identity probe of the merge; kept as long as frappe orders the checks that way |
| `permissions.py` `has_doc_permission` | `docs is None` answers False | the F6 guard of our security suite, lost in the merge: a doctype declared in `PERMISSION_DOCTYPES` without a query builder is refused, not left to fail on a `None` |
| `resolver.py` `roles_to_ask_for` | a portal account is spared like `Guest` | upstream names the roles a board is shared with to every signed-in reader who holds none of them, a portal account included (25.12, seen on the 13 boards the apps ship for Frappe 16). Goes when upstream stops naming roles to a Website User |
| `compat.py` `is_unset_date`, read by `sql_functions.py` and `patches/report_upgrade_items.py` | a blank Date is told by its year | `strftime("%Y")` prints year 1 as `1` on Linux, so `get_date_str(value) != "0001-01-01"` never matched and a blank fiscal-year start answered 0001-01-01 |
| `insights_team.py` `is_admin`, `update_admin_team`, `before_validate`, `remove_admin_role`, `forget_roles` (test: `test_an_admin_role_taken_back.py`) | an admin holds the role `Insights Admin` and sits in the Admin team, which mirrors the role both ways; the roles Frappe remembers are dropped again after the commit | upstream asks the team alone, which can differ from the roles. To delete when upstream drops the row with the role |
| `insights_team.py` `get_teams`, `admin_team_members`, `_get_allowed_resources_for_user`, `clear_cache`, `drop_kept_answers` (test: `test_an_admin_role_taken_back.py`) | `request_cache` instead of `site_cache`: an answer lives for one request | `site_cache` lives in each process and is cleared in the one that saves: a change of role or team reached the others up to a day later. Any store that outlives a request has the same fault: a request in progress during the save stores the old answer after the clearing |
| `insights_team.py` `get_users_with_role` | imported where it is used | Frappe 15's role module imports `frappe.client`, which pulls openpyxl and numpy into every worker that loads the permission hooks (`test_request_imports`) |
| `hooks.py` `insights_path` | `frappe.conf` read inside a `try`, the default path on `RuntimeError` | `bench generate-pot-file` of Frappe 15 loads the hooks with no site bound, upstream's line raised "object is not bound" and no POT could be made |
| `compat.py` `ServiceUnavailableError` (the Frappe 15 class) | added to `frappe.utils.error.EXCLUDE_EXCEPTIONS` | Frappe 16 does not write an Error Log row for a busy answer; the request handler of Frappe 15 would write one for each. Frappe's own list already carries `SessionStopped` for the same reason |
| `insights_dashboard_v3.py` `create_preview_file` | `file.flags.drive_sets_url = True` | suite's Drive override refuses a File whose URL changes unless Drive says so; a preview belongs to no Drive row. Inert while no preview service is configured |
| `insights_dashboard_v3.py` `create_preview_file` | a file an earlier render left to Administrator is saved with `ignore_permissions` | upstream saves as whoever changed the dashboard, a File row Administrator owns: from the second change on, everyone but a System Manager was refused and the picture stayed the old one (25.12, seen on screen with an Insights Admin). Goes when upstream saves its own preview file whoever renders it. Test: `insights/tests/test_an_editor_draws_the_preview_again.py` |
| `patches/drop_underscore_from_table_restrictions.py` | the LIKE filter is `%_.%` | Frappe 15 escapes the backslash of a LIKE value, so `%\\_.%` found nothing and no restriction was rewritten |
| `insights/tests/frappe_compat.py`, `tests/base.py` (`patch_hooks`, `_callSetUp`, `FakeDataSource.get_password`), `tests/factories.py` (`create_user` keeps a System User) and the tests that name them | the Frappe 16 names the upstream tests use, with their Frappe 15 spelling; the tests that run a script query are skipped where server scripts are off | upstream's CI runs on Frappe 16 only: `frappe.client_cache`, `ServiceUnavailableError`, `response_headers`, `patch_hooks`, `as_dict(ignore_computed_child_tables)`, the `/desk` route, mysqlclient's error classes. One `AttributeError` in `test_v2_block`'s `before_class` after a table rename left the table missing and failed ~140 tests that came after it |

### The 2026-12-25 merge — `upstream/version-3` (v3.52.2), whole

```
MERGED = 92b117a039cf0fbb075f3c39661140f4d83474dc
       = "chore(release): bumped to v3.52.2", upstream/version-3, 2026-12-22
BEFORE = 8014b0ef66 (v3.52.1 and our work since 2026-12-12)
```

11 upstream commits, 9 files, no conflict. What they bring:

- **a local DuckDB or SQLite source opens only a file inside the site's private files**
  (`connectors/local_files.py`, new). Its database name was joined onto that folder, so a name with `..` or an
  absolute path opened another file of the host, and DuckDB created the one it did not find. Saving such a source is
  now refused with its reason, and a connection test is refused before anything opens;
- a DuckDB name is read as remote only when it is an http(s) address with a host, and the address and the name of a
  remote source are quoted in the SQL;
- the JSON columns read on PostgreSQL (`3663d6c2`) were already here: v3.52.1 carried the same content.

Nothing of ours was in those lines: no shim added, none to drop, no front change (the committed build stays valid),
no patch, no doctype change. The upstream radar names no line that narrows a screen.

### What cannot carry a comment

| path | why it is here | what to do at the merge |
|---|---|---|
| `package.json` | JSON, no comment syntax. `"build"` was rewritten to skip `yarn build` when `insights/public/frontend/assets` already exists (`FORCE_REBUILD=1` overrides), and `"build:force"` (= upstream's build, islands included) added. Upstream builds unconditionally; our 2 GB instances OOM, so the fleet pulls the committed artifact instead. | keep ours, re-apply upstream's other script changes by hand |
| `frontend/package.json` | JSON, no comment syntax. `NODE_OPTIONS=--max-old-space-size=4096` prefixed to `"build"` (the default heap is not enough for this SPA; v3.52 dropped our `"build:force"` twin, the root script runs `yarn build && yarn build:islands`). | keep the `NODE_OPTIONS` prefix on whatever upstream's build line becomes |
| `frontend/typecheck-baseline.txt` | plain text, no comment syntax. One line added: `src2/islands/entry.ts: TS2307 … '@framework/ui/island'`. Our frappe `version-15` has no desk islands, so upstream's islands entry cannot resolve its import; `yarn build:islands` skips itself for the same reason. | drop the line when the fleet is on Frappe 16 |
| `insights/locale/fr.po`, `insights/locale/main.pot` | added files, gettext catalogues — no comment carries meaning to a merge. Commit `323fcc12` translated 502 strings; the file held 678 entries, all translated, at the 2026-09 merge; since the 2026-12-12 merge it held 1054 entries, and the same day the POT was regenerated from the merged code (1636 msgids; `bench generate-pot-file --app insights` works again, see the `hooks.py` row) and 705 new ones were translated by Haiku: it now holds **1759 entries, 1757 translated** (the two others are the header and an untranslated placeholder). The 292 msgids the regenerated POT no longer has are the labels of the removed v2 doctypes and of removed screens; their French stays in `fr.po`, harmless. Upstream has *since* started shipping its own `locale/` (20+ languages, `fr.po` included) — but upstream's French is **186 translated of 686, 500 untranslated**. | **keep ours**, merge only upstream's *new* msgids into it (`bench generate-pot-file` + `bench update-po-files`). Taking upstream's `fr.po` would drop ~492 finished translations. Never hand-merge a PO. |
| `insights/public/frontend/**` (216 files) | **committed build output** (vite). Upstream gitignores it. Never mark it, never hand-edit it: it is rewritten wholesale by `yarn build` and by the `build-frontend.yml` bot. | take upstream's source, rebuild, let the bot commit the artifact |
| `insights/www/_insights.html` (until v3.49: `insights.html` and `insights_v2.html`, now ignored and deleted) | **generated** by `yarn copy-html-entry` from the vite output. They *do* carry a marker, and that is deliberate: vite copies HTML comments verbatim, so the marker now lives in the sources `frontend/index.html` / `frontend/index_v2.html` and is re-emitted into this file at every build. Do not hand-edit. | rebuild; the marker comes back on its own |
| `frontend/components.d.ts` | **generated** by `unplugin-vue-components`. Our only divergence is two stale entries (`Autocomplete`, `Popover`) that our regeneration dropped because upstream had already deleted the `.vue` files. Not an intention. | take upstream's file; the plugin rewrites it anyway |
| `.github/workflows/*.yml` (4 added) | ours entirely, no upstream equivalent: `build-frontend.yml` (commit-the-build bot), `tests.yml` + `upstream-preview.yml` (fleet CI, tracker #138), `fork-markers.yml` (this discipline). The marker tool skips `.github/` by design. | keep ours, take upstream's workflows alongside |
| `insights/insights/doctype/insights_data_source_v3/insights_data_source_v3.json` | JSON, no comment syntax. Security pass of 2026-09-04 (tracker #231): `connection_string` (was `Text`) and `bigquery_service_account_key` (was `JSON`) became **`Password` at `permlevel: 1`**, and a permission row `{permlevel 1, read, write, Insights Admin}` was appended. Both fields held a database DSN and a service-account private key **in clear**, readable by any `Insights User` through `frappe.client.get_list`. `modified` bumped so instances re-import the doctype. `http_headers` (DuckDB: the headers sent to fetch a remote file, an Authorization among them) and `api_custom_headers` (REST API) were moved to `permlevel: 1` in the same pass — upstream classes them as credentials too — and stay JSON fields. | **upstream/develop already carries the identical `permlevel: 1` on all four fields and the identical permission row** — take theirs, then re-apply the two `fieldtype: Password` values on top. Upstream deliberately keeps the values in clear and relies on the permlevel alone (`insights/tests/test_data_source_credentials.py`: "`Password` fields already mask themselves. These four do not, so they carry a permlevel instead."); we hold both, so the value survives neither a table dump nor a Version record. |

Committed build artifacts, rewritten by every build (commit-the-build): a marker written into
them would be wiped by the next build, so the decision is marked at its source (`.gitignore`,
`frontend/index.html`, `package.json`) and the check skips these paths.

| Artifact | Generated by |
|---|---|
| `insights/www/_insights.html` | `yarn copy-html-entry` from the vite output; its asset hashes change at every build |

**One DocType JSON now diverges** (2026-09-04, security pass — see the row above;
the v2 `Insights Data Source` JSON went with the doctype at the 2026-12-12 merge). They do not need to become Custom Fields: both changes are a fieldtype and
a permlevel on fields that already exist, and one of the two is a change upstream
has itself made since. The migration that goes with them —
`insights.insights.doctype.insights_data_source_v3.patches.encrypt_data_source_secrets`
— moves the values already stored in clear into `__Auth` and repairs the permission
level on instances whose permissions are customised (a DocType carrying any
`Custom DocPerm` row ignores its shipped `DocPerm` rows entirely, so the permlevel
row would never have reached them). Nothing else here needs to become a Custom Field.

### Hunks a comment cannot reach

A Vue SFC forbids a comment **inside a multi-line opening tag**, between two
attributes. Where an i18n change lands on such an attribute line, the marker is
placed on the line above the element's **opening tag** — close enough to stay
inside the tool's 3-line lookback in every case but one:

- **`frontend/src2/settings/PermissionsSettings.vue`** — `:label="__('New Team')"`
  sits **3 lines deep** inside its own `<Button …>` opening tag (after `v-if`
  and `class`), so no reachable line can carry a comment. The marker is on the
  `<Button>` element itself and says so; `fork_markers.py check` reports this one
  hunk as unmarked **by design**. It is the only one.

Two more shapes needed a comment style other than the obvious one, and both are
worth knowing before touching them again:

- **inside a JS expression passed as an attribute value** (`:options="[ … ]"` in
  `dashboard/Dashboard.vue`): a `/* //// … */` block comment inside the array is
  valid JS and compiles, where an HTML comment could not go.
- **inside a `v-for` destructuring** (`charts/components/NumberChart.vue`): same
  trick, but the comment **must be one line and must not contain a standalone
  " in " or " of "** — Vue splits the `v-for` value on the first one it finds
  (`forAliasRE`), and a multi-line comment containing "…attributes of a…" broke
  the template compiler outright. Found the hard way.

### Whitespace-only divergence

None. Every hunk changes content; no file diverges by indentation or line
endings alone.

### Where the markers are

Written 2026-09-04 from `47098758` (`origin/version-15`), five comment-only
commits, **180 marker lines across 24 files**. `fork_markers.py check --base
2a44ecbb --head <tip>` goes from **81 unmarked hunks to 1** — that one being the
`:label` of `PermissionsSettings.vue` described above.

| commit | area | what it covers |
|---|---|---|
| `chore(fork): mark build & CI plumbing` | build | `.gitignore`, `vite.config.js`, `components.d.ts`, `CLAUDE.md`, the two `index*.html` sources and their two `www/` artifacts, this manifest |
| `chore(fork): mark the NumberChart label and the disabled upstream patches` | behaviour | `patches.txt`, `charts/components/NumberChart.vue` |
| `chore(fork): mark the NeoCockpit chrome` | chrome | `App.vue` + the two added `NeoCockpit*.vue` |
| `chore(fork): mark the clay design system and the dark mode` | design | `src/index.css`, `src2/index.css`, `charts/colors.ts`, `charts/helpers.ts` |
| `chore(fork): mark the French i18n wrapping` | i18n | 4 `settings/*.vue`, 3 `dashboard/*.vue` |

`frontend/src2/main.ts` already carried a `//// neoffice` marker (lower-case)
from commit `19cca75b`; it was left as it stands — the tool matches on `////`,
and rewriting the line would have made this pass non-comment-only.

### Merge forecast — `upstream/develop`, measured 2026-09-04 (historical: the fork merged `version-3` instead)

> History, like the three sections after it: the conflict counts, `helpers.ts`, `NumberChart.vue` and the two `www` artifacts below describe 2026-09. See the 2026-12-12 record for the present state.

Upstream is **1041 commits** ahead of BASE and touches **952 files**; we touch
247 (216 of them the committed build output). **22 files are touched on both
sides** — that is the whole conflict surface:

| file | upstream commits since BASE | what to expect |
|---|---|---|
| `frontend/src/index.css` | 2, **then deleted** | ⚠️ upstream removes the whole legacy `frontend/src/` app (**370 files**) and `frontend/index_v2.html` with it. Our clay token override lives *only* here — see the defect note below; it must be re-homed in `src2/index.css`, not resurrected in a deleted tree. |
| `frontend/components.d.ts` | 2, **then deleted** | conflict disappears; take the deletion |
| `frontend/src2/charts/helpers.ts` | 17 | the heaviest. Our 14 markers are all inside `getXAxis` / `getYAxis` / `getTooltip` / `getLegend` / funnel / map. Re-apply `chartTheme()` on top of upstream's rewritten option builders. |
| `insights/patches.txt` | 16 | append-only on both sides; keep our two commented lines **and** upstream's new entries. A patch listed without its module kills `bench migrate` fleet-wide — check every new entry has its `.py`. |
| `frontend/package.json` | 13 | keep the `NODE_OPTIONS` prefix on whatever the build line becomes |
| `frontend/src2/dashboard/DashboardList.vue` | 13 | 10 i18n markers; re-wrap any string upstream added |
| `insights/locale/*` | 11 / 18 | see the locale row above — keep ours |
| `.gitignore`, `frontend/vite.config.js` | 7 each | keep the un-ignore block and the memory caps |
| `frontend/src2/charts/components/NumberChart.vue` | 6 | the `label` override is 3 small hunks; re-apply |
| `frontend/src2/main.ts`, `App.vue`, `settings/PermissionsSettings.vue`, `dashboard/DashboardCard.vue` | 5–6 each | routine |
| `CLAUDE.md` | 1 | upstream added its own; keep both contents |
| the rest | 1–4 | routine |

**Two DocType JSON diverge** since the 2026-09-04 security pass (see above);
neither has to be re-expressed as a Custom Field at the merge.

Files that exist only on our side (no conflict possible, but they must be
carried forward): the 4 `.github/workflows/*.yml`, the 2 `NeoCockpit*.vue`, the
2 `insights/www/*.html` artifacts, and `insights/public/frontend/**`.

### The 2026-09-04 security pass, and what upstream already fixed

Six defects were fixed on this fork on 2026-09-04 (tracker #231). Measured the
same day against `upstream/develop` (1041 commits ahead of our BASE), **three of
them are already fixed upstream, differently** — those markers say so and must be
resolved by *taking upstream's version*, not by keeping ours:

| ours | upstream/develop | at the merge |
|---|---|---|
| `insights/api/__init__.py` — `_load_doc_for_method()` anchors the document on the stored row | `check_stored_document()` — checks the permission on the stored row before building the payload document | **take upstream's**; ours only predates it. Upstream still does not call `check_if_latest()`, which ours does — keep that half if it still matters |
| `insights/api/data_sources.py` — the three table endpoints call `InsightsTablev3.get_ibis_table()` | `get_permitted_ibis_table()`, same intent | **take upstream's** |
| `insights_query_v3.export()` — `frappe.has_permission()` per linked query | `check_referenced_query_access()`, plus a guard for a dependency that no longer exists | **take upstream's** |
| `insights/permissions.py` — `docs is None` guard in `has_doc_permission()` | **not fixed** (identical code) | keep ours, and it is in the upstream PR |
| `ibis_utils.get_sql_tables_to_restrict()` — CTE shadowing | **not fixed**: `query_utils.extract_sql_table_refs()` still drops every table whose name matches a CTE alias | keep ours, re-express on top of upstream's `_get_sql_table_bindings()`; it is in the upstream PR |
| `connectors/postgresql.py` — quote the DSN credentials only | **not fixed** (`quote_plus` over the whole DSN) | keep ours; it is in the upstream PR |
| the two DocType JSON — `Password` fieldtype + migration | **permlevel only**, values still in clear | keep the fieldtype half; it is in the upstream PR |

The upstream PR is prepared on `bvisible/insights`, branch
`upstream/security-hardening-2026-09`, cut from `upstream/develop` and carrying no
`////` marker. Every marker of this pass names it as its removal condition.

### One defect that changes the merge (fixed at the 2026-09-24 merge)

`frontend/src/index.css` is the **legacy v2 app's** stylesheet, imported only by
`frontend/src/main.js`. The clay accent override (commit `b99326f9`) was put
there, so it is compiled into `index_v2-*.css` and loaded only by
`insights/www/insights_v2.html` — **not** by `insights/www/insights.html`, the
page users actually open, which loads `index-*.css`. The main SPA therefore
still shows frappe-ui blue for links, focus rings and accent surfaces. Upstream
deletes that whole tree at the merge, which would silently delete the override
with it. **Re-home the token block in `frontend/src2/index.css`** rather than
carrying it into a deleted file. (The clay *chart* palette is unaffected: it
lives in `src2/charts/colors.ts` and is compiled into the shared chunk.)

### Deleted test modules (2026-09-05) — take upstream's deletion at the merge

Three upstream v2 test modules were dead at our base and are gone from `upstream/develop`
(`0abeb72f` "refactor!: remove v2 code"); they never ran green here and one of them poisoned
every test after it:

| deleted | why it could not pass |
|---|---|
| `insights/insights/doctype/insights_team/test_insights_team.py` | calls `InsightsTeam.get_allowed_queries` (v2, removed) **after** `frappe.set_user("abc@example.com")`, so the failure leaked a rolled-back user into the session: the 8 `TestInsightsPermissions` tests then died in `PermissionError` and our `test_security.setUpClass` in `LinkValidationError` |
| `insights/insights/query_builders/test_sql_builder.py` | imports `get_date_range` (removed) and builds `SQLQueryBuilder()` without the `engine` the v3 class requires |
| `insights/insights/doctype/insights_data_source/test_insights_data_source.py` | needs a `sales` MariaDB with `demouser` on the runner and calls `create_parquet_file` / `get_db_table` (removed) |

| `insights/tests/test_permissions.py` | at our base it is eight `pass` placeholders whose `setUp` inserts an `Insights Data Source v3` without the mandatory `title` and whose teardown deletes it by a name that is a hash — it could never run; the first failure leaves its users behind and the seven others die in `DuplicateEntryError`. `upstream/develop` **rewrote it entirely** (real tests on `insights/tests/base.py`, `factories.py`, `permissions_utils.py`, none of which exist here yet): take upstream's file at the merge |

The v2 **code** stays (fleet data may still sit in v2 doctypes); only the tests went. Two v2 code
defects were fixed instead of deleted, both marked: `FrappeTableFactory.get_table_columns`
restored (`9f71b28c`) and the dead `build_ibis_query` import (cherry-pick of upstream `3baf7f84`).

## Auto-marked (fork-markers workflow)

The fork-markers bot wrote this entry while the file was empty — 7e711e98 had
truncated it (see the commit that restored it). It says the same thing as the
`insights_data_source_v3.json` row of the table above; kept because a marker the
bot wrote is a marker somebody may go looking for.

- `insights/insights/doctype/insights_data_source_v3/insights_data_source_v3.json` — added `"permlevel": 1` to the `http_headers` and `api_custom_headers` fields — both carry credentials (DuckDB fetch `Authorization` header, REST API custom headers) on a doctype readable by every Insights User, so they are locked down like `connection_string`, matching upstream's classification of all four fields as credentials (7e711e98 "fix(security): the two header fields are credentials too")

## Contracts

The decisions an upstream merge must not undo. `scripts/fork_contracts.py` of `bvisible/neoffice-ci` (job
`contracts` of `fork-markers.yml`) reads this table at every push; red means upstream took one back.

| Contract | Rule | Pattern | Why |
|---|---|---|---|
| `insights/permissions.py` | present | `reads_as_guest` | #1195: a portal account reads what an anonymous visitor reads, never more |
| `insights/resolver.py` | present | `is_portal_account\(\)` | #1195: the refusal of a board shared with roles names those roles to a desk account only; a portal account gets the words a visitor gets |
| `insights/permissions.py` | present | `def deny_without_insights_role` | #1195: a workbook is not read by an account without an Insights role |
| `insights/insights/doctype/insights_workbook/insights_workbook.py` | present | `deny_without_insights_role` | #1195: the workbook has no visibility, so its controller carries the rule |
| `frontend/src2/App.vue` | present | `NeoCockpitInsightsSidebar` | ADR-015: the shared Neoffice chrome on every surface |
| `frontend/src2/main.ts` | present | `^followReaderTheme\(\)` | a page without the cockpit follows the reader's desk theme, after upstream's light default |
| `insights/insights/doctype/insights_team/insights_team.py` | present | `"Insights Admin" in roles and user in admin_team_members\(\)` | an Insights admin holds the role and sits in the Admin team, never one of the two alone |
| `insights/insights/doctype/insights_team/insights_team.py` | absent | `@(site\|redis)_cache` | what a team gives is read again by every request |
| `.gitignore` | absent | `^insights/public/frontend\s*$` | commit-the-build: re-ignoring the SPA empties the fleet's front |

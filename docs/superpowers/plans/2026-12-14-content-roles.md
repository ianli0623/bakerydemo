# Developer / Supervisor content roles

> **For agentic workers:** Use the approved design below and test-driven implementation in this session.

**Goal:** Developer edits every content page; Supervisor can inspect every saved page and preview published content or the latest saved draft without editing.

**Architecture:** Keep Wagtail page edit permissions for Developer. Give Supervisor a separate authenticated, read-only page catalogue, details and previews; enforce an allowlist at the admin request boundary so incidental model, group or superuser grants cannot bypass read-only behavior. Keep login, logout and personal credential security flows available. Never trust submitted page data for Supervisor previews.

**Tech stack:** Django 6 / Wagtail 7.4, server templates, existing security middleware.

**Spec:** The user's approved six-step plan and two roles in this chat. No deployment. Existing unrelated working changes must be preserved.

## Constraints and decisions

- Exact managed group names: Developer and Supervisor. No third content role.
- Supervisor takes precedence if existing memberships conflict, including a superuser flag.
- Developer gains edit on the root subtree, not additional publish / account management permissions.
- Do not introduce moderation: Supervisor cannot approve or publish, and no publishing role was requested.
- Preview means saved latest revision, not unsaved edits in another person's browser.
- Preview responses and draft details must be private/no-store and authenticated.
- Keep self-service password changes and logout functional; block site, user, media, collection and content administration for Supervisor.
- No automatic changes to existing account group membership. Report conflicts; user forms reject new dual-role assignments.

## Review focus

- Conflicting groups or superuser grants must never enable Supervisor writes.
- Anonymous, inactive and unrelated users must not read saved drafts.
- Published preview must use the live revision, not a newer draft.
- GET mutation endpoints and encoded/trailing-path variants must not bypass policy.
- Previews must not create revisions or change page content; invalid versions/modes must fail safely.

## Task 1: Read-only catalogue and enforcement

Files: `account_security/content_roles.py`, `content_review.py`, `middleware.py`, `wagtail_hooks.py`, settings middleware, review templates and `tests/test_content_roles.py`.

- [x] Write integration tests for Supervisor catalogue/draft preview, ordinary editor exclusion, blocked admin GET/POST and conflicting grants.
- [x] Run tests against existing implementation and confirm missing routes / unblocked permissions fail.
- [x] Implement authenticated catalogue, details and version-selected previews, private caching, fail-closed Supervisor admin middleware and a single review sidebar item.
- [x] Run focused tests, check page/revision snapshots unchanged and live/draft distinction.

## Task 2: Role provisioning and assignment

Files: `management/commands/configure_content_roles.py`, `forms.py`, group forms/views, managed role summary template, tests.

- [x] Test command idempotence, Developer all-page edit without new publish grants, Supervisor grant cleanup, invalid dual-role assignments and protected managed groups.
- [x] Implement an idempotent role setup command and fixed role summaries. Reject conflicting role assignments in both user creation and editing.
- [x] Preserve unrelated group permissions and account data. Prevent managed group renaming/deletion or raw permission editing.
- [x] Run command/form tests and existing group/user tests.

## Task 3: Local verification and documentation

- [x] Run the security suite plus the default Django test suite under test settings with an isolated test database.
- [x] Run targeted lint / format / Django checks and inspect the final diff.
- [x] Inspect local DB role assignments without secrets; record counts and conflicts. Back up affected group permission rows before applying local provisioning.
- [x] Apply only to local DB, verify grants, and use built-in browser to check role summary/catalogue/preview where an authenticated session is available.
- [x] Document operation and tests. Do not deploy, push or commit unrelated existing work.

## Execution notes

The user explicitly approved implementation; execute directly in this session without another design approval gate. Existing working branch has unrelated uncommitted work, so keep changes narrowly scoped and do not auto-commit it.

## Completion — 2026-12-15

27 role tests pass, including media chooser regression RED → GREEN. Full Django suite executed: 486 tests, 1 existing news-import failure, 5 existing resource-guide validation errors, 4 skipped; no account_security failures. Targeted Ruff/DjHTML and local Django system checks pass. Independent review completed; Important media choose grant fixed, legacy nonmanaged multi-group compatibility deferred and documented. Local PostgreSQL grants applied with two backups; no existing page/revision/account/membership changes. Both temporary browser accounts removed. See `docs/SEMI_E187_Content_Roles_Local_20261215_zh-TW.md` for operations and limitations. No remote deployment or Git commit/push.

## Local main integration requested — 2026-12-15

The user subsequently authorized merging this feature into main. Only the 14 role-related files are included; 41 unrelated modified/untracked files are preserved. A clean staged Git tree based on main passed the complete Django suite: 478 tests, no failures/errors, 4 skipped. Targeted Ruff and DjHTML also pass. The six mixed-working-tree failures above do not occur in this scoped snapshot. Local commit/merge is authorized; no remote push or server deployment is included.

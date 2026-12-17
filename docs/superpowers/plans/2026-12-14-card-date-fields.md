# Separate Card Number and Date Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans to implement the following tasks inline, preserving existing local changes.

**Goal:** Split the card's shared number/date input into an optional number and a required calendar date.

**Architecture:** Use Wagtail's DateBlock and native date picker. Normalize recognizable legacy dates when reading old cards, without modifying stored page JSON or inventing dates. Explicit date fields always take precedence, including an intentionally cleared date.

**Tech Stack:** Django, Wagtail StreamField, Nuxt/Vue, TypeScript.

**Spec:** User request of 2026-12-14: separate 編號／日期, choose 日期 with a date control, and make 日期 mandatory (interpreting 避填 as 必填).

## Global Constraints

- Local changes only; do not deploy, commit, push, or publish pages.
- Keep hidden category values and existing content intact.
- Apply the required date to the shared card item; undated old cards must be completed before saving.
- Require the date for draft saves as well as publication, using Wagtail's required_on_save setting.
- Recognize existing YYYY-MM-DD, YYYY/MM/DD, and YYYYMMDD dates; preserve all other numbers.
- Never substitute today's date for missing content.

## Review Focus

- Single-card and bulk StreamField reads must normalize identically.
- Clearing an explicit date must trigger validation rather than restore a date from the number.
- A new date must win over a number that happens to resemble a date.
- Impossible dates and real identifiers must remain numbers without fabricated dates.
- Both message APIs and frontend date labels must use the separate date field.

## Task 1: Card data and compatibility

- [x] Add and run failing `test_card_dates.py` tests for the five review conditions, required validation, the calendar widget, and serialization.
- [x] Add a required DateBlock, optional number label, and legacy read normalization in `bakerydemo/base/blocks.py` and `bakerydemo/base/card_dates.py`.
- [x] Update `bakerydemo/base/news_content.py` to read explicit dates and verify the news API.
- [x] Generate standard StreamField state migrations without rewriting page data.

## Task 2: Frontend and rendering

- [x] Add failing explicit-date and empty-date cases to `nuxt-bakery-demo/tests/message-lists.test.ts`.
- [x] Extend BakeryCard with a backward-compatible date property and update message-list mapping.
- [x] Show separate number/date values in regular cards and Django templates.
- [x] Run focused backend tests, frontend tests, type/format checks, and inspect the local admin date picker and public date labels.
- [x] Verify pending migrations target only the configured local database before applying them. Leave all remote environments untouched.

## Execution rulings

- `manage.py` loads `.env`, which points to PostgreSQL on localhost:5434; a plain Django setup without dotenv instead selects the repository's SQLite file. Back up and apply updates to the configured local PostgreSQL, after asserting the host is loopback. Do not change connection settings or access remote databases.

## Verification results

- 28 focused backend tests and 155 frontend tests pass.
- Nuxt typecheck, Ruff, Prettier, DjHTML and migration consistency checks pass.
- Browser verified separate 編號 and 日期* fields, a working calendar picker, legacy date prefill and unchanged public news dates.
- Draft-save validation gap found during independent review was fixed with required_on_save=True and a RED-to-GREEN regression test.
- Local PostgreSQL was backed up before applying the six state migrations; page bodies and revision JSON fingerprints match before and after. Backups are Git-ignored.
- No pages were published; no commit, push or deployment was performed.

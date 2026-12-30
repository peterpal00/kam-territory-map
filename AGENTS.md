# AGENTS.md – how to work on KAM Territory Map

Read this before changing anything. It is written for AI agents and human developers alike.

## What this is and who it is for

A desktop app (Windows, macOS Apple Silicon and Intel) that turns an Excel list of
regions and KAMs (key account managers) into territory maps of Budapest's 23 districts
and of Hungary's small regions. **The user is not technical.** Every decision is judged
by one question: would a person who never used a terminal understand what to do next?

* The **repository is entirely in English** (code, comments, docs, commit messages, README).
* The **app is bilingual**: Hungarian (default) and English. Every text goes through
  `kam_map.i18n.tr()` with both languages filled in.
* The README is written **for the end user**: simple words, many pictures, installation first.

## Ground rules

1. **No private data, ever.** The repo is public. No real names of people (KAMs), no customer
   or product data, no company names, hostnames, IPs, tokens or personal e-mail addresses.
   Use the invented names *Anna, Bence, Csilla, Dávid*. The user's real Excel files are never
   committed (also not in tests). Commits use the GitHub noreply identity
   (`peterpal00 <peterpal00@users.noreply.github.com>`). Scan before every push:
   `git grep -nIiE '<real names>|gmail|192\.168|token' -- ':!uv.lock'`.
2. **Never guess silently.** A row is placed on the map only on an exact (normalised) name
   match. Everything else is shown to the user with its row number and a plain reason.
   Anything the app fills in by itself (neighbour fill, suggestions) is visible and reversible.
3. **Official data stays the default.** Areas missing from the file stay grey unless the user
   chooses the neighbour fill. Custom strategies are options, never replacements.
4. **What you see is what you save.** The screen shows the same matplotlib figure that is
   saved. Preview-only marks (hand changes, filled areas, selection) go into
   `RenderedMap.preview_only` and are never on the saved picture.
5. Settings are saved after every change and survive restarts; a broken settings file
   must never stop the app from starting.

## Tooling

* Python 3.12, [uv](https://docs.astral.sh/uv/), `make`. Install with `make install`.
* **Always run uv with `UV_NO_CONFIG=1`** on a machine whose global uv config points at a
  private package mirror. `uv.lock` must only contain `pypi.org` / `files.pythonhosted.org`
  (`tests/unit/test_repo.py` checks it).
* Lint: `make lint` (ruff, line length 120).
* Always read and write text files with `encoding="utf-8"` (Windows defaults to cp1252 and
  breaks on Hungarian letters; this already failed CI once).
* GUI tests run headless: `QT_QPA_PLATFORM=offscreen make test`.

## Workflow for every change

1. **Branch and pull request.** `main` is protected: no direct pushes, no force pushes. Open a
   PR to `main`; it can be merged only when all required checks are green (see CI below).
2. **Write the code** in the right layer (see Architecture). Keep the GUI thin: logic belongs
   in `state.py`, `matching.py`, `reader.py`, `render.py`, where it can be tested without a window.
3. **Write tests that catch the class of bug, not only the instance.** Prefer rules checked on
   everything (property tests over all areas, audits over all widgets) to one example. Show
   that the new test fails on the old code (for example by temporarily breaking the fix).
4. **Run everything locally:** `make lint` and `QT_QPA_PLATFORM=offscreen make test`.
5. **Check the real program** when packaging, startup or file handling changed:
   `make build`, then run the built program with
   `--e2e examples/example_territories.xlsx <folder>` and
   `python tests/e2e/verify.py <folder>`.
6. **Update the pictures** if anything visible changed: `make docs-images`. Look at the new
   images. The finished maps (`docs/images/en_result_*.png`) are also the reference images of
   the end-to-end test, so they must be refreshed when the map look changes on purpose.
7. **Update the README as one of the last steps**: every user-visible change (new option,
   changed button, changed behaviour) is explained there in plain words, with the fresh
   screenshots. Developer-facing changes go to the "For developers" part of the README and to
   this file.
8. Bump the version in `pyproject.toml` when the change is user-visible (see Versioning),
   push, and watch the PR checks until they are green.

## Architecture

```text
src/kam_map/
  names.py        normalise names: accents, "-i" endings, "kistérség"/"járás", Budapest districts
  matching.py     rows -> areas; Issue kinds; scheme detection (kistérség or járás)
  reader.py       xlsx/xlsm/xls/ods/csv, header row and column detection, friendly ReadError
  state.py        the whole workflow: file, columns, decisions, fill mode, overrides, colours, legend
  export_list.py  "Save an updated list": the user's list brought up to the official areas
  render.py       matplotlib maps; preview-only artists; save to png/jpg/pdf/svg
  settings.py     JSON settings in the user config folder (KAM_MAP_SETTINGS_DIR overrides it)
  i18n.py         every UI and map text, English and Hungarian
  e2e.py          --e2e mode: drives the real window and writes a manifest for tests/e2e/verify.py
  ui/             PySide6: main window, pages (file, check, map), dialogs, widgets, theme
  data/geo.json   bundled map data, built by tools/build_geodata.py (never edit by hand)
tools/            geodata builder, example file, icon, screenshots, installation drawings, build info
tests/unit        fast tests, no window
tests/integration end-to-end from source, GUI tests, UX audit
tests/e2e         verify.py + expected answers for the example file
packaging/        PyInstaller spec and launcher
```

### Map data

* `make geodata` rebuilds `geo.json` from OpenStreetMap settlement borders, joined to KSH
  gazetteers (2012: kistérség 2007–2013; 2018: járás) through Wikidata P939. Every polygon is
  made from the same simplified OSM ways, so area, county and country borders line up exactly.
  Do not mix in boundaries from another source.
* Many data sources use an **older small-region list** (before the 2004/2007 changes), so 25 of
  the 174 official areas can be missing. `AppState.list_status()` recognises this; the user
  chooses between official (grey) and neighbour fill, and can save an updated list.

### UI rules (enforced by `tests/integration/test_ux_audit.py`)

The audit walks every page, tab, dialog, drop-down list and the map menu, in light and
simulated dark mode and in both languages. A new widget is covered automatically.

* Contrast of at least 4.5:1, measured on rendered pixels. The app uses its own light Fusion
  theme (`ui/style.py: apply_theme`) so dark mode never makes pop-ups unreadable.
* Everything clickable shows the pointing-hand cursor (global event filter).
* No visible text is a raw `tr()` key; no label or drop-down text is cut off at the smallest
  window size (1100 × 720); blue main buttons are always visible without scrolling.
* When you add a new kind of surface (a new dialog or pop-up), add it to `surfaces()` in the audit.

## Tests

| Where | What |
|---|---|
| `tests/unit` | names, matching, reader, settings, state, render, fill modes and updated list (property tests), repo guards |
| `tests/integration/test_gui.py` | the real window driven like a user |
| `tests/integration/test_ux_audit.py` | the UX rules above |
| `tests/integration/test_e2e_mode.py` | `--e2e` from source + the verifier |
| `tests/e2e/verify.py` | checks the packaged program's output: every area's pixel colour, files, screenshots, version |

`tools/make_example.py` writes `examples/example_territories.xlsx` **and**
`tests/e2e/example_expected.json` from the same invented rules, independently of the app's
matching code. Run it again whenever the example changes.

## CI (`.github/workflows/`)

| Workflow | When | What |
|---|---|---|
| `pr.yml` | pull requests to `main` (required to merge) | `ci.yml` + `package.yml`, nothing published |
| `release.yml` | merge to `main` (not for docs-only changes) | `ci.yml` + `package.yml`, publish a release, check the README download links |
| `retry.yml` | after a failed `release.yml` run on `main` | if the only failures are jobs GitHub never gave a machine (cancelled, no steps), waits 5 minutes and runs `gh run rerun --failed`, up to 5 attempts; a real failure is never repeated (`tools/retry_decision.py`) |
| `ci.yml` | reusable | ruff, unit, integration tests on Linux, Windows, macOS Intel |
| `package.yml` | reusable | version label, PyInstaller builds (Windows, macOS Apple Silicon on `macos-26`, macOS Intel on `macos-15-intel`), `--self-test`, end-to-end test of each finished program marked as downloaded, Gatekeeper must refuse it |

* Required check names are set in the "Protect main" ruleset. If you rename a job, update the
  ruleset too, or PRs can never be merged.
* GitHub's macOS (especially Apple Silicon) runners are sometimes not available; the job is then
  cancelled after ~15 minutes with "not acquired" and no steps. This is a GitHub-wide capacity problem,
  not a code failure. The end-to-end job of that platform then has nothing to test and fails with
  "There is no program to test": that is only a consequence and does not count as a real failure.
  `retry.yml` repeats such runs by itself (up to 5 times). To do it by hand:
  `gh run rerun <id> --failed`. If the retries are used up, check `gh run view <id>`, then rerun again.
  For that reason the Apple Silicon build and end-to-end test are **not** required to merge a PR
  (they still run). A release is only published when all three programs passed, so a missing
  Apple Silicon runner delays a release but never ships an untested program.

## Versioning and releases

* The version lives **only** in `pyproject.toml` (`major.minor.patch`). Raise *minor* for new
  features, *patch* for fixes.
* `package.yml` writes `src/kam_map/_build.py` (version, build number = workflow run number,
  commit, date) before building; the app shows it in the header, window title and Help
  (`kam_map.version_label()`); the end-to-end test checks that the program reports exactly the
  expected label. `_build.py` is never committed; without it the app says "development".
* Each merge to `main` publishes the release `v<version>-build.<run number>`, marked latest.
  The README links to `releases/latest/download/<file>`, so links never change.
* The programs are not signed with a paid certificate. The README explains the one-time
  Windows SmartScreen and macOS "Open Anyway" steps; the e2e job checks that Gatekeeper really
  shows that warning, so the README stays true.

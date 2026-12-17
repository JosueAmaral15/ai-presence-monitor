# Task 080 - Documentation Product and Agensi Refresh

## Goal

Complete useful work that does not depend on the physical encrypted-sync E2E:
publish one canonical documentation source through offline and web surfaces,
then refresh the local Agensi operator pack for the installed 0.15.4 command
contract and current marketplace rules.

## Scope

1. Add an English documentation home under `docs/` and a curated MkDocs
   navigation that continues to use repository Markdown as the source.
2. Prepare a static, accessible documentation build for Vercel without
   deploying it or claiming a public URL.
3. Package the curated Markdown set in wheels, standalone Debian packages and
   Linux release bundles.
4. Add an in-app offline documentation viewer and a tray command that opens it.
5. Validate local navigation, packaged files, wheel/DEB contents and offscreen
   Qt rendering.
6. Update the three text-only Agensi skills to the 0.15.4 lifecycle and command
   contract, remove prohibited external listing links and reassess packaging
   against the current marketplace eligibility rules.

## Boundaries

- `docs/` remains the only hand-maintained documentation source. Generated
  website output is not committed.
- Do not deploy to Vercel, create an Agensi account, configure payouts, upload,
  submit or publish without a separate external-action authorization.
- Do not include `.env`, credentials, databases, local account identifiers or
  machine-specific paths in documentation or marketplace artifacts.
- The Agensi pack operates an existing installation; current Agensi policy does
  not accept this dependency model. Keep it local and do not build or upload a
  submission ZIP unless marketplace eligibility changes.
- Keep the root `README.md` in English.

## Validation

1. Build the MkDocs site in strict mode and validate internal links.
2. Unit-test offline document discovery and tray parser/menu/dialog behavior.
3. Build wheel and `.deb`; inspect the required offline documentation paths.
4. Run focused tests, Ruff, mypy and the complete quality gate.
5. Validate each `SKILL.md` and scan the local pack for broken links, secrets,
   network behavior and external URLs.

## Rollback

The documentation viewer and static-site files are additive. Reverting the
task commits removes the tray command and packaging metadata without changing
the presence database, controls, services or `.env`. No external deployment or
marketplace state is created in this task.

## Completion Checklist

- [x] Canonical English documentation home and static-site build pass.
- [x] Offline documentation is accessible from the tray.
- [x] Wheel, `.deb` and Linux bundle contain the curated documentation.
- [x] Agensi skills use the current 0.15.4 command contract.
- [x] Agensi local pack passes scans and its submission blocker is documented.
- [x] Complete quality gate passes and evidence is recorded.

## Evidence - 2026-12-17

- The complete suite passed 557 tests with 87% aggregate coverage, Ruff, mypy,
  shell syntax, strict MkDocs, wheel/sdist build and diff checks.
- Offscreen Qt rendered the maximized offline viewer with the packaged icon,
  complete home content and stable controls.
- Playwright rendered desktop (1440x1000) and mobile (390x844) pages with no
  console errors or horizontal overflow.
- A development Debian `0.15.4-1` candidate passed full verification and install
  smoke; the release verifier now requires offline docs in the wheel and after
  installation.
- All three local skills passed `quick_validate.py`; their five text files had
  no external URL or broken relative link.
- No Vercel deployment, Agensi upload, account mutation or publication occurred.

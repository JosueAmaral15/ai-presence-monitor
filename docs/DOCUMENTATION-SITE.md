# Documentation site

The public documentation site and the desktop offline viewer use the Markdown
files under `docs/` as their canonical source. Internal planning, audit, task,
and rollback records are excluded from the public site build.

## Build locally

From the repository root:

```bash
python3 -m pip install -r requirements-docs.txt
python3 -m mkdocs build --strict
```

The generated static site is written to `site/`. It is a build artifact and is
not committed.

For local review:

```bash
python3 -m mkdocs serve --dev-addr 127.0.0.1:8010
```

## Vercel preparation

`vercel.json` defines the documentation build and `site/` output directory.
Connecting or deploying a Vercel project is an external publication action and
requires the repository owner's explicit authorization. Until a deployment is
validated, product metadata continues to point to the GitHub documentation.

## Offline application access

The system tray menu contains **Open documentation...**. The viewer resolves the
same curated documents from these locations, in order:

1. the active Python environment under `share/doc/ai-presence-monitor`;
2. the Debian system path `/usr/share/doc/ai-presence-monitor`;
3. the repository `docs/` directory during source development.

Wheel and Debian builds install the curated documentation and application icon.
The viewer only follows Markdown files that remain inside the documentation root;
web links are delegated to the operating system browser.

## Publication checklist

1. Run the strict MkDocs build.
2. Inspect desktop and mobile-width screenshots.
3. Confirm internal planning files are absent from `site/`.
4. Validate all installation and security links.
5. Deploy only after explicit publication authorization.
6. Update the canonical documentation URL only after the deployed site passes a
   live HTTP check.

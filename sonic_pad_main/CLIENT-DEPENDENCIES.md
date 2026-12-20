# Printer client dependency maintenance

Both clients use Vue 2 class components and Vuetify 2. The local packages in
each vendor directory contain MIT-licensed code from pinned public npm releases.
They are private builds for these two applications. They are not published to a
registry. They do not provide ongoing upstream Vue 2 support.

## Rebuilding

From this directory run `python3 rebuild_client_deps.py` with Python 3.11 or
newer. The generator verifies SHA-256 before reading each archive and never
runs downloaded install scripts. Both clients carry the same archives so that
each directory is a self-contained build context. Regenerate both lockfiles
when changing an archive. Confirm the SHA-512 integrity entries with a clean
`npm ci`. The upstream metadata and licenses are included in each archive.

## Scope of the changes

* Vue, the template compiler and the SFC compiler check own properties for
  class and style bindings. Raw-text parsing finds the end tag before extracting
  the body. See GHSA-g3ch-rx76-35fx and GHSA-5j4c-8p2g-v4jx.
* Vue I18n rejects inherited locale keys and skips reserved keys during deep
  merges. See GHSA-mp7h-j8pr-w35w.
* Vuetify copies own properties in preset merges and renders date titles as
  text. See GHSA-3jp5-5f8r-q2wg and GHSA-9w3x-85mw-4fwm.
* Vue ECharts uses the Vue 2 compatible wrapper with an updated ECharts peer
  range. The clients use ECharts 6 and ECharts GL 2.1.
* The documentation uses the Just the Docs gem directly with Jekyll. This
  removes the old GitHub Pages bundle and remote theme downloader.

The archives include the entry points used by these applications. They omit
unused builds, maps and development sources. Review upstream advisories
against the versions in PINS even when dependency scanners report no issues.
Standard registry audits cannot validate the contents of local forks.

## Validation

Run `node ../check_client_deps.cjs` after `npm ci` inside each client.
The printer client workflow builds both applications, runs Fluidd unit tests
and the Mainsail Cypress dashboard check, and builds the documentation.
These checks do not exercise a physical printer.

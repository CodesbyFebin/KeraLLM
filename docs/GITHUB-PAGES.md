# KeraLLM GitHub Pages preview

Project URL: https://codesbyfebin.github.io/KeraLLM/

The Pages workflow builds Studio from source, publishes the responsive local dashboard and scoped PWA, and runs a real Chromium smoke test before deployment. The production Next.js/FastAPI architecture remains unchanged.

```sh
pnpm install --frozen-lockfile
pnpm --filter @kerallm/web build:studio
node apps/web/github-pages/build.mjs
node apps/web/github-pages/smoke.mjs
python3 -m http.server 8080 --directory apps/web/.next/pages-preview
# Open http://localhost:8080/KeraLLM/
```

The app shell, course and tour work offline after the service worker installs. Python, SQL and additional inference runtimes are cached as used; model weights are downloaded/imported with consent and subject to browser storage quota and eviction. GPU and native APIs depend on the device/browser. Speech recognition may use a browser-operated service with consent. Pages does not supply a FastAPI server, remote credentials, databases, remote GPU jobs, competitions or hosted collaboration. The preview disables cloud credentials and cloud inference and blocks cowork gateway requests. No environment secrets are bundled.

GitHub Pages cannot supply the custom HTTP security headers configured for the full-stack deployment (including worker CSP); do not use the public preview for confidential files or untrusted Python. The local notebook is for trusted code. Use a dedicated origin and authenticated deployment for production. Bundled audio provenance and native-pronunciation review are documented in the reference UI notes; the preview does not establish distribution rights or quality certification.

## Offline completeness and performance

The generated cache inventory distinguishes required shell files from optional assets. The worker installs the required files before activation (and rolls back its new cache if that fails), then caches optional files individually with bounded concurrency. A missing optional file no longer prevents offline shell activation. The dashboard reports missing files from the actual controlling worker rather than from the registration promise, and offers a retry that fetches only missing entries. A failed essential install or update is surfaced; an already active older worker is retained when an essential update fails. Model weights and lazy runtime packages are not part of the initial shell completeness count. A runtime feature may still need its own one-time download.

GitHub Pages does not provide the COOP/COEP response headers required for cross-origin isolation. Its normal non-isolated browser context cannot use SharedArrayBuffer for threaded WASM. The checked-in Studio currently explicitly configures both ONNX and wllama for one thread **on both hosting variants**; the current Next.js header configuration does not enable COOP/COEP either. Do not attribute measured differences to multithreading without verifying a separately configured isolated deployment and runtime thread settings.

## Preview CSP

The generated HTML has an enforcing, early meta Content-Security-Policy. Home, Learn, Tour and the server notice allow only same-origin connections and local scripts. Studio allows same-origin and blob resources plus the explicit Hugging Face model/CDN and MLC model-library origins in `policies.mjs` for consented model downloads. Inline scripts and arbitrary remote script origins are not allowed. Studio retains inline styles, blob workers and `unsafe-eval` for the existing DuckDB/Arrow runtime (removing it caused a real SQL failure); this is a weaker script policy than the other pages. Meta CSP cannot specify frame-ancestors, response security headers, or impose response CSP on separately served workers; same-origin access is not scoped to this repository's path. Notebook execution now uses a separate opaque-origin iframe with its own hash-based CSP and a disposable blob Worker; its network connections are denied, and only fixed bundled runtime bytes and the selected code/data are transferred. This reduces app-origin exposure but is not a guarantee against browser or runtime vulnerabilities. Browser-operated speech services remain outside this policy. Model CDN endpoints may change, and live model generation/download under this policy must be verified separately.

## Verification

The Pages build gate checks actual Chromium service-worker installation, local SQL and Python execution, offline navigation, Malayalam conversion, mobile width, cloud credential gating, unexpected requests, console errors and page exceptions. It tests an actual optional-file 404 with successful repair, an essential-file 404 with failed activation, and actual browser CSP denial of an unapproved external fetch.

To exercise the deployed build from an internet-connected machine (the fault-injection cases run only against the local test server):

```sh
KERALLM_PREVIEW_URL=https://codesbyfebin.github.io/KeraLLM/ node apps/web/github-pages/smoke.mjs
```

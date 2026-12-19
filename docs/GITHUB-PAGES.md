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

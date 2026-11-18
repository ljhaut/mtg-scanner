# Client development

The client uses React 19, TypeScript, Material UI, Axios and Vite. It uploads one
photo at a time and stores selections in React state. See the [overview](../README.md)
and [backend setup](../server/README.md) before running the complete application.

## Installation and commands

To start both services together after setup, use the [root launcher](../README.md#start-the-app).

Run from `client/`:

```bash
npm ci
npm run dev
```

Use `package-lock.json` for reproducible installation. No Node version is pinned;
choose a maintained compatible LTS release. Vite is configured for port 5173; check
its printed URL if the port is occupied. Wait for backend model initialization
before uploading.

| Command | Purpose |
| --- | --- |
| `npm run dev` | Development server |
| `npm run lint` | ESLint |
| `npm run build` | TypeScript project compilation followed by Vite build into `dist/` |
| `npm run preview` | Local preview of the built bundle |

## End-to-end tests

Playwright is configured for Chromium against a local Vite dev server on
`http://127.0.0.1:4175`. The dev server is started by Playwright via
`tests/dev-server.mjs` with `VITE_API_URL` defined as `/api`.

Run from `client/`:

```bash
npm run test:e2e
```

Install the Chromium shell once if needed:

```bash
npx playwright install chromium --only-shell
```

The e2e setup mocks the API. Behavior notes covered by the suite include:

- Picker and paste are locked while a request is in flight and after results
  are shown.
- A retained draft remains after a failed request.
- “Scan another image” clears results.
- Editing an excluded card keeps it excluded until “Include card” restores its
  current selection.

There is no configured client unit test script; browser tests are the e2e suite
above.

## API routing and configuration

`src/services/api.ts` uses `VITE_API_URL`, defaulting to `/api`. During development,
`vite.config.ts` forwards `/api` to `http://localhost:8000` and strips that prefix.
For example, `/api/image-upload` reaches backend `/image-upload`.

An explicit non-secret local setting can be supplied with:

```bash
VITE_API_URL=http://localhost:8000 npm run dev
```

Vite substitutes frontend configuration at build time; rebuild to change the API
base in a deployed bundle. These settings are public and must never contain secrets.
Changing `SERVER_PORT` does not automatically change the Vite proxy target.

The backend permits direct cross-origin browser requests from
`http://localhost:5173`. Different hosts or ports need an intentional CORS change
when bypassing the proxy. A same-origin proxy avoids that cross-origin requirement.

The development proxy is not included in `dist/`. Production hosting must proxy
`/api` and strip the prefix, or the bundle must be built with an appropriate API
base URL and backend CORS configuration. Preview does not start the API or reproduce
the development proxy.

## Component responsibilities

| Source under `src/` | Responsibility |
| --- | --- |
| `main.tsx`, `App.tsx` | React mounting and Material UI theme |
| `components/ImageUpload.tsx` | File/paste events, object URL lifecycle, upload state, errors and reset |
| `components/UploadPanel.tsx` | File input, supported-format guidance and scan action |
| `components/ScanResults.tsx` | Selections, disregarded rows, finishes and manual candidate overrides |
| `components/DetectedCardResult.tsx` | OCR display, corrected-title search, alternatives dialog and set filter |
| `components/CardCandidateCard.tsx` | Printing metadata, prices and selection controls |
| `components/ZoomableCardImage.tsx` | Crop/reference comparison and enlarged viewing |
| `components/SelectedCardsTotal.tsx` | Currency totals, selected list and clipboard export |
| `services/scannerService.ts` | Multipart uploads and printing searches |
| `types/scan.ts`, `types/selection.ts` | Response contracts and local selection types |

## State and selection behavior

Selections are keyed by `mask_index`, not printing UUID: multiple detected physical
cards can share a printing. Initial selection uses `suggested_printing_id`, falling
back to the first match. Choosing another printing resets its finish to nonfoil;
selecting the same candidate preserves the current finish.

Disregard is an independent set of `mask_index` values. It filters rows out of
totals and export without clearing the saved candidate or finish. Toggling it back
on restores the previously saved selection. Reset and reload discard all selections;
there is no persistence endpoint or browser-storage collection.

Manual title search replaces one row's candidates and selects the first result.
It does not rerun visual ranking. The row uses source `none` and status
`visual_index_unavailable` for these title-only choices. Set filtering operates on
already returned candidates, not the whole database.

Server serialization omits null fields. Upload and manual-search normalization fill
missing name scores from `score` and missing visual scores with null. Keep frontend
types, backend schemas and [API documentation](../docs/api.md) consistent when
changing response contracts.

## Price calculations and export

Nonfoil uses `usd`/`eur`; foil uses `usd_foil`/`eur_foil`. Etched and ticket pricing
may exist in API data but are not selectable in the current UI. Totals are separate
per currency without conversion, use JavaScript numbers, and display two decimals.
Missing prices are excluded from the corresponding sum and price count.

Clipboard export includes names, sets, collector numbers, finish, available prices
and totals. Browser clipboard availability and permissions can cause copying to
fail; the button reports the result.

## Manual verification

After UI changes, run lint and build. With a ready backend, exercise affected flows:
file selection and paste, upload, empty results, request failures, crop comparison,
manual title correction, set filtering, printing/finish selection, disregard/include,
missing prices, duplicate printings, clipboard copy and reset. Check narrow and wide
layouts. See [troubleshooting](../docs/development.md) for routing and startup issues.

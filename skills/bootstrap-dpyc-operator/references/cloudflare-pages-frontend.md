# Optional Cloudflare Pages frontend

`tollbooth-sample` is the backend template: a FastMCP operator on Horizon.
An operator who wants a browser app builds a separate Cloudflare Pages
site on [`@tollbooth-dpyc/web`](https://github.com/lonniev/tollbooth-web), the
shared browser SDK for Tollbooth DPYC™ front ends.

Live Pages exemplars:

- [lonniev/optionality-mcp](https://github.com/lonniev/optionality-mcp) — `frontend/` on Cloudflare Pages, `/mcp` proxied same-origin
- [lonniev/beesknees-mcp](https://github.com/lonniev/beesknees-mcp) — same layout; `frontend/functions/mcp.js` uses the shared Pages proxy

## Shared building blocks

Reach for the package before writing a site-local copy:

| Need | Use |
|---|---|
| App frame, session, sign-in gate, theme, debug log | `AppShell` |
| npub sign-in | `NpubGate`, wrapped in a column at least `42rem` wide (`max-w-2xl`) so the gate keeps its full width on a tablet or desktop |
| Scrubbed call log | `DebugPanel` (mount last) |
| Tables | `TableShell` / `SortHeader` / `PageControls` / `TableFilter` |
| Loading copy | `QuoteScroller` |
| Account and Nostr profile | `AccountPage` / `NostrProfilePanel` |
| Theme | `ThemeToggle` / `bootstrapTheme` |
| Guided tour | `TourProvider` / `useTourSwitch` |
| Languages | `LanguageChooser` / `Tx` |
| Lightning invoice | `InvoiceQr` / `payLink` |
| Same-origin `/mcp` on Pages | `@tollbooth-dpyc/web/pages-proxy` (`makeMcpProxy`) |

The Pages Function is the whole proxy:

```js
// frontend/functions/mcp.js
import { makeMcpProxy } from "@tollbooth-dpyc/web/pages-proxy";
export const onRequest = makeMcpProxy("https://<your-operator>.fastmcp.app/mcp");
```

Copy the live exemplar's `frontend/` layout (Vite + React, `functions/mcp.js`, Pages
deploy) and keep the operator MCP as the Horizon backend this skill already scaffolds.

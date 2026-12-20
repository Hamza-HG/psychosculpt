# PsychoSculpt Books

A curated digital library of dark psychology, persuasion, power, and human-behavior books. The primary surface is a single self-contained storefront (`index.html`), with an interactive 3D bookshelf (`slides/index.html`) embedded as a hero/feature.

Downloads are protected by Vercel Serverless Functions and a signed browser-session cookie. The flow is:

```
Main Page → AdBlueMedia offer → Request Book Page (choose one book)
→ server validates the session → browser downloads from Google Drive → redirect to Main Page
```

The site has no build step and no npm dependencies. The server code uses only Node.js built-ins and Vercel's runtime. There is no database, Redis/Upstash, external session store, download ticket, access token, Google Drive API, or Google service account.

## What's in this project

```
.
├── index.html                     # Main storefront: catalogue, search, filters, modals, FAQ, offer buttons
├── slides/
│   ├── index.html                 # 3D book-shelf showcase (embedded via iframe in index.html)
│   ├── covers/                    # Cover images (WebP)
│   ├── thumbs/                    # Thumbnail images (WebP)
│   └── out/                       # Generated metadata: books.csv, manifest.json, embed.json
├── api/                           # Vercel Serverless Functions (Node.js)
│   ├── start.js                   # POST: set signed ps_session cookie (pending)
│   ├── offer-return.js            # AdBlueMedia Redirect URL: mark session active after minimum delay
│   ├── request-book.js            # Protected Request Book Page (HTML) or redirect to /
│   ├── books.js                   # GET: public book list ({id, title} only)
│   ├── download/
│   │   └── authorize.js           # POST: validate session/book, clear cookie, return Drive URL
│   └── _lib/                      # Server-only helpers (underscore-prefixed, not public endpoints)
│       ├── books.js               # Book catalogue + URL validation (real Drive URLs belong in BOOKS_JSON)
│       ├── config.js              # Fixed session timings + SESSION_SECRET check
│       ├── http.js                # HTTP helpers, cookies, error handling
│       ├── request-book-page.js   # Protected Request Book Page HTML template (server-only)
│       └── session.js             # Stateless signed HttpOnly session cookie
├── vercel.json                    # Rewrites for /request-a-book and /request-a-book.html
├── .vercelignore                  # Keeps docs/local notes out of the public deployment
├── .env.example                   # Environment variable template (no secrets)
├── PRODUCT.md                     # Product brief: audience, positioning, capabilities, constraints
├── PsychoSculpt Emblem in Crimson and Ivory.png
└── Duality of Mind and Knowledge.png
```

## Features

- Catalogue with covers, categories, formats, and a detail modal.
- Search, category filters, sort control, featured "Editor's Pick", and a mobile sticky bar.
- "Explore By Topic" cards, manipulation-tactics carousel, comparison table, defense playbook, and FAQ.
- Sponsor-offer download flow (AdBlueMedia) followed by a server-protected Request Book Page.
- One download per browser session in normal use: choose one book, initiate the download, then return to the Main Page.
- Google Drive URLs released only after server-side session validation — URLs are never present in the protected page source, frontend JS, `/api/books`, or (when using `BOOKS_JSON`) committed to GitHub.
- 3D bookshelf view that can open the matching book modal in the storefront.

## How the protected flow works

1. **Main Page → offer.** Any download button calls `startOffer()` in `index.html`. It first `POST`s `/api/start`, which sets a signed, `HttpOnly`, `SameSite=Lax` `ps_session` cookie containing a `startedAt` timestamp (HMAC-SHA256 using `SESSION_SECRET`; `Secure` is added automatically on HTTPS). It then opens the existing AdBlueMedia locker (`_GK()`).
2. **AdBlueMedia → Request Book Page.** When AdBlueMedia redirects back to the configured Redirect URL (`/api/offer-return`), the function verifies the cookie signature, checks that the session has not already been activated, and enforces a minimum server-side delay (6 seconds) before marking the cookie active with an `activatedAt` timestamp. It then redirects `303` to `/request-a-book`.
3. **Protected page.** `/request-a-book` and `/request-a-book.html` are rewritten to `/api/request-book`. The function serves the page only when a valid, unexpired active session cookie exists; otherwise it redirects to `/`. There is no static `request-a-book.html` file in the deployment. The page receives only public book IDs/titles from `/api/books`.
4. **Choose a book.** The page `POST`s JSON `{ bookId, email, requestId }` to `/api/download/authorize` (email is the existing optional field; no extra form steps). For every identifiable book request the backend first sends one Telegram notification (email, book title, date/time) when `TELEGRAM_BOT_TOKEN`/`TELEGRAM_CHAT_ID` are configured, whether the download then succeeds or fails; a Telegram failure never blocks the download. The server validates the signed session cookie and book ID, clears the `ps_session` cookie, and returns `{ downloadUrl }` from the selected `BOOKS_JSON` entry. No CSRF token is used; the `SameSite=Lax` cookie and the required JSON content type block basic cross-site form posts.
5. **Download starts.** The page loads the returned Drive URL in a hidden iframe, which triggers the browser download from Google Drive. It shows "Download initiated" (not "completed") and redirects the original tab to `/`.

The session is intentionally storage-free: all session state lives in the signed cookie. Clearing the cookie after authorization makes the normal flow one download per browser session, but it cannot guarantee strict one-time access (see [Security limitations](#security-limitations-important)).

## Requirements

- A Vercel project connected to this repository (Node.js Serverless Functions; no build step required).
- `SESSION_SECRET` — a random secret of at least 32 characters.
- `BOOKS_JSON` — the book catalogue with each book's public Google Drive download URL.
- No database, Redis/Upstash, Google Cloud project, OAuth client, service account, or Drive API is needed.

## Environment variables (Vercel)

Add these in **Vercel → Project → Settings → Environment Variables** (Production, and Preview if you test previews). Values are server-side only. Never commit them or prefix them with `NEXT_PUBLIC_`/`VITE_`.

| Variable | Required | Purpose |
| --- | --- | --- |
| `SESSION_SECRET` | Yes | Random secret of at least 32 characters used to sign and verify the session cookie. Generate with `openssl rand -hex 32`. |
| `TELEGRAM_BOT_TOKEN` | No | Bot token from @BotFather for book-request notifications. Server-side only; when unset, notifications are skipped. |
| `TELEGRAM_CHAT_ID` | No | Personal Telegram chat id that receives book-request notifications. Server-side only. |
| `BOOKS_JSON` | Yes (for books to appear) | JSON array of books including each book's full Google Drive `url` (base64 of the JSON array is also accepted). Set this in Vercel rather than committing real Drive URLs to the public GitHub repo. When unset, all placeholder entries in `api/_lib/books.js` are hidden. Schema is shown under [Adding new books later](#adding-new-books-later). |

Telegram notifications are optional and use the two variables above. Session timings are fixed in `api/_lib/config.js` (`MIN_OFFER_SECONDS = 6`, `ACCESS_TTL_SECONDS = 600`, `GATE_TTL_SECONDS = 900`); edit that file and redeploy if you want different values. `.env.example` contains the same variables with no real values. After changing environment variables, redeploy so functions pick them up.

## Google Drive link setup

No Google Cloud project, OAuth, service account, or Drive API setup is needed. The download is a browser redirect to a public Drive link after the server validates the session.

1. Upload your PDF/EPUB files to your own Google Drive (binary files, not Google Docs/Sheets — or export them to PDF/EPUB first).
2. Share each file (or folder) so that **Anyone with the link** can view/download it. Direct download without Google sign-in requires public link sharing.
3. Build each direct download URL from its Drive file ID:
   `https://drive.google.com/uc?export=download&id=<FILE_ID>`
4. Put each book's `id`, `title`, and full `url` into the server-side `BOOKS_JSON` environment variable in Vercel (do not commit real URLs because this repo is public). See [Adding new books later](#adding-new-books-later). `api/_lib/books.js` keeps only placeholder entries with empty URLs.

The backend validates `BOOKS_JSON` URLs against `drive.google.com` / `drive.usercontent.google.com` over HTTPS. After authorization, `/api/download/authorize` returns the selected URL and the browser downloads directly from Google Drive; Vercel does not fetch, stream, or proxy the file. Because the links are public, anyone who obtains a link can use it outside this site — keep that in mind before sharing the catalogue or URLs.

## AdBlueMedia Redirect URL setup

In the AdBlueMedia / CPALead dashboard for the locker (`MANih_gvx_mzeMUc` in `index.html`), set the **Redirect URL** to:

```
https://psychosculpt.vercel.app/api/offer-return
```

If you use a custom domain, use `https://<your-domain>/api/offer-return`. The URL must be a normal top-level GET/redirect back to your site so the browser sends the `SameSite=Lax` `ps_session` cookie. If AdBlueMedia appends query parameters, that is fine — the endpoint ignores them.

Do not point the Redirect URL at `/request-a-book` directly; it must go through `/api/offer-return` so the session can be marked active. Also ensure the offer buttons in `index.html` keep calling `startOffer()` (not `_GK()` directly).

## Adding new books later

> **This repository is public on GitHub.** Keep real Google Drive URLs out of committed files. Set the catalogue in the Vercel `BOOKS_JSON` environment variable, which is server-only. The placeholder array in `api/_lib/books.js` is only a fallback for local testing or a private fork.

1. Upload the PDF/EPUB and enable public link sharing (**Anyone with the link**). Copy its Drive file ID and build the direct download URL `https://drive.google.com/uc?export=download&id=<FILE_ID>`.
2. In **Vercel → Project → Settings → Environment Variables**, edit `BOOKS_JSON` (Production and Preview) with a JSON array:

   ```json
   [
     {
       "id": "unique-public-slug",
       "title": "Book Title — Author Name",
       "url": "https://drive.google.com/uc?export=download&id=THE_GOOGLE_DRIVE_FILE_ID"
     }
   ]
   ```

   - `id`: public lookup slug (same value shown to the browser only as an identifier)
   - `title`: display label in the dropdown
   - `url`: server-only Google Drive download URL; must be HTTPS on `drive.google.com` or `drive.usercontent.google.com`
   - If your dashboard requires a single-line value, minify the JSON or base64-encode it (`base64 -w0 books.json`); the server accepts either.

3. Redeploy (or trigger a new deployment) so the functions pick up the changed env var. Vercel env changes do not apply to the currently running deployment automatically.
4. Entries with an empty `url`, an invalid URL, a non-Drive host, or a duplicate `id` are automatically hidden from `/api/books` and cannot be downloaded.

To remove a book, delete its entry from `BOOKS_JSON` and redeploy. To change a title, edit `title` in `BOOKS_JSON`; keep `id` stable once shared. For local development without Vercel env vars, you may temporarily edit `api/_lib/books.js` — just never commit real Drive URLs to the public repository.

## Deploying on Vercel

1. Connect the repository to Vercel (project root = this folder).
2. Add `SESSION_SECRET` and `BOOKS_JSON` in **Settings → Environment Variables** (plus `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` if you want book-request notifications).
3. Deploy. Vercel detects the `api/` functions automatically; there is no build command needed and no Redis/database integration to add. Keep `vercel.json` so `/request-a-book`, `/request-a-book/`, and `/request-a-book.html` route to `/api/request-book`.
4. Confirm the root `/` serves `index.html` and `/request-a-book` redirects to `/` when opened directly in a fresh browser/incognito window.

### Why the URL rewrites matter

The protected Request Book Page lives only inside `api/_lib/request-book-page.js` and is rendered by `/api/request-book`. There is intentionally no static `request-a-book.html` in the repo, so nobody can bypass the session check by requesting the HTML file directly. The rewrites in `vercel.json` keep the friendly URL working while routing it through the server.

## Testing the full flow

### Local development

Use the Vercel CLI so `/api/*` functions and rewrites run:

```bash
cp .env.example .env.local
# Edit .env.local:
#   SESSION_SECRET=<any 32+ char random string>
#   BOOKS_JSON=[{...}]              # at least one valid book with a full Drive url
npx vercel dev
```

No `COOKIE_SECURE` setting is needed: cookies are marked `Secure` automatically when the request arrives over HTTPS (including Vercel's `x-forwarded-proto`), and are not marked `Secure` on local `http://localhost`.

Open `http://localhost:3000/` (or the port Vercel CLI prints). You can also test the API flow with `curl`/a browser:

1. Open a fresh browser profile or incognito window. Visit `/request-a-book` directly — it must redirect to `/`.
2. On the main page, click any download button. Confirm `POST /api/start` returns `200` and sets `ps_session` (`HttpOnly`, `SameSite=Lax`; `Secure` only on HTTPS).
3. Complete or open the AdBlueMedia offer. If testing locally without completing an offer, wait at least 6 seconds, then manually open `http://localhost:3000/api/offer-return` in the same browser to simulate the redirect back.
4. You should land on `/request-a-book` with a working book dropdown (only books with valid Drive URLs are listed).
5. Select a book and click **Download book**. The page should show "Download initiated", the browser should start downloading from Google Drive, and the original tab should return to `/`.
6. Press Back or revisit `/request-a-book` in the same browser — you must be redirected to `/` because the session cookie was cleared.
7. Start the flow again and confirm you can download once more after a new offer return.

Useful manual checks with `curl` (production or local):

```bash
# Start pending session (saves cookies to jar.txt)
curl -i -X POST http://localhost:3000/api/start -c jar.txt

# Wait at least 6 seconds, then simulate the AdBlueMedia return
curl -i -b jar.txt -c jar.txt http://localhost:3000/api/offer-return   # expect 303 -> /request-a-book

# Protected page requires the active cookie
curl -i http://localhost:3000/request-a-book                          # expect 302 -> /
curl -i -b jar.txt http://localhost:3000/request-a-book               # expect 200 HTML

# Public book list only (no Drive URLs)
curl -i -b jar.txt http://localhost:3000/api/books

# Authorize a download (JSON body; returns the selected Drive URL and clears the cookie)
curl -i -b jar.txt -c jar.txt -X POST http://localhost:3000/api/download/authorize \
  -H 'Content-Type: application/json' \
  -d '{"bookId":"dark-psychology-jonathan-mind"}'
```

Security/edge cases worth verifying after deployment:

- Replaying the old `/api/offer-return` URL with an already-activated cookie does not create a fresh session; it redirects to `/`.
- A forged/expired `ps_session` cookie gets redirected to `/` from `/request-a-book` and gets `401` from `/api/books`.
- A pending (`startedAt` only) cookie cannot open `/request-a-book` or `/api/books`.
- Calling `/api/download/authorize` with an unknown book ID or non-JSON content type does not clear the session.
- After a successful authorization, the browser cookie is cleared and revisit attempts redirect to `/`.
- The Request Book Page HTML, its inline JS, `/api/books`, and static files do not contain any Drive URLs or file IDs.
- A second `/api/download/authorize` call without the cleared cookie returns `401 no_access`.
- In production, `/PRODUCT.md`, `/README.md`, `/.env.example`, and `/security-idea.txt` return `404`; `/slides/out/*` contains only public cover metadata (no Drive links or PDFs).
- `slides/index.html` links back to `../index.html#books` when opened standalone.

A local Node harness can exercise the handlers with an in-memory HTTP server and a test `BOOKS_JSON`. For production verification, run one complete flow and confirm the browser initiates a download from Google Drive and the original tab returns to `/`.

## Security model

- **Signed session cookie only.** `/api/start` sets a `ps_session` cookie containing a `startedAt` timestamp. `/api/offer-return` verifies its HMAC-SHA256 signature with `SESSION_SECRET`, checks the minimum delay, and replaces it with an active cookie containing `activatedAt`. The cookie is `HttpOnly`, `SameSite=Lax`, `Path=/`, and `Secure` on HTTPS. Expiry is enforced server-side. No session data is stored on a server or database.
- **Authorized URL release.** Book pages and `/api/books` only expose public book IDs and titles. Google Drive URLs never appear in HTML/JS, `/api/books`, or (when using `BOOKS_JSON`) the GitHub repository before authorization. `/api/download/authorize` returns the selected book's URL only after validating the session cookie and book ID, and clears the cookie in the same response. No Google API credentials or server-side file proxy are involved.
- **Request validation.** `POST /api/download/authorize` requires a valid active cookie, a known book ID, and `Content-Type: application/json`. Cross-site HTML forms cannot send that content type, and the `SameSite=Lax` cookie is not attached to cross-site POSTs in modern browsers. No CSRF token is needed.
- **No hidden-client-security assumptions.** Endpoint names, HTML/CSS/JS, and public book IDs are treated as public. The browser's disabled buttons, hidden elements, and inline JS are UX only; session validation and book lookup happen in the functions.
- **Public deployment hygiene.** `.vercelignore` keeps `README.md`, `PRODUCT.md`, `.env.example`, `.env*`, `.impeccable/`, and local notes such as `security-idea.txt` out of the deployed static site. The repository is public, so `SESSION_SECRET` and real Drive URLs belong only in Vercel environment variables, never in committed files.
- **No file proxying.** Downloads go directly from Google Drive to the browser after authorization, so Vercel bandwidth and function duration are not consumed by file transfer.

## Security limitations (important)

**1. There is no persistent shared storage, so strict one-time access is not guaranteed.** The session is a signed cookie held by the browser, not a server-side record. After authorization the server sends a cookie-clearing header, which makes normal browser use one download per session. However:

- A user who copies or saves the old `ps_session` cookie value can replay it until it expires (`ACCESS_TTL_SECONDS = 600`), because the server cannot mark it used without shared storage.
- Two requests sent concurrently before the browser applies the clearing cookie could both be authorized. The page's loading guard reduces accidental double-submits, but it is client-side only.
- Clearing cookies or using a private window starts a fresh session. There is no user account or identity.

Strict single-use enforcement would require a server-side shared store (for example Redis/Upstash or a database) that records consumed sessions. This project intentionally does not use one. The current design is a practical speed bump, not a guarantee.

**2. AdBlueMedia's Redirect URL alone does not prove offer completion.** The current integration only has a Redirect URL and no server-to-server postback or verification. The server can verify that a signed pending session existed, that a minimum delay (6 seconds) elapsed, and that the cookie was signed correctly — but it cannot distinguish a real AdBlueMedia redirect from a user manually opening `/api/offer-return` after waiting. Anyone can call `/api/start`, wait 6 seconds, and call `/api/offer-return`. Do not claim that offer completion is proven.

To truly close this gap, AdBlueMedia/CPALead would need to provide one of:

- a **server-to-server postback (S2S callback)** to your backend containing a unique sub-ID/session ID and a verifiable status or signature, ideally with an API to query conversion status; and/or
- a trusted conversion API that your server can validate before activating the pass.

That would require shared state and/or verification logic not present in this simplified version.

**3. Drive links are public once released.** The direct download links must be shared publicly on Google Drive for the redirect flow to work. Anyone who downloads a book can copy and share the file or its link, and anyone who obtains a Drive URL can use it directly without going through this site. The site hides URLs until authorization, but it cannot revoke Google Drive link access or prevent sharing. There is no DRM. Because the GitHub repository is public, never commit real Drive URLs — use `BOOKS_JSON` in Vercel.

**4. Session/browser constraints.** Cookies are tied to a browser session. There is no user account, so a shared browser shares the session until it is consumed or expires. Rotating `SESSION_SECRET` invalidates all existing session cookies. There is no rate limiting or UA binding, because both would require shared state or add complexity; Vercel platform protections and the fixed minimum delay are the only throttles.

**5. Google Drive controls the download.** Large files may trigger Google Drive's virus-scan or quota interstitial, and Google can change link behavior, rate-limit, or remove content at any time. Because the redirect happens in a hidden iframe, a Google interstitial that refuses framing could prevent the download; if that happens, the session cookie is still cleared. Test each configured link in a fresh browser after changing it.

**6. Third-party scripts on the Main Page.** `index.html` still loads the existing AdBlueMedia script and external fonts/CDNs. Those are part of the existing site functionality; the protected Request Book Page does not load the AdBlueMedia script or contain any Drive URLs. A compromised third-party script on the main page could still interfere with the offer button behavior, so keep dependencies intentional and avoid adding secrets client-side.

## Run the static site locally (without the download backend)

For quick visual changes to the static storefront/shelf, you can still serve the repo with any static server:

```bash
python3 -m http.server 8000
```

Then open <http://localhost:8000/>. In this mode `/api/*` endpoints do not exist, so the AdBlueMedia → Request Book Page flow will not work. Use `npx vercel dev` for the full flow.

To view the 3D shelf on its own: <http://localhost:8000/slides/index.html>.

## External services & identifiers

The Main Page still references these third-party services (public client-side values, not server secrets):

- AdBlueMedia / CPALead sponsor-gate script (`https://d19k1sh57v5k0g.cloudfront.net/2e52022.js`) and public site config in the `<head>` of `index.html`.
- Remote cover images hosted on `i.postimg.cc` and `i.ibb.co`, Google Fonts, and cdnjs.
- The server functions use no external services or databases. Google Drive is contacted only by the browser, after authorization, via the returned public download URL.

No `.env` files or private API keys are present in the repository; only `.env.example` with placeholders is committed.

## Scripts and data provenance

- `slides/out/manifest.json`, `books.csv`, and `embed.json` are generated metadata/embedded-cover data (manifest notes `generated_by: tools/build_covers.py`, which is not included here). The duplicate `slides/out/covers` and `slides/out/thumbs` copies were removed; `slides/covers` and `slides/thumbs` remain the single source of cover/thumbnail images.
- The PDF/EPUB distribution rights of the listed books are unspecified; do not add licensing claims without verification.

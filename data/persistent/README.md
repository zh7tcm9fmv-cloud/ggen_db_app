# Banner votes — Railway setup (shutdown sync + IP lock)

## Railway variables

| Variable | Value |
|----------|--------|
| `GGEN_BANNER_VOTES_SYNC_MODE` | `shutdown` |
| `GGEN_BANNER_VOTES_GITHUB_TOKEN` | PAT with **Contents: read and write** |
| `GGEN_BANNER_VOTES_GITHUB_BRANCH` | `banner-votes-data` (not `main`) |
| `GGEN_BANNER_VOTES_GITHUB_REPO` | `zh7tcm9fmv-cloud/ggen_db_app` (optional) |
| `GGEN_VOTE_IP_SALT` | Fixed random string — **set once, never change** |

Optional: `GGEN_BANNER_VOTES_PUSH_DEBOUNCE_SEC=45` (GitHub save delay after each vote; default 45s).

**Source settings:** deploy branch = **`main` only** (so vote snapshots do not retrigger deploy loops).

Logs after deploy:

```
sync_mode=shutdown
github_branch=banner-votes-data
```

## IP vote lock (active)

- One ballot per **public IP** per banner pool (not per browser / private window).
- Server reads `CF-Connecting-IP`, `X-Real-IP`, `X-Forwarded-For` (Railway).
- IP is stored as a hash (`ip_…`), not plain text.
- `client_id` / `localStorage` is **not** used for voting anymore.
- Same Wi‑Fi = same ballot (households share one IP).

## Your git workflow

```powershell
git add .
git commit -m "your update"
git push origin main
```

If push is rejected: `git pull origin main --no-edit` then push again.

## Votes on deploy

1. Users vote on the live container (ballot keyed by hashed IP: `ip_…`).
2. **~45s after a vote**, ballots auto-save to GitHub branch `banner-votes-data` (debounced).
3. You push code to `main` → Railway redeploys.
4. Old container SIGTERM → final snapshot to `banner-votes-data` (backup).
5. New container deep-merges ballots from GitHub + bundled snapshot — your IP ballot should still be there.

If you can vote again after deploy, check Railway logs for:
- `banner_pool_votes: created GitHub branch banner-votes-data` (first boot only)
- `banner_pool_votes: GitHub snapshot (debounced, …)` after voting (~45s wait)
- `banner_pool_votes: GitHub snapshot (signal:15, …)` on deploy shutdown
- `banner_pool_votes: GitHub push failed` or `branch missing and could not be created`
- `GGEN_BANNER_VOTES_SYNC_MODE=off` (sync disabled)
- missing `GGEN_BANNER_VOTES_GITHUB_TOKEN`

Confirm the branch exists: `https://github.com/zh7tcm9fmv-cloud/ggen_db_app/tree/banner-votes-data`
The app now auto-creates that branch on first boot if the token has **Contents + Metadata (ref)** write access.

**Do not** set `GGEN_BANNER_VOTES_SYNC_MODE=off` unless you accept vote resets on deploy.

---

## SP Investment community votes (same GitHub backup)

Investment Priority (`/ig`) community up/down votes use the **same Railway token + `banner-votes-data` branch** as banner votes. They write a separate file:

| Variable | Notes |
|----------|--------|
| `GGEN_BANNER_VOTES_GITHUB_TOKEN` | Same PAT — SPI reuses it (no extra token needed) |
| `GGEN_SPI_VOTES_SYNC_MODE` | Optional; defaults to banner sync mode (`shutdown`) |
| `GGEN_SPI_VOTES_GITHUB_PATH` | Optional; default `data/published/sp_investment_votes.json` |
| `GGEN_SPI_VOTES_WIPE` | Set to `1` only for a deliberate full reset — **never bump schema version to wipe** |

Bundled seed (committed on `main`): `data/published/sp_investment_votes.json`  
Live runtime file: volume / `data/persistent/sp_investment_votes.json` (gitignored)

On boot, Railway merges: local disk + GitHub snapshot + bundled seed. After votes, SPI snapshots to `banner-votes-data` (~45s debounce) and again on SIGTERM — same pattern as banner votes.

Confirm file on the votes branch: `https://github.com/zh7tcm9fmv-cloud/ggen_db_app/blob/banner-votes-data/data/published/sp_investment_votes.json`

---

## Sales Rank Tracking (`/tracking`) — same GitHub backup

Apple / Game-i country rank samples for the trail chart reuse the **same** `GGEN_BANNER_VOTES_GITHUB_TOKEN` + `banner-votes-data` branch. No Railway volume.

| Variable | Notes |
|----------|--------|
| `GGEN_BANNER_VOTES_GITHUB_TOKEN` | Same PAT as banner/SPI votes |
| `GGEN_SALES_RANK_SYNC_MODE` | Optional; default `shutdown` when the votes token is set (`off` disables) |
| `GGEN_SALES_RANK_GITHUB_PATH` | Optional; default `data/published/sales_rank_tracking.json` |

Local working cache: `data/persistent/sales_rank_tracking.json` (ephemeral on Railway).  
Bundled seed (committed on `main`, boot merge): `data/published/sales_rank_tracking.json`  
Durable ring on votes branch: same path under `banner-votes-data`.

Boot merges: local disk + bundled seed + GitHub snapshot. After each sample, debounced push (~45s); SIGTERM flushes again.

Confirm: `https://github.com/zh7tcm9fmv-cloud/ggen_db_app/blob/banner-votes-data/data/published/sales_rank_tracking.json`

---

## Collections census + share codes (no Railway volume)

Anonymous census and short share codes use the **same GitHub backup** as banner / SPI votes (`banner-votes-data` branch + `GGEN_BANNER_VOTES_GITHUB_TOKEN`). No Railway volume required. The client upserts on **Submit / update census**, and also quietly after **Save image**, **Share on X**, or **Generate share code** (when a display name is set).

| File on votes branch | Role |
|----------------------|------|
| `data/published/collections_census_v1.json` | Possession snapshots (upsert by browser `client_key`) |
| `data/published/collections_share_v1.json` | Short share codes |

Also appends full census rows to local `data/persistent/collections_census.jsonl` (feedback-style log; ephemeral on Railway).

| Variable | Notes |
|----------|--------|
| `GGEN_BANNER_VOTES_GITHUB_TOKEN` | Same PAT as banner/SPI votes |
| `GGEN_COLLECTIONS_SYNC_MODE` | Optional; defaults to banner sync mode (`shutdown`) |

**Player collection depth** chart = unique **Possession %** (owned ÷ catalog), same as the HUD gauge — Units and Supporters are separate (tab switch).

---

## Domination community teams (no Railway volume)

Named Domination posts (`/domination`) store a credit name and a cropped **Used Formation** panel. Base Domination posts use one screenshot. HQ Battle posts require five screenshots: Squad 1, Squad 2, Supporters, and both Reserve pages. The browser accepts a screenshot upload or a pasted image, crops the stage panel, and uploads only that crop. One HQ Battle submission counts as one post. Older structured formation cards still render. Same GitHub backup as banner / SPI votes (`banner-votes-data` + `GGEN_BANNER_VOTES_GITHUB_TOKEN`). Production browsers load panel images from jsDelivr on that branch. Railway only redirects; it does not serve the image bytes.

| File on votes branch | Role |
|----------------------|------|
| `data/published/domination_teams_v1.json` | Community team cards |
| `data/published/domination_panels/{id}.webp` | Cropped Used Formation panels. HQ Battle posts also store `{id}1.webp` through `{id}5.webp`. |

Local working cache: `data/persistent/domination_teams_v1.json` and `data/persistent/domination_panels/` (ephemeral on Railway). Bundled seed: `data/published/domination_teams_v1.json`.

| Variable | Notes |
|----------|--------|
| `GGEN_BANNER_VOTES_GITHUB_TOKEN` | Same PAT as banner/SPI votes |
| `GGEN_DOMINATION_TEAMS_SYNC_MODE` | Optional; defaults to banner sync mode (`shutdown`) |
| `GGEN_DOMINATION_TEAMS_GITHUB_PATH` | Optional; default `data/published/domination_teams_v1.json` |
| `GGEN_DOMINATION_ADMIN_SECRET` | Admin password for removing a bad post. If unset, the Ko-fi admin password (`GGEN_KOFI_NOTICE_SECRET`) is accepted. |
| `GGEN_DOMINATION_NAME_LOCK` | Optional. Default off: any credit name can post, and the first owner claim is still saved. Set `1` to refuse a claimed name from another browser and IP. |

Bookmark **`/admin/domination`** and unlock there. The public stage page does not show the admin form. After unlock, **Remove** appears on that browser session only. Removal deletes the board row and the GitHub panel file. Production image views stay on jsDelivr; Railway does not send the WebP bytes.

Each stage post shows how many screenshots that credit name has on the same difficulty, and the number links to `/domination?author=` for every stage that name posted. A visitor can like a posted screenshot once per IP. The posting IP cannot like its own screenshot. Each shared screenshot keeps its own like count. Stage posts and a name’s screenshots are listed with the most likes first. When likes are equal, a stage keeps the newer post first, and a name’s page keeps the earlier stage first. Likes stay in the same GitHub Domination snapshot. Name posting is open by default. The first post of a name still saves a claim, and that browser keeps an author token. A later post from another browser or IP is accepted and does not take over the claim. Set `GGEN_DOMINATION_NAME_LOCK=1` to reserve a claimed name again: the browser token, or the same IP as an earlier owner post, can continue that name. Older posts made before the claim existed can still be claimed by the first matching follow-up. A new upload also returns a delete token kept in that browser. A screenshot can be deleted by that uploader token, by the browser that holds the author token for that credit name, by the same IP recorded on that name, or by an unlocked admin. The credit name alone cannot delete it. Older posts with no recorded IP can be claimed by posting again with the same name, same as the earlier name rule. That upload returns the author token, and Delete then appears for the earlier posts too. The same uploader checks can add or change the note on a post after it is published. The note stays at 240 characters. The credit name alone cannot change it. Delete shows progress on the button, and the stage waits for the ownership check before drawing the posts so the Delete tap is not lost on a redraw.

Upload guard: Base Domination pages show the full Sortie screen first, then the full Used Formation stage screenshot. The Sortie screen is the recommended upload because it shows the units, pilots, supporter, and Boost together. HQ Battle pages show the five full Used Formation screenshots. The browser crops each shot. A Sortie crop that cuts off a unit or the supporter is rejected. The server rejects a single crop over 1MB, stores a WebP under 280KB, keeps at most 40 posts per stage, and allows 24 posts per IP per day. An HQ Battle post is one of those daily posts.

Path resolution matches SPI: volume path only if `GGEN_PERSISTENT_DIR` or `RAILWAY_VOLUME_MOUNT_PATH` is set; else `data/persistent/…`.

---

## Site feedback (no Railway volume)

The in-site feedback form posts to `/api/feedback`. Without a Railway volume, local file storage is ephemeral (lost on redeploy). Forward submissions to Google Sheets instead:

| Variable | Value |
|----------|--------|
| `GGEN_FEEDBACK_SHEETS_URL` | Web app URL from Apps Script deployment |
| `GGEN_FEEDBACK_SHEETS_SECRET` | Same random string as Script property `SECRET` |

Setup script: `scripts/feedback_google_sheets_webapp.gs`

1. New Google Sheet → Extensions → Apps Script → paste script → Save.
2. Script properties → `SECRET` = long random string.
3. Deploy → Web app → Execute as **Me**, access **Anyone** → copy URL.
4. Add both Railway variables above.

**Column layout (2025 form):** Q8 “Tool usage” is two ratings — `Q8 Damage Simulator usage` and `Q8 Team Builder usage` (1–5 each). Older sheets with a single “Tool usage” column should be reset before testing (see below).

**Redeploy after script edits:** Apps Script → Deploy → Manage deployments → Edit → **New version** → Deploy (URL unchanged).

**Wipe the sheet while testing**

| Method | Steps |
|--------|--------|
| **Apps Script (recommended)** | Extensions → Apps Script → choose `wipeFeedbackSheetForTesting` → Run → allow access once → sheet cleared with fresh headers. |
| **Manual in Sheets** | Select all data rows (not only cells) → Delete rows. Delete row 1 too so the tab is **completely empty** — the next submission writes the new header row automatically. |
| **New tab** | Insert a new sheet tab, delete the old tab, rename the new one — point Apps Script at it if needed (script uses the active sheet). |

Logs after deploy should show `site_feedback: sheets=on`. Submissions appear as new rows in the sheet (same idea as Google Form responses, but the on-site form stays unchanged).

Local dev still writes to `data/persistent/site_feedback.jsonl` when Sheets is not configured.

---

## Ko-fi header notice (admin toggle)

Visitors see a red flare on **Support on Ko-fi** only when you turn it on from the admin page.

| Variable | Value |
|----------|--------|
| `GGEN_KOFI_NOTICE_SECRET` | Long random string (admin password) |

1. Add the variable on Railway and redeploy.
2. Open **`/admin/kofi-notice`** (bookmark it).
3. Enter the secret → **Show notice** when you want the flare live → **Hide notice** when done.

State is stored in `data/persistent/kofi_notice.json` (or your Railway volume). Without a volume it resets on redeploy.

Optional API (same secret as Bearer token):

```bash
curl -X POST https://ggendb.up.railway.app/api/kofi/notice/set \
  -H "Authorization: Bearer YOUR_SECRET" \
  -H "Content-Type: application/json" \
  -d "{\"enabled\":true}"
```

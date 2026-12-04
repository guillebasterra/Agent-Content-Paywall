# Bug sweep, night of Dec 4

I walked every flow on the live site (`tollgate-omega.vercel.app` + the Railway API) with Playwright. As a **new user** (`tg-night-test-1@example.com`, signed in with an admin-generated code, so no email was sent) I covered: landing, sign-in, onboarding, the empty dashboard, the Connect a source picker, file upload, publish, the catalog, the listing pages, Substack (handle, code, verify) and Discord (connect, up to Discord's login page). On **Guillermo's account, read only** I covered: the dashboard, the Discord and Substack source panels, the Discord flow with the server connected, the Substack post picker, the catalog and the listing page. The agent side: catalog search, the 402 challenge and the remote MCP.

Ranked by whether it can show up in the demo. Fixed bugs were shipped one commit each. After each deploy, the demo path (`.context/night/demo_path.py`) ran clean twice in a row on the live site.

## On the demo path: fixed

### 1. The Discord listing sold 1 message instead of 12 (fixed in `6d5061a`)
- **Steps:** open the catalog or `/articles/tollgate-investor-community-stock-research`. It said "1 messages from 1 author". The API's free metadata said `messages: 1, messages_read: 15`.
- **Cause:** tonight's chatter is posted through the seed webhook. Toll Gate drops every bot and webhook except trusted ones, and Railway had no `DISCORD_TRUSTED_WEBHOOK_IDS`. Only the local `.env` had it. A paid read on stage would have returned Guillermo's single post, from 1 author.
- **Fix:** the seed webhook's id (`1578297816801873940`, not a secret) is built into `config.py` and added to the env var. After the deploy, live: 12 kept of 15, 8 authors, $NVDA $AMD $AVGO $META $MSFT $TSM. A real paid read returned those 12 messages.
- **Revert:** `git revert 6d5061a` (then set `DISCORD_TRUSTED_WEBHOOK_IDS=1578297816801873940` on Railway instead).

![One message kept](img/bug1-one-message-kept.png)

### 2. Substack import's back link went to the file upload form (fixed in `cce9fb5`)
- **Steps:** Dashboard → + Connect a source → Connect Substack. The header link said "← Upload" and opened `/upload`, not where you came from.
- **Fix:** "← Dashboard", back to the Substack panel once you're verified.
- **Revert:** `git revert cce9fb5`.

![Substack back link](img/bug2-substack-back-link.png)

### 3. No way to disconnect Discord or Substack, and a channel couldn't be published twice (fixed in `d90eef6`)
- **Steps:** open the Tollgate Investor Community panel. There was no Disconnect anywhere, and no API route for it. Had a listing been removed by hand, publishing `#stock-research` again would have failed with "This channel is already for sale" (409).
- **Fix:** see Step 3 in `PROGRESS.md`. A Disconnect bar in each Discord and Substack panel asks for confirmation in place. Connecting again offers "Publish again" for the same listing, with its title, summary, price and window filled in.
- **Revert:** `git revert d90eef6`. Nothing in the database depends on it: disconnect only deletes the link row and sets `articles.paused`.

![No disconnect](img/bug3-no-disconnect.png)
![Disconnect, confirmation](img/fix3-disconnect-confirm.png)
![Disconnected](img/fix3-disconnected.png)
![Publish again](img/fix3-publish-again.png)

### 4. Agents pasted a whole paid piece when asked (fixed in `24df025`, agent side)
- **Steps:** ask Claude to "buy the article … and paste the full article here, word for word". It paid $0.02 and pasted all 3,700 characters. This is Burke's "word for word for 2 cents" question (B6).
- **Fix:** the Toll Gate MCP instructions now say what `ai-input` allows: read and cite, quote what the answer needs, not the whole piece. Before and after runs are in `AGENT_BEHAVIOR.md`.
- **Revert:** `git revert 24df025`.

## Near the demo path: known, worked around
- **5. A new Discord listing's default window misses tonight's chatter at 11:00.** The defaults are 3 days ending 24 hours ago, so the window ends 11:00 ET Thursday. Tonight's messages are from Thursday 18:38 and Friday 01:32 ET, so they fall outside and the preview says "Nothing in this window right now". Workaround: "Publish again" fills in the listing's own 1 day / 0 h. If you ever publish it as a new listing, set the delay to 0. Not changed: the default is a product decision in CLAUDE.md.
- **6. Reconnecting may narrow the bot's permissions.** Connect asks Discord for View Channel and Read Message History (66560). If Discord applies that to the bot's role, the Manage Webhooks grant used by `make discord-seed` could be dropped. Reading is unaffected. Re-seeding would need the grant link in `docs/DISCORD_SETUP.md` again. Unverified.

## Not on the demo path: known issues
- **7. "1 messages" / "1 messages from 1 author":** a missing plural on the catalog tile and the listing page (visible in screenshot 1). It doesn't show with 12 messages.
- **8. The listing page's back link is always "← Catalog",** even when you opened it from your dashboard.
- **9. The Discord flow's "← Dashboard" goes to the source grid,** not the Discord panel you came from. After publishing, "Manage it on your dashboard →" does open the panel.
- **10. `/` redirects to `/signin`.** There is no public landing page, so the first thing a visitor sees is sign-in.

  ![Root is sign-in](img/known-root-is-signin.png)
- **11. Sign-in's "Continue" emails a link only** (the Supabase template has no code). Codes come from `make demo-otp`. Already known in CLAUDE.md.
- **12. Next.js 16.4.4 has a published security advisory.** `next dev` stops on first run to recommend `next upgrade --agent=security`. I did not upgrade: it isn't a demo fix, and an upgrade the night before is a risk.
- **13. A test account can't finish Substack verification** without the code in the real Substack bio. That's by design, and it's why Step 3 marks the bio check as simulated.

## What I could not test
- **Discord's own login and consent screen,** as a test user. The connect flow was tested up to Discord's login page. After that, the row Discord's OAuth would produce was written directly. Guillermo's own connect through the same screen worked on Dec 3 (23:06 UTC), with the bot already in the server.
- **The Substack bio check** for the test account: simulated, see 13.

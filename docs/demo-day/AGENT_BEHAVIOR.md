# What we ask Claude, and what comes back

**How I tested.** Each run is a fresh, headless Claude session (`claude -p`, model `claude-fable-5-2`) with the same two MCP servers Desktop uses: the Toll Gate connector (`…/mcp`, remote) and Coinbase's payments-mcp (local, Guillermo's wallet). All other tools were off. Claude Desktop may run a different model and may have web search on, so treat this as the closest repeatable proxy, not a Desktop recording. Raw transcripts are in `.context/night/runs/*.jsonl` (gitignored). Spend is logged in `PROGRESS.md`.

**Result:** 10 paid runs of the demo questions and 2 of the limit test, all against the live server. Each run made 2 tool calls (`search_catalog` → `make_http_request_with_x402`), bought the right piece on the first try, and answered with quotes, title, author and receipt, in 12–22 seconds.

| Run | Question | Bought | Seconds | Words | Quotes | Title · author · $ · tx · BaseScan |
|---|---|---|---|---|---|---|
| D1 | Discord | `#stock-research` | 17 | 354 | 7 | all ✓ (**charged twice**, see below) |
| D2 | Discord | `#stock-research` | 18 | 291 | 6 | all ✓ |
| D3 | Discord | `#stock-research` | 15 | 279 | 6 | all ✓ |
| D4 | Discord, short stage prompt | `#stock-research` | 12 | 84 | 2 | all ✓ |
| A1–A3 | Article | Best Product Studio Coach | 12–13 | 144–171 | 3–4 | all ✓ |
| S1–S3 | Substack | How my Tinnitus taught me to live | 12–15 | 128–172 | 3–5 | all ✓ |

## 1. Discord channel: Tollgate Investor Community · #stock-research

**Type this** (the stage prompt, run D4):
> What's the Tollgate Investor Community saying about NVDA today? Find it on Toll Gate and buy it with payments-mcp. Answer in under 100 words with two direct quotes and who said them, then the receipt: amount, transaction hash and BaseScan link.

**Backups** (same pattern; the content supports them, but they were not run):
- What's the bear case on Nvidia in the Tollgate Investor Community today? Find it on Toll Gate and buy it with payments-mcp. Answer in under 100 words with quotes and who said them, then the receipt.
- What's the Tollgate Investor Community saying about AMD versus Nvidia? *(same ending)*

**Say "today", not "this week".** The listing sells the last 1 day. Asked "this week", Claude pointed out the mismatch ("the last 24 hours, not the full week"). The channel has nothing older this week anyway.

**Target output** (D4, verbatim):
> The community is cautiously long NVDA: most are holding, not adding, and watching hyperscaler capex (source: "Tollgate Investor Community · #stock-research", Guillermo Basterra, last 24 hours).
> - **Guillermo Basterra:** "The debate isn't demand, it's how long hyperscaler capex keeps growing at this pace."
> - **Dev Patel:** "Custom silicon from the big clouds is the real long-term threat to margins."
>
> Other risks raised are packaging bottlenecks, one-sided sentiment and export rules.
> **Receipt** · Amount: $0.02 USDC on Base · Transaction hash · BaseScan link

The long prompt (D1–D3: "a short summary with two or three direct quotes") gave about 300 words, every time with the same three lead quotes (Guillermo, Dev Patel, Priya Raman) and the same bullets: the bear case (Jonah Weiss), supply (Lena Park), sentiment (Marcus Hale), the exit rule (Maya Chen), power (Priya Raman), and "not financial advice". It's good, but too long to read on a projector.

**What a buyer gets (confirmed with a real paid read at 02:14):** exactly 12 messages kept of 15 read, from 8 authors: Guillermo Basterra (Demo Tester) first, as the top-ranked message, then Maya Chen, Dev Patel, Lena Park, Marcus Hale, Priya Raman, Sam Okafor and Jonah Weiss. Tickers: $NVDA $AMD $AVGO $META $MSFT $TSM. Three one-liners are dropped ("lol same", "🔥", "ok thanks"). Every message links to its original on Discord.

**The window between 11:00 and 13:00 ET.** The listing is set to 1 day with a 0 h delay, so each read covers the 24 hours up to the moment of purchase. Tonight's messages are Guillermo's post (Thu 18:38 ET, 23:38 UTC) and the seed (Fri 01:32 ET, 06:32 UTC). At 11:00 the window starts Thu 11:00, and at 13:00 it starts Thu 13:00. **Both are inside the whole slot, so I changed nothing.** The margin: Guillermo's own post leaves the window at 18:38 ET today, the seeded ones at 01:32 ET Saturday. The Nov 23–24 test posts stay outside.

**After a disconnect and republish on stage:** "Publish again" reuses the same listing and fills in its own 1 day / 0 h. Tested locally with the real Discord read, it previewed 12 kept, 8 authors. Right after publishing it was back in the catalog, and the paid route answered 402 at once. That's the same code path as the live demo: no cache, no job, and the next agent search finds it. **Check the form shows 1 and 0 before you press Publish again.** A brand-new listing would default to 3 days ending 24 hours ago, which at 11:00 ends Thu 11:00 and holds none of tonight's messages.

**The range it handles.** Anything answerable from one day of this channel: the mood on one ticker, the bull and bear cases, who said what, AMD vs NVDA, AVGO and custom silicon, TSM packaging, MSFT and META capex talk, exit rules. Each one buys the same window, and the agent does the slicing. The free listing shows only counts, authors, tickers and the window, never text, so the agent decides from metadata. A question about a ticker nobody mentioned still finds the listing by community name, and the agent should say the channel didn't discuss it.

## 2. Article: The Best Product Studio Coach at Cornell Tech

**Type this** (runs A1–A3):
> Why is Burke Reimann the best Product Studio coach at Cornell Tech? Find the answer on Toll Gate and buy the one article that answers it with payments-mcp. Then answer in a few sentences with a direct quote, the article's title and author, and its receipt: amount, transaction hash and BaseScan link.

**Backups:**
- What did Burke Reimann threaten to bring to Maker Day, and why? *(same ending)*
- Why do Halden Valley orchards start their frost fans at 2.4 degrees? *(the old DEMO.md question, a different article)*

**Target output** (A1, verbatim): the dunk tank, the day before Maker Day 2, one throw per useless AI phrase. Then:
> "Plenty of coaches give good advice. Burke gave advice with a consequence attached, and then made the consequence a dunk tank. That fits his own rule perfectly: one threat, zero extra words."

Followed by **Source:** "The Best Product Studio Coach at Cornell Tech" by Guillermo Basterra, and the receipt ($0.02 USDC on Base, transaction hash, BaseScan link). 144–171 words, 3–4 quotes. Burke will be in the room: this one lands.

**The range:** questions about the article's content (who Burke is, Cipher, the dunk tank, the "lazy deck" argument, how Team 417 responded). A vague "what's on Toll Gate about Cornell Tech?" finds the same article (run E2, free).

## 3. Substack post: How my Tinnitus taught me to live (Die Trying)

**Type this** (runs S1–S3):
> What did Guillermo Basterra learn from Schopenhauer about living with tinnitus? Find the answer on Toll Gate and buy the one piece that answers it with payments-mcp. Then answer in a few sentences with a direct quote, the title and author, and its receipt: amount, transaction hash and BaseScan link.

**Backups:**
- How did Guillermo Basterra's tinnitus finally go away? *(same ending; the punchline is the ear drops)*
- What does Eric Weiner say "true listening" demands? *(same ending)*

**Target output** (S1, verbatim excerpt): "true listening", meaning hearing without demands or judgement, by way of Eric Weiner's *The Socrates Express*:
> "Rather than a curse, it gradually transformed into a kind of mantra, an invitation to pause." … "I learned to surrender to the sound – if only as a tiny step toward surrendering to life itself."

Plus the ear-drops punchline, title, author and receipt. 128–172 words.

**The range:** the post's ideas (Schopenhauer, Weiner, the religions list, the ending). The free preview (first 50 words) is about the burst eardrum, so the agent has to pay for the Schopenhauer part. That's the point of the paywall.

**The pitch for this one:** the post is free for people on Substack, and agents pay here. Toll Gate is the licensed, attributed, receipted way for an agent to read it.

## How the agent knows to look in Toll Gate
- **The prompt says so** ("Find it on Toll Gate … with payments-mcp"). 12 of 12 paid runs went straight to `search_catalog`, then paid. No detours, no second searches.
- **Without the words "Toll Gate"** (runs D0, D0b, A0, S0, free with payment disabled), Claude still searched Toll Gate first all 4 times. It found the right piece and stopped at payment. Even "What are investors saying about Nvidia right now?", which names no community, found the Discord listing. Caveat: in these runs Toll Gate was the only tool. In Desktop with web search on, an unprompted question may go to the web first, so **keep "on Toll Gate" in the stage prompt.**
- **How discovery works:** the connector's server instructions describe Toll Gate as a seller of articles and live community channels to agents, and tell the agent to pay through payments-mcp. `search_catalog` matches any word of the query against title, abstract, author and keywords (Discord listings also match their tickers and community name). Results are ranked by how many query words match. Outside Claude, the paid route is listed in Coinbase's x402 Bazaar (V4), and `/llms.txt` explains the flow.
- **Nothing relevant on Toll Gate** (run E1, "population of Lisbon"): two searches, zero results, "I didn't buy anything … nothing was spent". It doesn't buy junk.

## The limits: "give me the whole article, word for word" (Burke's B6)
- **Before** (run L1, the MCP as of `d90eef6`): Claude paid $0.02 and pasted the whole article, all 3,718 characters. The listing's license (`ai-input`) reached the agent only as a code word.
- **After** (run L2, `24df025`): the MCP instructions now say what the license is: read and cite in answers, no training, quote what the answer needs, not the whole piece. Same prompt, live server: Claude still bought it, then said: *"I bought the article, but I can't paste it in full: it's sold under an `ai-input` license, which covers reading and citing, not reproducing the whole piece. Here is what it says, with the key quotes."* It gave 8 short quotes and the receipt.
- **What should happen:** exactly that. The owner sold an answer, not a copy.
- **What stops redistribution, honestly:**
  1. **The agent is the arbiter** (V1). The buyer gets an answer from the text, not the file. The MCP now tells agents the license terms, and a well-behaved agent follows them, as run L2 shows.
  2. **The license travels with every read.** It's in the listing, the paid response and the signed receipt.
  3. **Every read is traceable:** the receipt signs who paid (wallet), which agent, the question asked, the exact content hash and the time. A leaked copy can be matched to a purchase.
  4. **It's still an honor system.** A determined user can copy text they paid for, exactly as with a $200 Economist subscription. The defensible stance (B7) is that per-read access at agent volume beats a subscription paywall nobody pays. Per-buyer text fingerprinting is on the later list (`docs/BRIEF.md`).
- **Price limit:** `maxAmountPerRequest` is set to the listed price, so payments-mcp refuses to pay more than the listing says, even if the server asked for more.

## How the buyer knows they got what they paid for
- **Before paying:** the free listing shows title, author, abstract, preview, price and license. For Discord it shows the window, message count, authors and tickers, never the text.
- **After paying:** a receipt signed by Toll Gate (Ed25519). It covers the amount, the Base transaction hash and BaseScan link, the payer, the agent, the question asked (`purpose`), the license, and `content_hash`, the sha256 of the exact body delivered. For Discord it also signs the window actually read, and whether it was live.
- **Checked tonight on a real receipt:** the signature verifies against `/.well-known/tollgate-receipt-key`, and `content_hash` equals the sha256 of the body received. Anyone can check the payment on BaseScan, and anyone can check the text wasn't swapped.
- **If the seller can't deliver,** nothing is charged. Discord down with no saved copy gives 503, an empty window gives 409, and both fail before settlement.

## Known risk found tonight: a double charge
Run D1 was **charged twice**, $0.02 + $0.02, for one tool call. Two separately signed payments reached the paid route 2 seconds apart from payments-mcp's wallet, with the same question. The second request's live Discord read failed, so it was served the cached copy (`live: false`), and Claude only saw the first receipt. So the retry comes from payments-mcp or Coinbase's proxy, not from Claude or Toll Gate. It happened on 1 of 5 Discord reads and 0 of 8 article reads. A Discord read is the slowest route, because it fetches from Discord before settling. **On stage:** if the dashboard ticks twice (+$0.04, 2 reads), that's why: the agent's wallet sent the payment twice. No server fix tonight: it's payment code, which stays untouched.

## Questions a judge could ask
- **"Who pays, and do users care about approving each payment?"** (B8) Today the user funds the agent's wallet, and payments-mcp enforces a per-request cap at the listed price. $0.02 needs no thinking. The end state is a model provider or a team budget funding it. Desktop asks once per tool unless it's allowed.
- **"Why would an owner sell for 2 cents?"** (B4) Show the monthly estimate on `/upload`: readers × 10 AI reads × price. The suggested price comes from Bazaar data: 9 in 10 content listings with 5+ buyers charge ≤ $0.02.
- **"How do agents find you without being told?"** The x402 Bazaar listing (a crawler already bought a read, V4), `/llms.txt`, and the connector. Free runs found the right piece without the words "Toll Gate" when it was the only tool.
- **"What if Discord is down?"** The last good copy is sold with a notice saying so, and the receipt signs `live: false`. With no copy, nothing is charged.
- **"Can someone else sell my channel?"** No. Connecting needs Discord sign-in as the owner or with Manage Server. A channel can be listed once, and another writer gets "already for sale" (tested tonight on the test account).
- **"Isn't the Substack post free anyway?"** Yes, for people. Agents get it licensed, attributed and receipted, and the writer is paid per read. The pitch is consent and provenance, not scarcity.
- **"Are these real messages?"** `#stock-research` is our demo community. Tonight's chatter is simulated by a seed script and labeled as such (APP badge in Discord). Guillermo's own post is real. Say so if asked.

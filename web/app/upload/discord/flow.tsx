"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { DiscordIcon } from "@/components/brand-icons";
import { type PriceCheck, PriceCheckLine, priceInputClass } from "@/components/price-check";
import { API_URL, type DiscordMeta, count, errorMessage, windowRange, windowRule } from "@/lib/api";
import { writerFetch } from "@/lib/api-client";

type Server = { guild_id: string; guild_name: string; access: "owner" | "manage_server"; discord_username: string };

type Status = {
  available: boolean;
  servers: Server[];
  defaults: { window_days: number; delay_hours: number; max_days: number; max_delay_hours: number };
};

/** Your own listing of a channel, paused because the server was disconnected: publishing it again relists it. */
type Relist = { article_id: string; title: string; summary: string; price_usd: string; window_days: number; delay_hours: number };

type Channel = { id: string; name: string; category: string | null; article_id: string | null; relist: Relist | null };

type Preview = DiscordMeta & { title: string; truncated: boolean; body: string };

const PRICE = /^\d+(\.\d{1,6})?$/;
const ACCESS = { owner: "you own it", manage_server: "you have Manage Server" };

export default function DiscordListing() {
  const wanted = useSearchParams().get("server");
  const [status, setStatus] = useState<Status | null>(null);
  const [guildId, setGuildId] = useState<string | null>(null);
  const [channels, setChannels] = useState<Channel[] | null>(null);
  const [channelId, setChannelId] = useState<string | null>(null);
  const [days, setDays] = useState("3");
  const [delay, setDelay] = useState("24");
  const [preview, setPreview] = useState<Preview | null>(null);
  const [previewing, setPreviewing] = useState(false);
  const [title, setTitle] = useState("");
  const [summary, setSummary] = useState("");
  const [price, setPrice] = useState("0.02");
  const [priceCheck, setPriceCheck] = useState<PriceCheck | null>(null);
  const [rights, setRights] = useState(false);
  const [published, setPublished] = useState<{ id: string; title: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const call = useCallback(async (path: string, init?: RequestInit) => {
    setError("");
    try {
      const response = await writerFetch(path, init);
      if (!response.ok) {
        setError(await errorMessage(response));
        return null;
      }
      return await response.json();
    } catch {
      setError("The backend can't be reached right now.");
      return null;
    }
  }, []);

  useEffect(() => {
    call("/me/discord").then((data: Status | null) => {
      if (!data) return;
      setStatus(data);
      setDays(String(data.defaults.window_days));
      setDelay(String(data.defaults.delay_hours));
      const pick = data.servers.find((s) => s.guild_id === wanted) ?? data.servers[0];
      if (pick) setGuildId(pick.guild_id);
    });
  }, [call, wanted]);

  useEffect(() => {
    if (!guildId) return;
    setChannels(null);
    setChannelId(null);
    call(`/me/discord/servers/${guildId}/channels`).then((data) => {
      if (!data) return;
      setChannels(data.channels);
      // Back after a reconnect: open the one channel you had listed, ready to publish again.
      const paused = (data.channels as Channel[]).filter((c) => c.relist);
      if (paused.length === 1) chooseChannel(paused[0].id, data.channels);
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [guildId, call]);

  const daysNumber = Number(days);
  const delayNumber = Number(delay);
  const max = status?.defaults ?? { max_days: 14, max_delay_hours: 168 };
  const windowOk =
    Number.isInteger(daysNumber) && daysNumber >= 1 && daysNumber <= max.max_days &&
    delay.trim() !== "" && Number.isInteger(delayNumber) && delayNumber >= 0 && delayNumber <= max.max_delay_hours;

  // What an agent would get right now, read from Discord by the API. Re-read when the window changes.
  useEffect(() => {
    if (!guildId || !channelId || !windowOk) return;
    let stale = false;
    const timer = setTimeout(async () => {
      setPreviewing(true);
      const data: Preview | null = await call("/me/discord/preview", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ guild_id: guildId, channel_id: channelId, window_days: daysNumber, delay_hours: delayNumber }),
      });
      if (stale) return;
      setPreviewing(false);
      if (data) {
        setPreview(data);
        setTitle((current) => current || data.title);
      }
    }, 400);
    return () => {
      stale = true;
      clearTimeout(timer);
    };
  }, [guildId, channelId, daysNumber, delayNumber, windowOk, call]);

  // The live verdict on the price, from the same estimate the upload page uses.
  useEffect(() => {
    if (!PRICE.test(price.trim()) || Number(price) <= 0) {
      setPriceCheck(null);
      return;
    }
    const controller = new AbortController();
    const timer = setTimeout(async () => {
      try {
        const response = await fetch(`${API_URL}/estimate?${new URLSearchParams({ price_usd: price.trim() })}`, {
          signal: controller.signal,
        });
        if (response.ok) setPriceCheck((await response.json()).price_check);
      } catch {
        // The verdict is advice only. Without it, publishing still works.
      }
    }, 250);
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [price]);

  async function connectDiscord() {
    setBusy(true);
    const data = await call("/me/discord/authorize", { method: "POST" });
    if (data) window.location.assign(data.url);
    else setBusy(false);
  }

  function chooseChannel(id: string, list: Channel[] | null = channels) {
    const again = list?.find((c) => c.id === id)?.relist;
    setChannelId(id);
    setPreview(null);
    setTitle(again?.title ?? "");
    setPublished(null);
    if (again) {
      // The listing's own settings, so publishing again sells the same window it did before.
      setSummary(again.summary);
      setPrice(again.price_usd);
      setDays(String(again.window_days));
      setDelay(String(again.delay_hours));
    }
  }

  async function publish() {
    if (!guildId || !channelId) return;
    setBusy(true);
    const data = await call("/me/discord/listings", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        guild_id: guildId, channel_id: channelId, title, summary, price_usd: price.trim(),
        window_days: daysNumber, delay_hours: delayNumber, confirm_rights: rights,
      }),
    });
    if (data) {
      setPublished({ id: data.id, title: data.title });
      setChannels((current) => current?.map((c) => (c.id === channelId ? { ...c, article_id: data.id, relist: null } : c)) ?? null);
    }
    setBusy(false);
  }

  const server = status?.servers.find((s) => s.guild_id === guildId);
  const channel = channels?.find((c) => c.id === channelId);
  const step = !status ? 0 : !server ? 1 : !channel ? 2 : published ? 5 : 4;
  const again = Boolean(channel?.relist);
  const canPublish = Boolean(preview && channel && (!channel.article_id || again) && title.trim() && summary.trim() && rights && windowOk && !busy);

  return (
    <div className="screen">
      <header className="header">
        <Link href="/dashboard" className="back">← Dashboard</Link>
        {step === 4 && (
          <button type="button" className="button" disabled={!canPublish} onClick={publish}>
            {busy ? "Publishing…" : again ? "Publish again" : "Publish"}
          </button>
        )}
      </header>

      <main className="page substack">
        <div className="substack-intro">
          <h1>Sell a Discord channel</h1>
          <p className="muted">
            Agents pay per read for your channel&apos;s latest messages, fetched from Discord at the moment they buy. Your
            members keep the live conversation; agents get it after a delay you choose.
          </p>
        </div>
        {error && <p className="error" role="alert">{error}</p>}

        <ol className="substack-steps">
          <li className={step === 1 ? "substack-step substack-step-on" : "substack-step"}>
            <h2 className="substack-step-title">1. Connect your server</h2>
            {status && !status.available && (
              <p className="muted small">
                Discord isn&apos;t set up on this Toll Gate server yet. It needs DISCORD_CLIENT_ID, DISCORD_CLIENT_SECRET and
                DISCORD_BOT_TOKEN in .env.
              </p>
            )}
            {status?.available && !server && (
              <div className="field-group">
                <p>
                  Sign in with Discord and pick your server. Discord adds Toll Gate&apos;s bot, which can only view channels
                  and read their history. You need to own the server or have Manage Server on it.
                </p>
                <div>
                  <button type="button" className="button button-brand button-discord" disabled={busy} onClick={connectDiscord}>
                    <DiscordIcon /> {busy ? "Opening Discord…" : "Connect Discord"}
                  </button>
                </div>
              </div>
            )}
            {server && (
              <div className="field-group">
                <p className="substack-done">
                  <span>{server.guild_name} · {ACCESS[server.access]}, as {server.discord_username}</span>
                  <button type="button" className="link-button" disabled={busy} onClick={connectDiscord}>
                    Connect another server
                  </button>
                </p>
                {status && status.servers.length > 1 && (
                  <div className="pills">
                    {status.servers.map((s) => (
                      <label key={s.guild_id} className={s.guild_id === guildId ? "pill pill-on" : "pill"}>
                        <input className="visually-hidden" type="radio" name="server" checked={s.guild_id === guildId}
                          onChange={() => setGuildId(s.guild_id)} />
                        {s.guild_name}
                      </label>
                    ))}
                  </div>
                )}
              </div>
            )}
          </li>

          <li className={step === 2 ? "substack-step substack-step-on" : "substack-step"}>
            <h2 className="substack-step-title">2. Pick a channel</h2>
            {server && !channels && !error && <p className="muted">Loading channels…</p>}
            {server && channels && channels.length === 0 && (
              <p className="muted">The bot can&apos;t read any text channel here. Give it View Channel and Read Message History.</p>
            )}
            {server && channels && channels.length > 0 && (
              <ul className="substack-posts">
                {channels.map((c) => (
                  <li key={c.id}>
                    <label className={c.article_id && !c.relist ? "substack-post substack-post-off" : "substack-post"}>
                      <input type="radio" name="channel" disabled={Boolean(c.article_id && !c.relist)} checked={c.id === channelId}
                        onChange={() => chooseChannel(c.id)} />
                      <span className="substack-post-text">
                        <span className="substack-post-title">#{c.name}</span>
                        {c.category && <span className="muted small">{c.category}</span>}
                      </span>
                      <span className="substack-post-tag mono">
                        {c.relist ? "Paused · publish again" : c.article_id ? <Link href={`/articles/${encodeURIComponent(c.article_id)}`}>On Toll Gate</Link> : ""}
                      </span>
                    </label>
                  </li>
                ))}
              </ul>
            )}
          </li>

          <li className={step >= 4 ? "substack-step substack-step-on" : "substack-step"}>
            <h2 className="substack-step-title">3. What an agent gets</h2>
            {channel && (
              <div className="field-group">
                <div className="field-row">
                  <div className="field discord-number">
                    <label htmlFor="days" className="label">Window, in days</label>
                    <input id="days" className="input" type="number" min={1} max={max.max_days} value={days}
                      onChange={(e) => setDays(e.target.value)} />
                  </div>
                  <div className="field discord-number">
                    <label htmlFor="delay" className="label">Delay, in hours</label>
                    <input id="delay" className="input" type="number" min={0} max={max.max_delay_hours} value={delay}
                      onChange={(e) => setDelay(e.target.value)} />
                  </div>
                  <p className="muted small discord-rule">
                    {windowOk
                      ? `Each read covers ${windowRule(daysNumber, delayNumber)}.${delayNumber ? " Members see messages first." : ""}`
                      : `Days from 1 to ${max.max_days}, delay from 0 to ${max.max_delay_hours} hours.`}
                  </p>
                </div>

                {previewing && !preview && <p className="muted">Reading #{channel.name} from Discord…</p>}
                {preview && (
                  <>
                    <p className="discord-counts" aria-live="polite">
                      <span><strong>{count(preview.messages_read)}</strong> messages read</span>
                      <span><strong>{count(preview.messages)}</strong> kept</span>
                      <span><strong>{count(preview.authors)}</strong> {preview.authors === 1 ? "author" : "authors"}</span>
                      <span>
                        <strong>{count(preview.tickers.length)}</strong> {preview.tickers.length === 1 ? "ticker" : "tickers"}
                        {preview.tickers.length > 0 && <span className="mono"> {preview.tickers.map((t) => `$${t}`).join(" ")}</span>}
                      </span>
                      {previewing && <span className="muted">Updating…</span>}
                    </p>
                    <p className="muted small">
                      {windowRange(preview)}. Bots, system messages and one-line messages are dropped. Top messages, by
                      author role, reactions, replies and pins, come first.
                    </p>
                    {preview.messages === 0 && (
                      <p className="error" role="status">
                        Nothing in this window right now, so agents can&apos;t buy it until there is. Try a longer window or
                        a shorter delay.
                      </p>
                    )}
                    <pre className="discord-body">{preview.body}</pre>
                    <p className="muted small">
                      This is the full text an agent receives if it pays now. Agents see only the counts, tickers and your
                      summary before they pay.
                    </p>
                  </>
                )}
              </div>
            )}
          </li>

          <li className={step >= 4 ? "substack-step substack-step-on" : "substack-step"}>
            <h2 className="substack-step-title">4. Publish</h2>
            {published ? (
              <div className="substack-result" role="status">
                <p className="strong">{published.title} is on Toll Gate. Agents can buy it now.</p>
                <p>
                  <Link href={`/articles/${encodeURIComponent(published.id)}`}>See the listing</Link> ·{" "}
                  <Link href={`/dashboard?source=discord:${guildId}`}>Manage it on your dashboard →</Link>
                </p>
              </div>
            ) : (
              preview && channel && (
                <div className="field-group discord-form">
                  <div className="field">
                    <label htmlFor="title" className="label">Title</label>
                    <input id="title" className="input" value={title} maxLength={200} onChange={(e) => setTitle(e.target.value)} />
                  </div>
                  <div className="field">
                    <label htmlFor="summary" className="label">Public summary</label>
                    <textarea id="summary" className="input textarea" rows={3} maxLength={1000} value={summary}
                      placeholder="Who posts here and what they cover. Agents read this before they pay."
                      onChange={(e) => setSummary(e.target.value)} />
                  </div>
                  <div className="field discord-price">
                    <label htmlFor="price" className="label">Price per read</label>
                    <div className={`input input-affix${priceInputClass(priceCheck)}`}>
                      <span className="muted">$</span>
                      <input id="price" type="text" inputMode="decimal" value={price} onChange={(e) => setPrice(e.target.value)}
                        aria-describedby="price-check" />
                    </div>
                    <div id="price-check"><PriceCheckLine check={priceCheck} /></div>
                  </div>
                  <label className="check">
                    <input type="checkbox" checked={rights} onChange={(e) => setRights(e.target.checked)} />
                    I run this community and have the right to sell reads of this channel&apos;s messages to AI agents, and
                    its members know.
                  </label>
                  <p className="muted small">
                    Listed as read and cite, not for training. No free preview.
                  </p>
                  <div>
                    <button type="button" className="button" disabled={!canPublish} onClick={publish}>
                      {busy ? "Publishing…" : again ? "Publish again" : "Publish"}
                    </button>
                  </div>
                </div>
              )
            )}
          </li>
        </ol>
      </main>
    </div>
  );
}

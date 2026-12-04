"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { SubstackIcon } from "@/components/brand-icons";
import { type PriceCheck, PriceCheckLine, priceInputClass } from "@/components/price-check";
import PricingHelp from "@/components/pricing-help";
import { count, errorMessage } from "@/lib/api";
import { writerFetch } from "@/lib/api-client";

type Status = {
  linked: boolean;
  handle?: string;
  publication?: { name: string; subdomain: string };
  code?: string;
  verified?: boolean;
  readers?: number | null;
  choose?: { name: string; subdomain: string }[];
};

type Post = {
  id: number;
  title: string;
  subtitle: string;
  date: string;
  words: number | null;
  audience: string;
  importable: boolean;
  article_id: string | null;
  /** Imported before, then Substack was disconnected: publishing it again puts the same listing back on sale. */
  paused: boolean;
};

type Imported = { created: { id: string; post_id: number }[]; skipped: { id: number; reason: string }[] };

const PREVIEWS = [
  { id: "none", name: "Abstract only" },
  { id: "w50", name: "First 50 words" },
  { id: "w100", name: "First 100 words" },
] as const;

function postDate(iso: string): string {
  const date = new Date(iso);
  return Number.isNaN(date.getTime()) ? "" : date.toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" });
}

/** A post you can publish now: a free post not on Toll Gate yet, or one of yours paused by a disconnect. */
function publishable(post: Post): boolean {
  return post.importable && (!post.article_id || post.paused);
}

export default function SubstackImport() {
  const [status, setStatus] = useState<Status | null>(null);
  const [handle, setHandle] = useState("");
  const [editing, setEditing] = useState(false);
  const [posts, setPosts] = useState<Post[] | null>(null);
  const [selected, setSelected] = useState<Set<number>>(new Set());
  const [price, setPrice] = useState("0.02");
  const [priceCheck, setPriceCheck] = useState<PriceCheck | null>(null);
  const [preview, setPreview] = useState<(typeof PREVIEWS)[number]["id"]>("w50");
  const [result, setResult] = useState<Imported | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [copied, setCopied] = useState(false);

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
    call("/me/substack").then((data) => data && setStatus(data));
  }, [call]);

  const verified = Boolean(status?.linked && status.verified && !editing);

  useEffect(() => {
    if (!verified) return;
    call("/me/substack/posts").then((data) => {
      if (!data) return;
      setPosts(data.posts);
      setSelected(new Set(data.posts.filter((p: Post) => publishable(p)).map((p: Post) => p.id)));
    });
  }, [verified, call]);

  async function link(event: React.FormEvent, subdomain?: string) {
    event.preventDefault();
    setBusy(true);
    const data = await call("/me/substack/link", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ handle, subdomain }),
    });
    if (data) {
      setStatus(data);
      if (data.linked) setEditing(false);
    }
    setBusy(false);
  }

  async function verify() {
    setBusy(true);
    const data = await call("/me/substack/verify", { method: "POST" });
    if (data) setStatus(data);
    setBusy(false);
  }

  async function publish() {
    setBusy(true);
    const data = await call("/me/substack/import", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ post_ids: [...selected], price_usd: price, preview_mode: preview }),
    });
    if (data) {
      setResult(data);
      const done = new Map<number, string>((data as Imported).created.map((a) => [a.post_id, a.id]));
      setPosts((current) => current?.map((p) => (done.has(p.id) ? { ...p, article_id: done.get(p.id)!, paused: false } : p)) ?? null);
      setSelected(new Set());
    }
    setBusy(false);
  }

  async function copyCode() {
    if (!status?.code) return;
    await navigator.clipboard.writeText(status.code);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  }

  function toggle(id: number, on: boolean) {
    setSelected((current) => {
      const next = new Set(current);
      if (on) next.add(id);
      else next.delete(id);
      return next;
    });
  }

  const importable = posts?.filter(publishable) ?? [];
  const step = !status ? 0 : !status.linked || editing ? 1 : !status.verified ? 2 : 3;

  return (
    <div className="screen">
      <header className="header">
        <Link href={status?.linked && status.verified ? "/dashboard?source=substack" : "/dashboard"} className="back">← Dashboard</Link>
        {step === 3 && (
          <button type="button" className="button" disabled={busy || selected.size === 0} onClick={publish}>
            {busy ? "Publishing…" : `Publish ${selected.size} ${selected.size === 1 ? "post" : "posts"}`}
          </button>
        )}
      </header>

      <main className="page substack">
        <div className="substack-intro">
          <h1>Import from Substack</h1>
          <p className="muted">
            Keep your posts free for people on Substack. Here, AI agents pay you each time they read one.
          </p>
        </div>
        {error && <p className="error" role="alert">{error}</p>}

        <ol className="substack-steps">
          <li className={step === 1 ? "substack-step substack-step-on" : "substack-step"}>
            <h2 className="substack-step-title">1. Your Substack</h2>
            {step === 1 ? (
              status?.choose ? (
                <div className="field-group">
                  <p>@{handle.replace(/^@/, "")} runs several publications. Which one?</p>
                  <div className="checks">
                    {status.choose.map((pub) => (
                      <button key={pub.subdomain} type="button" className="button button-outline" disabled={busy}
                        onClick={(e) => link(e, pub.subdomain)}>
                        {pub.name}
                      </button>
                    ))}
                  </div>
                </div>
              ) : (
                <form className="substack-handle" onSubmit={(e) => link(e)}>
                  <label htmlFor="handle" className="label-muted">Your Substack handle or profile link</label>
                  <div className="substack-handle-row">
                    <input id="handle" className="input" placeholder="@yourname" value={handle} autoComplete="off"
                      onChange={(e) => setHandle(e.target.value)} />
                    <button type="submit" className="button button-brand button-substack" disabled={busy || !handle.trim()}>
                      <SubstackIcon /> Continue
                    </button>
                  </div>
                </form>
              )
            ) : status?.linked ? (
              <p className="substack-done">
                <span>@{status.handle} · {status.publication?.name}</span>
                <button type="button" className="link-button" onClick={() => { setEditing(true); setPosts(null); setResult(null); }}>
                  Change
                </button>
              </p>
            ) : null}
          </li>

          <li className={step === 2 ? "substack-step substack-step-on" : "substack-step"}>
            <h2 className="substack-step-title">2. Prove it&apos;s yours</h2>
            {step === 2 && status?.code && (
              <div className="field-group">
                <p>Add this code anywhere in your Substack profile bio, then save:</p>
                <p className="substack-code">
                  <code className="mono">{status.code}</code>
                  <button type="button" className="button button-outline button-small" onClick={copyCode}>
                    {copied ? "Copied" : "Copy"}
                  </button>
                </p>
                <p className="muted small">
                  On Substack, open{" "}
                  <a href={`https://substack.com/@${status.handle}`} target="_blank" rel="noreferrer">your profile</a>, choose
                  Edit profile, and paste it into Bio. Only you can edit it, which is how we know the account is yours. You
                  can remove it once you&apos;re verified.
                </p>
                <div>
                  <button type="button" className="button" disabled={busy} onClick={verify}>
                    {busy ? "Checking…" : "Verify"}
                  </button>
                </div>
              </div>
            )}
            {step === 3 && <p className="substack-done">Verified. @{status?.handle} runs {status?.publication?.name}.</p>}
          </li>

          <li className={step === 3 ? "substack-step substack-step-on" : "substack-step"}>
            <h2 className="substack-step-title">3. Choose posts and a price</h2>
            {step === 3 && !posts && !error && <p className="muted">Loading your posts…</p>}
            {step === 3 && posts && (
              <div className="field-group">
                {result && (
                  <div className="substack-result" role="status">
                    <p className="strong">
                      Published {result.created.length} {result.created.length === 1 ? "post" : "posts"}. Agents can buy
                      them now.
                    </p>
                    {result.skipped.length > 0 && (
                      <p className="muted small">
                        Skipped {result.skipped.length}: {[...new Set(result.skipped.map((s) => s.reason))].join(" ")}
                      </p>
                    )}
                    <p><Link href="/dashboard?source=substack">Manage them on your dashboard →</Link></p>
                  </div>
                )}

                {posts.length === 0 ? (
                  <p className="muted">No posts on this publication yet.</p>
                ) : (
                  <>
                    <p className="muted small">
                      {count(importable.length)} free {importable.length === 1 ? "post" : "posts"} ready to import.
                      Paid Substack posts can&apos;t be read here, so upload those by hand.
                      {importable.length > 1 && (
                        <>
                          {" "}
                          <button type="button" className="link-button" onClick={() =>
                            setSelected(selected.size === importable.length ? new Set() : new Set(importable.map((p) => p.id)))}>
                            {selected.size === importable.length ? "Select none" : "Select all"}
                          </button>
                        </>
                      )}
                    </p>
                    <ul className="substack-posts">
                      {posts.map((post) => {
                        const disabled = !publishable(post);
                        return (
                          <li key={post.id}>
                            <label className={disabled ? "substack-post substack-post-off" : "substack-post"}>
                              <input type="checkbox" disabled={disabled} checked={selected.has(post.id)}
                                onChange={(e) => toggle(post.id, e.target.checked)} />
                              <span className="substack-post-text">
                                <span className="substack-post-title">{post.title}</span>
                                <span className="muted small">
                                  {[postDate(post.date), post.words ? `${count(post.words)} words` : ""].filter(Boolean).join(" · ")}
                                </span>
                              </span>
                              <span className="substack-post-tag mono">
                                {post.article_id && post.paused ? "Paused · publish again" : post.article_id ? (
                                  <Link href={`/articles/${encodeURIComponent(post.article_id)}`}>On Toll Gate</Link>
                                ) : post.audience === "only_paid" || post.audience === "founding" ? "Paid on Substack" : !post.importable ? "Not a written post" : "Free"}
                              </span>
                            </label>
                          </li>
                        );
                      })}
                    </ul>

                    <div className="field-row">
                      <div className="field">
                        <label htmlFor="price" className="label">Price per read, for each post</label>
                        <div className={`input input-affix${priceInputClass(priceCheck)}`}>
                          <span className="muted">$</span>
                          <input id="price" type="text" inputMode="decimal" value={price} onChange={(e) => setPrice(e.target.value)}
                            aria-describedby="price-check" />
                        </div>
                        <div id="price-check"><PriceCheckLine check={priceCheck} /></div>
                      </div>
                      <fieldset className="field">
                        <legend className="label legend">Free preview for agents</legend>
                        <div className="pills">
                          {PREVIEWS.map((option) => (
                            <label key={option.id} className={preview === option.id ? "pill pill-on" : "pill"}>
                              <input className="visually-hidden" type="radio" name="preview" checked={preview === option.id}
                                onChange={() => setPreview(option.id)} />
                              {option.name}
                            </label>
                          ))}
                        </div>
                      </fieldset>
                    </div>

                    <PricingHelp price={price} onUsePrice={setPrice} initialReaders={status?.readers || 10_000} onCheck={setPriceCheck} />

                    <p className="muted small substack-tip">
                      Tip: in your Substack settings, turn on the option that asks AI tools not to train on your work.
                      Your posts stay free for people, and agents that want them can pay here.
                    </p>
                  </>
                )}
              </div>
            )}
          </li>
        </ol>
      </main>
    </div>
  );
}

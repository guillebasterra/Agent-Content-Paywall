"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { errorMessage } from "@/lib/api";
import { writerFetch } from "@/lib/api-client";

/**
 * Discord sends the writer back here. The code goes to our API, which exchanges it with the client
 * secret and checks the writer owns or manages the server. The browser never talks to Discord's API.
 */
export default function DiscordCallback() {
  const router = useRouter();
  const params = useSearchParams();
  const [error, setError] = useState("");
  const sent = useRef(false); // A code works once, so never send it twice (React runs effects twice in dev).

  useEffect(() => {
    if (sent.current) return;
    sent.current = true;
    const code = params.get("code");
    const state = params.get("state");
    if (params.get("error") || !code || !state) {
      setError("Discord sign-in was cancelled, so no server was connected.");
      return;
    }
    (async () => {
      try {
        const response = await writerFetch("/me/discord/connect", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ code, state }),
        });
        if (!response.ok) {
          setError(await errorMessage(response));
          return;
        }
        const server = await response.json();
        router.replace(`/upload/discord?server=${encodeURIComponent(server.guild_id)}`);
      } catch {
        setError("The backend can't be reached right now.");
      }
    })();
  }, [params, router]);

  return (
    <div className="screen">
      <header className="header">
        <Link href="/upload/discord" className="back">← Sell a Discord channel</Link>
      </header>
      <main className="page substack">
        <h1>Connecting Discord</h1>
        {error ? (
          <>
            <p className="error" role="alert">{error}</p>
            <p><Link href="/upload/discord">Try again</Link></p>
          </>
        ) : (
          <p className="muted">Checking your server with Discord…</p>
        )}
      </main>
    </div>
  );
}

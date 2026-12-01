import type { Metadata } from "next";
import { Suspense } from "react";
import DiscordListing from "./flow";

export const metadata: Metadata = { title: "Sell a Discord channel" };
export const dynamic = "force-dynamic";

export default function DiscordPage() {
  return (
    <Suspense>
      <DiscordListing />
    </Suspense>
  );
}

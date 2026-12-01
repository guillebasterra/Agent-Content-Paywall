import type { Metadata } from "next";
import { Suspense } from "react";
import DiscordCallback from "./callback";

export const metadata: Metadata = { title: "Connecting Discord" };
export const dynamic = "force-dynamic";

export default function DiscordCallbackPage() {
  return (
    <Suspense>
      <DiscordCallback />
    </Suspense>
  );
}

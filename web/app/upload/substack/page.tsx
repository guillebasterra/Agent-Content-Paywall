import type { Metadata } from "next";
import SubstackImport from "./flow";

export const metadata: Metadata = { title: "Import from Substack" };
export const dynamic = "force-dynamic";

export default function SubstackImportPage() {
  return <SubstackImport />;
}

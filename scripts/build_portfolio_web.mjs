// Explicit public build: the API address is frozen into Next.js client bundles.
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const raw = process.env.NEXT_PUBLIC_API_URL;
if (!raw) throw new Error("Set NEXT_PUBLIC_API_URL to the deployed portfolio API before building.");
let url;
try {
  url = new URL(raw);
} catch {
  throw new Error("Set a valid public portfolio API origin before building.");
}
const local = ["localhost", "127.0.0.1"].includes(url.hostname);
if (
  url.username ||
  url.password ||
  url.search ||
  url.hash ||
  url.pathname !== "/" ||
  (url.protocol !== "https:" && !(local && url.protocol === "http:" && !process.env.VERCEL))
)
  throw new Error("The hosted portfolio API must have a credential-free HTTPS origin.");

const result = spawnSync(
  process.execPath,
  [fileURLToPath(new URL("../node_modules/next/dist/bin/next", import.meta.url)), "build"],
  {
    cwd: fileURLToPath(new URL("../apps/web", import.meta.url)),
    env: { ...process.env, NEXT_PUBLIC_PORTFOLIO_MODE: "true", NEXT_TELEMETRY_DISABLED: "1" },
    stdio: "inherit",
  },
);
if (result.error) throw result.error;
process.exitCode = result.status ?? 1;

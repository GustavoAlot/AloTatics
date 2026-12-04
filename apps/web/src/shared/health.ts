import { request } from "@/shared/http";
import { healthSchema } from "@/shared/contracts/health";
export const fetchHealth = (signal: AbortSignal) => request("/health", healthSchema, { signal });

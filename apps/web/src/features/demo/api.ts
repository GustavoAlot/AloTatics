import { request } from "@/shared/http";
import { recordedExampleSchema } from "@/features/demo/contracts";
export const fetchRecordedExample = (signal?: AbortSignal) =>
  request("/api/demo/coach-example", recordedExampleSchema, { signal });

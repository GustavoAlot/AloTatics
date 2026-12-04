import { z } from "zod";

export const healthSchema = z.object({
  status: z.literal("ok"),
  service: z.string(),
  version: z.string(),
  environment: z.enum(["development", "test", "production"]),
  data_provider: z.enum(["demo", "riot"]),
  phase: z.literal(5),
});
export type Health = z.infer<typeof healthSchema>;

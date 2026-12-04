import { z } from "zod";

export type AssetKind = "champion" | "trait" | "item";
export type AssetScope = { set_number: number; patch: string; demo?: boolean };

const entrySchema = z.object({
  name: z.string().min(1).max(200),
  file: z
    .string()
    .regex(/^[\w.-]+\.(?:png|jpg|jpeg|webp)$/i)
    .refine((file) => !file.includes(".."))
    .nullable(),
});

export const assetCatalogSchema = z.object({
  set: z.number().int().positive(),
  version: z.string().regex(/^\d+\.\d+\.\d+$/),
  locale: z.literal("pt_BR"),
  champion: z.record(z.string(), entrySchema),
  trait: z.record(z.string(), entrySchema),
  item: z.record(z.string(), entrySchema),
});

export type AssetCatalog = z.infer<typeof assetCatalogSchema>;

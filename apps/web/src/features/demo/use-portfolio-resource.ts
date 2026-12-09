"use client";
import { useEffect, useState } from "react";
import type { z } from "zod";
import { request } from "@/shared/http";

export function usePortfolioResource<T extends z.ZodType>(path: string, schema: T) {
  const [result, setResult] = useState<{
    path: string;
    data: z.output<T> | null;
    error: string;
  } | null>(null);
  useEffect(() => {
    const controller = new AbortController();
    request(path, schema, { signal: controller.signal })
      .then((data) => {
        if (!controller.signal.aborted) setResult({ path, data, error: "" });
      })
      .catch((error: unknown) => {
        if (!controller.signal.aborted)
          setResult({
            path,
            data: null,
            error: error instanceof Error ? error.message : "Não foi possível carregar o exemplo.",
          });
      });
    return () => controller.abort();
  }, [path, schema]);
  return {
    data: result?.path === path ? result.data : null,
    error: result?.path === path ? result.error : "",
    loading: result?.path !== path,
  };
}

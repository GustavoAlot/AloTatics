import { defineConfig, globalIgnores } from "eslint/config";
import nextVitals from "eslint-config-next/core-web-vitals";
import nextTypescript from "eslint-config-next/typescript";

export default defineConfig([
  ...nextVitals,
  ...nextTypescript,
  {
    files: ["src/features/**/*.{ts,tsx}"],
    rules: {
      "no-restricted-imports": [
        "error",
        {
          patterns: [
            {
              group: ["@/app/**", "@/components/**", "@/lib/**"],
              message: "Features must not depend on route composition or retired global modules.",
            },
          ],
        },
      ],
    },
  },
  {
    files: ["src/shared/**/*.{ts,tsx}"],
    rules: {
      "no-restricted-imports": [
        "error",
        {
          patterns: [
            {
              group: ["@/features/**", "@/app/**", "@/components/**", "@/lib/**"],
              message: "Shared code must remain independent of features and routes.",
            },
          ],
        },
      ],
    },
  },
  globalIgnores([".next/**", ".next-portfolio/**", "out/**", "next-env.d.ts"]),
]);

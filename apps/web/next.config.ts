import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  distDir: process.env.ALOTACTICS_PORTFOLIO_PREVIEW === "1" ? ".next-portfolio" : ".next",
  poweredByHeader: false,
  reactStrictMode: true,
  images: {
    remotePatterns: ["tft-champion", "tft-trait", "tft-item"].map((group) => ({
      protocol: "https" as const,
      hostname: "ddragon.leagueoflegends.com",
      port: "",
      pathname: `/cdn/*/img/${group}/*`,
      search: "",
    })),
    maximumRedirects: 0,
    maximumResponseBody: 5_000_000,
  },
  headers() {
    return [
      {
        source: "/:path*",
        headers: [
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "X-Frame-Options", value: "DENY" },
          { key: "Referrer-Policy", value: "no-referrer" },
          { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=()" },
        ],
      },
    ];
  },
};

export default nextConfig;

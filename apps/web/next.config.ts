import type { NextConfig } from "next";
import path from "node:path";
import { fileURLToPath } from "node:url";

const api = process.env.API_INTERNAL_URL || "http://localhost:8000";
const dir = path.dirname(fileURLToPath(import.meta.url));

const nextConfig: NextConfig = {
  output: "standalone",
  outputFileTracingRoot: path.join(dir, "../.."),
  async rewrites() {
    return [
      { source: "/api/:path*", destination: `${api}/api/:path*` },
      { source: "/healthz", destination: `${api}/healthz` },
    ];
  },
};

export default nextConfig;

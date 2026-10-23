/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  experimental: { cpus: 1 },
  output: process.env.NEXT_OUTPUT === "export" ? "export" : "standalone",
  // API is on a separately configured origin, so the client calls it directly with
  // CORS + bearer auth. No rewrites needed.
  env: {
    NEXT_PUBLIC_API_BASE: process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000",
  },
};
export default nextConfig;

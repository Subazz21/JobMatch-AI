import type { MetadataRoute } from "next";

export default function sitemap(): MetadataRoute.Sitemap {
  const base = process.env.NEXT_PUBLIC_APP_URL || "http://localhost:3000";
  const now = new Date();
  return [
    { url: base, lastModified: now, priority: 1.0 },
    { url: `${base}/login`, lastModified: now, priority: 0.6 },
    { url: `${base}/register`, lastModified: now, priority: 0.8 },
    { url: `${base}/privacy`, lastModified: now, priority: 0.4 },
    { url: `${base}/terms`, lastModified: now, priority: 0.4 },
    { url: `${base}/contact`, lastModified: now, priority: 0.4 },
  ];
}

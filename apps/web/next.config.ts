import type { NextConfig } from "next";

// Baseline policy for the application routes. Next.js inlines its hydration
// script, so script-src keeps 'unsafe-inline' until a nonce middleware is added.
// Studio (the static /studio app) needs eval for DuckDB/Arrow and has its own
// stricter per-path policies below, so this baseline is only attached to the
// Next.js page routes.
const appCsp = [
  "default-src 'self'",
  "base-uri 'none'",
  "object-src 'none'",
  "frame-ancestors 'none'",
  "form-action 'self'",
  "script-src 'self' 'unsafe-inline' 'wasm-unsafe-eval'",
  "style-src 'self' 'unsafe-inline'",
  "img-src 'self' data: blob:",
  "font-src 'self' data:",
  "connect-src 'self'",
  "media-src 'self' blob:",
  "worker-src 'self' blob:",
  "frame-src 'self'",
  "manifest-src 'self'",
].join("; ");
const appRoutes = ["/", "/cloud", "/docs", "/lab", "/settings", "/voice"];

const config: NextConfig = {
  output: "standalone",
  poweredByHeader: false,
  async headers() {
    return [{source:"/:path*",headers:[
      {key:"X-Content-Type-Options",value:"nosniff"},
      {key:"Referrer-Policy",value:"no-referrer"},
      {key:"X-Frame-Options",value:"DENY"},
      {key:"Permissions-Policy",value:"microphone=(self), camera=(), geolocation=()"}
    ]},
    ...appRoutes.map((source)=>({source,headers:[{key:"Content-Security-Policy",value:appCsp}]})),
    {source:"/studio/learn/:path*",headers:[
      {key:"Content-Security-Policy",value:"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; font-src 'self'; manifest-src 'self'; media-src 'self'; img-src 'self' data:; worker-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"}
    ]},{source:"/studio/docs/:path*",headers:[
      {key:"Content-Security-Policy",value:"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; font-src 'self'; manifest-src 'self'; img-src 'self' data:; worker-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"}
    ]},{source:"/studio/tour/:path*",headers:[
      {key:"Content-Security-Policy",value:"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; font-src 'self'; manifest-src 'self'; media-src 'self'; img-src 'self' data:; worker-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"}
    ]},{source:"/studio/lab-sandbox.html",headers:[
      {key:"X-Frame-Options",value:"SAMEORIGIN"},
      {key:"Content-Security-Policy",value:"sandbox allow-scripts; frame-ancestors 'self'"}
    ]},{source:"/studio/lab-worker.js",headers:[
      {key:"Content-Security-Policy",value:"default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; connect-src 'self'; worker-src 'none'; object-src 'none'"}
    ]},{source:"/studio/duckdb/duckdb-browser-eh.worker.js",headers:[
      {key:"Content-Security-Policy",value:"default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; connect-src 'self'; worker-src 'none'; object-src 'none'"}
    ]}];
  }
};
export default config;

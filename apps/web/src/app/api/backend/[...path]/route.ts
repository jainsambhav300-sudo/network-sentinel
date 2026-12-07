import type { NextRequest } from "next/server";

type RouteContext = { params: Promise<{ path: string[] }> };
function apiBaseUrl() { return process.env.API_URL ?? "http://127.0.0.1:8000"; }

function allowedPath(segments: string[]): boolean {
  if (segments.length === 2 && segments[0] === "auth") return ["login", "logout", "me"].includes(segments[1]);
  if (segments.length === 1 && ["dashboard", "events", "users"].includes(segments[0])) return true;
  if (segments.length === 2 && segments[0] === "events" && /^[0-9]+$/.test(segments[1])) return true;
  if (segments.length === 2 && segments[0] === "users" && /^[0-9]+$/.test(segments[1])) return true;
  return false;
}

async function proxy(request: NextRequest, context: RouteContext): Promise<Response> {
  const { path } = await context.params;
  if (!allowedPath(path)) return new Response("Not found", { status: 404 });
  const incoming = new URL(request.url);
  const destination = new URL("/api/" + path.join("/"), apiBaseUrl());
  destination.search = incoming.search;
  const headers = new Headers();
  for (const name of ["cookie", "origin", "content-type"]) {
    const value = request.headers.get(name);
    if (value) headers.set(name, value);
  }
  const method = request.method.toUpperCase();
  const backend = await fetch(destination, {
    method, headers, body: method === "GET" ? undefined : await request.arrayBuffer(),
    cache: "no-store", redirect: "manual",
  });
  const responseHeaders = new Headers({ "cache-control": "no-store" });
  for (const name of ["content-type", "set-cookie", "retry-after"]) {
    const value = backend.headers.get(name);
    if (value) responseHeaders.set(name, value);
  }
  const body = backend.status === 204 ? null : await backend.arrayBuffer();
  return new Response(body, { status: backend.status, headers: responseHeaders });
}

export async function GET(request: NextRequest, context: RouteContext) { return proxy(request, context); }
export async function POST(request: NextRequest, context: RouteContext) { return proxy(request, context); }
export async function PATCH(request: NextRequest, context: RouteContext) { return proxy(request, context); }

import { apiBaseUrl } from "@/lib/api-base-url";

const SENSOR_PATH = /^sensors\/([A-Za-z0-9._-]{1,128})\/events$/;

async function forward(request: Request, context: { params: Promise<{ path?: string[] }> }) {
  const path = (await context.params).path?.join("/") ?? "";
  if (request.method !== "POST" || !SENSOR_PATH.test(path)) {
    return Response.json({ detail: "Not found" }, { status: 404 });
  }

  const headers = new Headers();
  const contentType = request.headers.get("content-type");
  const sensorKey = request.headers.get("x-sensor-key");
  if (contentType) headers.set("content-type", contentType);
  if (sensorKey) headers.set("x-sensor-key", sensorKey);

  const response = await fetch(`${apiBaseUrl()}/api/ingest/${path}`, {
    method: "POST",
    headers,
    body: await request.arrayBuffer(),
    cache: "no-store",
  });
  return new Response(response.body, {
    status: response.status,
    headers: { "content-type": response.headers.get("content-type") ?? "application/json" },
  });
}

export { forward as POST };

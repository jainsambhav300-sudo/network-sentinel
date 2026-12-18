import { apiBaseUrl } from "@/lib/api-base-url";

const MAX_SENSOR_PAYLOAD_BYTES = 1_048_576;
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
  if (!sensorKey) {
    return Response.json({ detail: "sensor authentication required" }, { status: 401 });
  }
  headers.set("x-sensor-key", sensorKey);

  const tooLarge = () => Response.json({ detail: "sensor payload is too large" }, { status: 413 });
  if (Number(request.headers.get("content-length")) > MAX_SENSOR_PAYLOAD_BYTES) return tooLarge();
  const reader = request.body?.getReader();
  const chunks: Uint8Array[] = [];
  let size = 0;
  if (reader) {
    try {
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        if (size + value.byteLength > MAX_SENSOR_PAYLOAD_BYTES) {
          await reader.cancel().catch(() => {});
          return tooLarge();
        }
        chunks.push(value);
        size += value.byteLength;
      }
    } finally {
      reader.releaseLock();
    }
  }
  const body = new Uint8Array(size);
  let offset = 0;
  for (const chunk of chunks) {
    body.set(chunk, offset);
    offset += chunk.byteLength;
  }

  const response = await fetch(`${apiBaseUrl()}/api/ingest/${path}`, {
    method: "POST",
    headers,
    body: body.buffer,
    cache: "no-store",
  });
  return new Response(response.body, {
    status: response.status,
    headers: { "content-type": response.headers.get("content-type") ?? "application/json" },
  });
}

export { forward as POST };

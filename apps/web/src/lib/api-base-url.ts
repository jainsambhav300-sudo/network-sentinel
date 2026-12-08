export function apiBaseUrl(): string {
  const configured = process.env.API_URL?.trim();
  if (!configured && process.env.NODE_ENV === "production") {
    throw new Error("API_URL is required in production");
  }
  return configured || "http://127.0.0.1:8000";
}

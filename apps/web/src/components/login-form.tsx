"use client";

import { useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";

export function LoginForm({ expired }: { expired: boolean }) {
  const router = useRouter();
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setPending(true);
    setError("");
    const form = new FormData(event.currentTarget);
    try {
      const response = await fetch("/api/backend/auth/login", {
        method: "POST", headers: { "content-type": "application/json" },
        body: JSON.stringify({ username: form.get("username"), password: form.get("password") }),
      });
      if (!response.ok) {
        setError(response.status === 429
          ? "Too many attempts. Wait 15 minutes before trying again."
          : response.status === 401
            ? "Username or password is incorrect."
            : "Sign in is unavailable. Check the service and try again.");
        return;
      }
      router.replace("/");
      router.refresh();
    } catch {
      setError("Sign in is unavailable. Check the service and try again.");
    } finally { setPending(false); }
  }

  return (
    <form className="login-form" onSubmit={submit}>
      {expired && <p className="login-notice" role="status">Your session expired. Sign in again to continue.</p>}
      <label>Username
        <input name="username" type="text" autoComplete="username" autoCapitalize="none" spellCheck={false} maxLength={254} required />
      </label>
      <label>Password
        <input name="password" type="password" autoComplete="current-password" required />
      </label>
      {error && <p className="login-error" role="alert">{error}</p>}
      <button type="submit" disabled={pending}>{pending ? "Signing in…" : "Sign in"}</button>
      <p className="login-help">
        No default account is shipped. Create the first administrator with the interactive provisioning command in the database setup guide.
      </p>
    </form>
  );
}

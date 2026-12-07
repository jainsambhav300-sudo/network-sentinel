"use client";

import { useState, type FormEvent } from "react";
import type { ManagedUser, AuthRole } from "@/lib/auth";

export function UsersManager({ initialUsers }: { initialUsers: ManagedUser[] }) {
  const [users, setUsers] = useState(initialUsers);
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState<AuthRole>("analyst");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setMessage("");
    try {
      const response = await fetch("/api/backend/users", {
        method: "POST", headers: { "content-type": "application/json" },
        body: JSON.stringify({ username, password, role }),
      });
      const body = await response.json();
      if (!response.ok) {
        setMessage(body.detail === "username already exists" ? body.detail : "User could not be created.");
        return;
      }
      setUsers((current) => [...current, body].sort((a, b) => a.username.localeCompare(b.username)));
      setUsername("");
      setPassword("");
      setRole("analyst");
      setMessage("User created.");
    } catch {
      setMessage("User could not be created. Check the service and try again.");
    } finally { setBusy(false); }
  }

  async function updateUser(user: ManagedUser, patch: { role?: AuthRole; is_active?: boolean }) {
    setBusy(true);
    setMessage("");
    try {
      const response = await fetch("/api/backend/users/" + user.id, {
        method: "PATCH", headers: { "content-type": "application/json" },
        body: JSON.stringify(patch),
      });
      const body = await response.json();
      if (!response.ok) { setMessage(body.detail || "User could not be updated."); return; }
      setUsers((current) => current.map((item) => item.id === body.id ? body : item));
      setMessage("User updated.");
    } catch {
      setMessage("User could not be updated. Check the service and try again.");
    } finally { setBusy(false); }
  }

  return (
    <div className="user-admin">
      <section className="panel user-create">
        <h2>Create account</h2>
        <p>Passwords are stored as scrypt hashes. New accounts must use at least 12 characters.</p>
        <form onSubmit={submit}>
          <label>Username
            <input value={username} onChange={(event) => setUsername(event.target.value)} autoComplete="off" required maxLength={254} />
          </label>
          <label>Temporary password
            <input value={password} onChange={(event) => setPassword(event.target.value)} type="password" autoComplete="new-password" required minLength={12} maxLength={1024} />
          </label>
          <label>Role
            <select value={role} onChange={(event) => setRole(event.target.value as AuthRole)}>
              <option value="analyst">Analyst</option>
              <option value="viewer">Viewer</option>
              <option value="administrator">Administrator</option>
            </select>
          </label>
          <button type="submit" disabled={busy || password.length < 12}>Create user</button>
        </form>
      </section>
      <section className="panel user-list">
        <h2>Accounts</h2>
        {users.map((user) => (
          <article className="user-row" key={user.id}>
            <div><strong>{user.username}</strong><small>{user.is_active ? "Active" : "Disabled"}</small></div>
            <label>
              <span className="sr-only">Role for {user.username}</span>
              <select value={user.role} disabled={busy} onChange={(event) => updateUser(user, { role: event.target.value as AuthRole })}>
                <option value="administrator">Administrator</option>
                <option value="analyst">Analyst</option>
                <option value="viewer">Viewer</option>
              </select>
            </label>
            <button type="button" className="control-button" disabled={busy} onClick={() => updateUser(user, { is_active: !user.is_active })}>
              {user.is_active ? "Disable" : "Enable"}
            </button>
          </article>
        ))}
        {users.length === 0 && <p className="empty">No accounts found.</p>}
        {message && <p className="notice" role="status">{message}</p>}
      </section>
    </div>
  );
}

import { useState, type FormEvent } from "react";
import { ApiError, createUser, type UserOut } from "../../api/client";

export default function AccountsTab() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState<"admin" | "doctor">("doctor");
  const [fullName, setFullName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<UserOut | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setResult(null);
    setSubmitting(true);
    try {
      const user = await createUser({
        email,
        password,
        role,
        full_name: role === "doctor" ? fullName || null : null,
      });
      setResult(user);
      setEmail("");
      setPassword("");
      setRole("doctor");
      setFullName("");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to create account.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <>
      <h2>Create Account</h2>
      <form onSubmit={handleSubmit}>
        <div>
          <label htmlFor="email">Email</label>
          <input
            id="email"
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
        </div>
        <div>
          <label htmlFor="password">Password</label>
          <input
            id="password"
            type="password"
            required
            minLength={8}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
        </div>
        <div>
          <label htmlFor="role">Role</label>
          <select id="role" value={role} onChange={(e) => setRole(e.target.value as "admin" | "doctor")}>
            <option value="doctor">Doctor</option>
            <option value="admin">Admin</option>
          </select>
        </div>
        {role === "doctor" && (
          <div>
            <label htmlFor="full_name">Full name</label>
            <input
              id="full_name"
              placeholder="Dr. Jane Smith"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
            />
          </div>
        )}
        <button type="submit" disabled={submitting}>
          {submitting ? "Creating..." : "Create account"}
        </button>
      </form>

      {error && <p role="alert">{error}</p>}

      {result && (
        <p>
          Created account for <strong>{result.email}</strong> ({result.role}).
        </p>
      )}
    </>
  );
}

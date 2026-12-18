import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Button, Card, Input } from "@/components/ui/primitives";
import { useAuth } from "@/contexts/AuthContext";

const DEMO_ACCOUNTS = [
  { label: "Citizen (Aarav)", email: "citizen@civicai.org", pass: "Citizen@123" },
  { label: "Moderator (Kavya)", email: "moderator@civicai.org", pass: "Moderator@123" },
  { label: "Admin (Vikram)", email: "admin@civicai.org", pass: "Admin@123" },
  { label: "Staff (Suresh)", email: "staff@civicai.org", pass: "Staff@123" },
];

export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const user = await login(identifier, password);
      if (user.role === "ADMINISTRATOR") navigate("/app/admin");
      else if (user.role === "COMMUNITY_MODERATOR") navigate("/app/moderator");
      else if (user.role === "DEPARTMENT_STAFF") navigate("/app/staff");
      else navigate("/app");
    } catch (err: any) {
      setError(err.message || "Invalid credentials");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="mx-auto flex min-h-[75vh] max-w-md items-center px-4 py-12">
      <Card className="w-full p-7">
        <h1 className="font-display text-2xl font-extrabold">Sign In to CivicAI</h1>
        <p className="mt-1 text-sm text-slate-500">Access your citizen, moderator, staff, or admin portal.</p>

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          <div>
            <label className="mb-1 block text-xs font-semibold">Email or Username</label>
            <Input
              required
              value={identifier}
              onChange={(e) => setIdentifier(e.target.value)}
              placeholder="citizen@civicai.org"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold">Password</label>
            <Input
              required
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
            />
          </div>
          {error && <p className="text-xs font-medium text-[#DC2626]">{error}</p>}
          <Button type="submit" disabled={loading} className="w-full">
            {loading ? "Signing in..." : "Sign In"}
          </Button>
        </form>

        <div className="mt-4 flex justify-between text-xs">
          <Link to="/forgot-password" className="text-[#2563EB] hover:underline">Forgot password?</Link>
          <Link to="/register" className="text-[#2563EB] hover:underline">Create citizen account</Link>
        </div>

        <div className="mt-6 border-t border-slate-100 dark:border-slate-800 pt-4">
          <p className="mb-2 text-[11px] font-bold uppercase tracking-wider text-slate-400">
            Development Demo Accounts
          </p>
          <div className="grid grid-cols-2 gap-2">
            {DEMO_ACCOUNTS.map((acc) => (
              <button
                key={acc.email}
                type="button"
                onClick={() => {
                  setIdentifier(acc.email);
                  setPassword(acc.pass);
                }}
                className="rounded-lg border border-slate-200 dark:border-slate-700 px-2.5 py-1.5 text-left text-xs hover:bg-slate-50 dark:hover:bg-slate-800"
              >
                {acc.label}
              </button>
            ))}
          </div>
        </div>
      </Card>
    </div>
  );
}

export function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({
    full_name: "",
    username: "",
    email: "",
    password: "",
    city: "Ahmedabad",
    ward_area: "Navrangpura",
    preferred_language: "en",
  });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await register(form);
      navigate("/app");
    } catch (err: any) {
      setError(err.message || "Registration failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="mx-auto flex min-h-[80vh] max-w-lg items-center px-4 py-12">
      <Card className="w-full p-7">
        <h1 className="font-display text-2xl font-extrabold">Become a Community Hero</h1>
        <p className="mt-1 text-sm text-slate-500">Report local issues, verify nearby problems, and earn civic badges.</p>

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-semibold">Full Name</label>
              <Input required value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold">Username</label>
              <Input required value={form.username} onChange={(e) => setForm({ ...form, username: e.target.value })} />
            </div>
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold">Email</label>
            <Input required type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold">Password (min 8 chars)</label>
            <Input required minLength={8} type="password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="mb-1 block text-xs font-semibold">City</label>
              <Input value={form.city} onChange={(e) => setForm({ ...form, city: e.target.value })} />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold">Ward / Area</label>
              <Input value={form.ward_area} onChange={(e) => setForm({ ...form, ward_area: e.target.value })} />
            </div>
          </div>
          {error && <p className="text-xs font-medium text-[#DC2626]">{error}</p>}
          <Button type="submit" disabled={loading} className="w-full">
            {loading ? "Creating account..." : "Create Account"}
          </Button>
        </form>
      </Card>
    </div>
  );
}

export function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [sent, setSent] = useState(false);

  return (
    <div className="mx-auto flex min-h-[70vh] max-w-md items-center px-4">
      <Card className="w-full p-7">
        <h1 className="font-display text-2xl font-extrabold">Reset Password</h1>
        <p className="mt-1 text-sm text-slate-500">Enter your registered email address.</p>
        {sent ? (
          <div className="mt-4 rounded-xl bg-emerald-50 dark:bg-emerald-950/50 p-4 text-sm text-emerald-800 dark:text-emerald-200">
            If an account exists for {email}, reset instructions are logged (SMTP provider is optional in local mode).
          </div>
        ) : (
          <form
            onSubmit={(e) => {
              e.preventDefault();
              setSent(true);
            }}
            className="mt-4 space-y-4"
          >
            <Input required type="email" placeholder="you@example.com" value={email} onChange={(e) => setEmail(e.target.value)} />
            <Button type="submit" className="w-full">Request Reset Link</Button>
          </form>
        )}
      </Card>
    </div>
  );
}

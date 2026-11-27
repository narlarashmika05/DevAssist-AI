import { useState } from "react";
import { Link, Navigate, useNavigate } from "react-router";
import { useAuth } from "../context/AuthContext";
import { getErrorMessage } from "../api/client";
import AuthCard, { Field } from "../components/common/AuthCard";
import ErrorAlert from "../components/common/ErrorAlert";
import Spinner from "../components/common/Spinner";

// Mirrors the backend rules so users get instant feedback (the server still validates).
export function validateRegistration(f) {
  const e = {};
  if (!/^[A-Za-z0-9_]{3,50}$/.test(f.username)) e.username = "3–50 characters: letters, numbers, underscore";
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(f.email)) e.email = "Enter a valid email address";
  if (f.password.length < 8) e.password = "At least 8 characters";
  else if (!/[A-Za-z]/.test(f.password) || !/\d/.test(f.password)) e.password = "Include at least one letter and one digit";
  if (f.confirm !== f.password) e.confirm = "Passwords do not match";
  return e;
}

export default function RegisterPage() {
  const { register, isAuthenticated } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({ username: "", email: "", full_name: "", password: "", confirm: "" });
  const [errors, setErrors] = useState({});
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  if (isAuthenticated) return <Navigate to="/chat" replace />;

  const onSubmit = async (e) => {
    e.preventDefault();
    setError("");
    const v = validateRegistration(form);
    setErrors(v);
    if (Object.keys(v).length) return;
    setBusy(true);
    try {
      await register({
        username: form.username,
        email: form.email,
        password: form.password,
        full_name: form.full_name.trim() || undefined,
      });
      navigate("/chat", { replace: true });
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  return (
    <AuthCard
      title="Create your account"
      subtitle="Your conversations and documents stay private to you"
      footer={<>Already registered? <Link to="/login" className="text-indigo-400 hover:underline">Log in</Link></>}
    >
      <form onSubmit={onSubmit} className="space-y-4" noValidate>
        <ErrorAlert message={error} />
        <Field label="Username" autoComplete="username" value={form.username} onChange={set("username")}
               error={errors.username} autoFocus />
        <Field label="Email" type="email" autoComplete="email" value={form.email} onChange={set("email")}
               error={errors.email} />
        <Field label="Full name (optional)" autoComplete="name" value={form.full_name} onChange={set("full_name")} />
        <Field label="Password" type="password" autoComplete="new-password" value={form.password}
               onChange={set("password")} error={errors.password} />
        <Field label="Confirm password" type="password" autoComplete="new-password" value={form.confirm}
               onChange={set("confirm")} error={errors.confirm} />
        <button type="submit" disabled={busy}
                className="flex w-full items-center justify-center gap-2 rounded-lg bg-indigo-600 py-2 font-medium hover:bg-indigo-500 disabled:opacity-60">
          {busy ? <Spinner size="sm" /> : null} Create account
        </button>
      </form>
    </AuthCard>
  );
}

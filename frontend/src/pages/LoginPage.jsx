import { useState } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router";
import { useAuth } from "../context/AuthContext";
import { getErrorMessage } from "../api/client";
import AuthCard, { Field } from "../components/common/AuthCard";
import ErrorAlert from "../components/common/ErrorAlert";
import Spinner from "../components/common/Spinner";

export default function LoginPage() {
  const { login, isAuthenticated } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [form, setForm] = useState({ username: "", password: "" });
  const [errors, setErrors] = useState({});
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  if (isAuthenticated) return <Navigate to="/chat" replace />;

  const validate = () => {
    const e = {};
    if (!form.username.trim()) e.username = "Enter your username or email";
    if (!form.password) e.password = "Enter your password";
    setErrors(e);
    return Object.keys(e).length === 0;
  };

  const onSubmit = async (e) => {
    e.preventDefault();
    setError("");
    if (!validate()) return;
    setBusy(true);
    try {
      await login(form.username.trim(), form.password);
      navigate(location.state?.from || "/chat", { replace: true });
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  return (
    <AuthCard
      title="Welcome back"
      subtitle="Log in to your developer assistant"
      footer={<>No account? <Link to="/register" className="text-indigo-400 hover:underline">Create one</Link></>}
    >
      <form onSubmit={onSubmit} className="space-y-4" noValidate>
        <ErrorAlert message={error} />
        <Field label="Username or email" autoComplete="username" value={form.username}
               onChange={set("username")} error={errors.username} autoFocus />
        <Field label="Password" type="password" autoComplete="current-password" value={form.password}
               onChange={set("password")} error={errors.password} />
        <button type="submit" disabled={busy}
                className="flex w-full items-center justify-center gap-2 rounded-lg bg-indigo-600 py-2 font-medium hover:bg-indigo-500 disabled:opacity-60">
          {busy ? <Spinner size="sm" /> : null} Log in
        </button>
      </form>
    </AuthCard>
  );
}

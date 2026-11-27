import { useState } from "react";
import { CheckCircle2 } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { userApi } from "../api";
import { getErrorMessage } from "../api/client";
import { Field } from "../components/common/AuthCard";
import ErrorAlert from "../components/common/ErrorAlert";
import Spinner from "../components/common/Spinner";

function Success({ text }) {
  return text ? (
    <p role="status" className="flex items-center gap-2 text-sm text-emerald-300">
      <CheckCircle2 className="h-4 w-4" /> {text}
    </p>
  ) : null;
}

export default function ProfilePage() {
  const { user, setUser } = useAuth();
  const [profile, setProfile] = useState({
    full_name: user.full_name ?? "",
    email: user.email,
    preferred_language: user.preferred_language ?? "",
  });
  const [pw, setPw] = useState({ current: "", next: "", confirm: "" });
  const [state, setState] = useState({ profile: {}, password: {} });

  const saveProfile = async (e) => {
    e.preventDefault();
    setState((s) => ({ ...s, profile: { busy: true } }));
    try {
      const updated = await userApi.update({
        full_name: profile.full_name,
        email: profile.email,
        preferred_language: profile.preferred_language,
      });
      setUser(updated);
      setState((s) => ({ ...s, profile: { ok: "Profile saved" } }));
    } catch (err) {
      setState((s) => ({ ...s, profile: { error: getErrorMessage(err) } }));
    }
  };

  const changePassword = async (e) => {
    e.preventDefault();
    if (pw.next !== pw.confirm) {
      return setState((s) => ({ ...s, password: { error: "New passwords do not match" } }));
    }
    setState((s) => ({ ...s, password: { busy: true } }));
    try {
      await userApi.changePassword(pw.current, pw.next);
      setPw({ current: "", next: "", confirm: "" });
      setState((s) => ({ ...s, password: { ok: "Password changed" } }));
    } catch (err) {
      setState((s) => ({ ...s, password: { error: getErrorMessage(err) } }));
    }
  };

  const btn = "flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium hover:bg-indigo-500 disabled:opacity-50";

  return (
    <div className="h-full overflow-y-auto px-3 py-6 sm:px-6">
      <div className="mx-auto max-w-2xl space-y-6">
        <div>
          <h1 className="text-2xl font-semibold">Profile</h1>
          <p className="mt-1 text-sm text-slate-400">
            @{user.username} · member since {new Date(user.created_at).toLocaleDateString()}
          </p>
        </div>

        <form onSubmit={saveProfile} className="space-y-4 rounded-xl border border-slate-800 bg-slate-900 p-5">
          <h2 className="font-medium">Account details</h2>
          <ErrorAlert message={state.profile.error} />
          <Field label="Full name" value={profile.full_name} maxLength={100}
                 onChange={(e) => setProfile({ ...profile, full_name: e.target.value })} />
          <Field label="Email" type="email" value={profile.email}
                 onChange={(e) => setProfile({ ...profile, email: e.target.value })} />
          <Field label="Preferred programming language" value={profile.preferred_language} maxLength={30}
                 placeholder="e.g. Python" onChange={(e) => setProfile({ ...profile, preferred_language: e.target.value })} />
          <div className="flex items-center gap-4">
            <button className={btn} disabled={state.profile.busy}>{state.profile.busy && <Spinner size="sm" />} Save</button>
            <Success text={state.profile.ok} />
          </div>
        </form>

        <form onSubmit={changePassword} className="space-y-4 rounded-xl border border-slate-800 bg-slate-900 p-5">
          <h2 className="font-medium">Change password</h2>
          <ErrorAlert message={state.password.error} />
          <Field label="Current password" type="password" autoComplete="current-password" value={pw.current}
                 onChange={(e) => setPw({ ...pw, current: e.target.value })} required />
          <Field label="New password" type="password" autoComplete="new-password" value={pw.next}
                 onChange={(e) => setPw({ ...pw, next: e.target.value })} required minLength={8} />
          <Field label="Confirm new password" type="password" autoComplete="new-password" value={pw.confirm}
                 onChange={(e) => setPw({ ...pw, confirm: e.target.value })} required />
          <div className="flex items-center gap-4">
            <button className={btn} disabled={state.password.busy}>{state.password.busy && <Spinner size="sm" />} Update password</button>
            <Success text={state.password.ok} />
          </div>
        </form>
      </div>
    </div>
  );
}

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { authApi, userApi } from "../api";
import { TOKEN_KEY } from "../api/client";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  // "loading" while we validate a stored token on first load
  const [status, setStatus] = useState(() =>
    localStorage.getItem(TOKEN_KEY) ? "loading" : "anonymous"
  );

  const clear = useCallback(() => {
    localStorage.removeItem(TOKEN_KEY);
    setUser(null);
    setStatus("anonymous");
  }, []);

  // Validate a stored token once on start-up.
  useEffect(() => {
    if (status !== "loading") return;
    userApi
      .me()
      .then((u) => {
        setUser(u);
        setStatus("authenticated");
      })
      .catch(clear);
  }, [status, clear]);

  // The Axios interceptor fires this when any call returns 401.
  useEffect(() => {
    window.addEventListener("auth:expired", clear);
    return () => window.removeEventListener("auth:expired", clear);
  }, [clear]);

  const login = useCallback(async (username, password) => {
    const data = await authApi.login(username, password);
    localStorage.setItem(TOKEN_KEY, data.access_token);
    setUser(data.user);
    setStatus("authenticated");
    return data.user;
  }, []);

  const register = useCallback(
    async (form) => {
      await authApi.register(form);
      return login(form.username, form.password);
    },
    [login]
  );

  const logout = useCallback(async () => {
    try {
      await authApi.logout(); // revokes the token server-side
    } catch {
      /* token may already be invalid — log out locally anyway */
    }
    clear();
  }, [clear]);

  const value = useMemo(
    () => ({ user, status, isAuthenticated: status === "authenticated", login, register, logout, setUser }),
    [user, status, login, register, logout]
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside <AuthProvider>");
  return ctx;
}

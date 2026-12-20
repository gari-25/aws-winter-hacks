import {
  useCallback,
  useEffect,
  useMemo,
  useState,
} from "react";
import { AuthContext } from "./context";
import {
  configureAuth,
  getSessionUser,
  isAuthConfigured,
  loginUser,
  logoutUser,
  onUnauthorized,
} from "../services/auth";

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(() => isAuthConfigured());

  const configured = isAuthConfigured();

  const refreshSession = useCallback(async () => {
    const sessionUser = await getSessionUser();
    setUser(sessionUser);
    return sessionUser;
  }, []);

  useEffect(() => {
    if (!configured) {
      return;
    }

    configureAuth();

    let cancelled = false;

    (async () => {
      try {
        await refreshSession();
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    })();

    return () => {
      cancelled = true;
    };
  }, [configured, refreshSession]);

  // Sign out automatically when the API reports an expired/invalid token.
  useEffect(() => {
    if (!configured) {
      return undefined;
    }

    return onUnauthorized(() => {
      logoutUser().finally(() => setUser(null));
    });
  }, [configured]);

  const login = useCallback(
    async (email, password) => {
      const result = await loginUser(email, password);
      if (result.signedIn) {
        await refreshSession();
      }
      return result;
    },
    [refreshSession]
  );

  const logout = useCallback(async () => {
    await logoutUser();
    setUser(null);
  }, []);

  const value = useMemo(
    () => ({
      configured,
      loading,
      user,
      login,
      logout,
      refreshSession,
    }),
    [configured, loading, user, login, logout, refreshSession]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

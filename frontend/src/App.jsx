import { useCallback, useEffect, useState } from "react";
import { api, getToken, setToken } from "./api.js";
import AuthForm from "./components/AuthForm.jsx";
import Dashboard from "./components/Dashboard.jsx";

export default function App() {
  const [user, setUser] = useState(null);
  const [checking, setChecking] = useState(Boolean(getToken()));

  const logout = useCallback(() => {
    setToken(null);
    setUser(null);
  }, []);

  // If a token is saved from an earlier visit, check that it is still valid.
  useEffect(() => {
    if (!getToken()) return;
    api
      .me()
      .then(setUser)
      .catch(() => setToken(null))
      .finally(() => setChecking(false));
  }, []);

  async function handleAuth(mode, email, password) {
    if (mode === "register") {
      await api.register(email, password);
    }
    const { access_token } = await api.login(email, password);
    setToken(access_token);
    setUser(await api.me());
  }

  if (checking) return <p className="center-note">Loading...</p>;

  return (
    <div className="app">
      <header className="topbar">
        <h1>TaskFlow</h1>
        {user && (
          <div className="topbar-right">
            <span>{user.email}</span>
            <button className="btn btn-ghost" onClick={logout}>Log out</button>
          </div>
        )}
      </header>
      <main>
        {user ? <Dashboard onLogout={logout} /> : <AuthForm onSubmit={handleAuth} />}
      </main>
    </div>
  );
}

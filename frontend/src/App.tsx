import { useEffect, useState } from "react";
import { Header } from "./components/Header";
import { SessionBar } from "./components/SessionBar";
import { CoordinatorPage } from "./pages/CoordinatorPage";
import { VolunteerPage } from "./pages/VolunteerPage";
import { local, setToken } from "./services/api";

export function App() {
  const [field, setField] = useState(true);
  const [online, setOnline] = useState(navigator.onLine);
  const [signed, setSigned] = useState(false);
  const [issue, setIssue] = useState("");
  const [ready, setReady] = useState(false);

  useEffect(() => {
    const connectivity = () => setOnline(navigator.onLine);
    window.addEventListener("online", connectivity);
    window.addEventListener("offline", connectivity);
    if (import.meta.env.PROD && "serviceWorker" in navigator) {
      navigator.serviceWorker
        .register("/sw.js")
        .then(() => navigator.serviceWorker.ready)
        .then(() => setReady(true))
        .catch(() =>
          setIssue("Offline reload unavailable. Keep this tab open."),
        );
    }
    return () => {
      window.removeEventListener("online", connectivity);
      window.removeEventListener("offline", connectivity);
    };
  }, []);

  useEffect(() => {
    let active = true;
    if (local && online) {
      setSigned(false);
      setIssue("");
      const role = field ? "volunteer" : "coordinator";
      fetch("/demo-session/" + role, {
        method: "POST",
        headers: { "X-Demo": "local" },
        cache: "no-store",
      })
        .then((r) => {
          if (!r.ok) throw Error("Demo unavailable.");
          return r.json();
        })
        .then((data) => {
          if (active) {
            setToken(data.token);
            setSigned(true);
          }
        })
        .catch(() => {
          if (active) setIssue("Demo session unavailable. Reload to retry.");
        });
    }
    return () => {
      active = false;
    };
  }, [field, online]);

  function switchView(next: boolean) {
    if (next === field) return;
    if (local) {
      setSigned(false);
      setToken("");
    }
    setField(next);
  }

  return (
    <>
      <Header field={field} online={online} onSwitchView={switchView} />
      <main>
        <SessionBar
          local={local}
          signed={signed}
          onSignIn={(value) => {
            setToken(value);
            setSigned(true);
          }}
          onSignOut={() => {
            setToken("");
            setSigned(false);
          }}
        />
        {issue && <p role="alert">{issue}</p>}
        {field ? (
          <VolunteerPage online={online} signed={signed} />
        ) : (
          <CoordinatorPage
            key={String(signed)}
            signed={signed}
            online={online}
          />
        )}
        <footer>
          {ready ? "Offline shell ready" : "Offline shell not ready"} ·
          Synthetic exercise only. This app does not dispatch emergency help.
        </footer>
      </main>
    </>
  );
}

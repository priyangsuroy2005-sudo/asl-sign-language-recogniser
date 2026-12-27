import { useCallback, useRef, useState } from "react";
import Home from "./pages/Home.jsx";
import Recognise from "./pages/Recognise.jsx";
import Library from "./pages/Library.jsx";
import History from "./pages/History.jsx";

const PAGES = [
  { id: "home", label: "Home" },
  { id: "recognise", label: "Recognise" },
  { id: "library", label: "Sign Library" },
  { id: "history", label: "History" },
];

export default function App() {
  const [page, setPage] = useState("home");
  const [toast, setToast] = useState({ message: "", visible: false });
  const toastTimer = useRef(null);

  const showToast = useCallback((message) => {
    setToast({ message, visible: true });
    clearTimeout(toastTimer.current);
    toastTimer.current = setTimeout(() => setToast((t) => ({ ...t, visible: false })), 2000);
  }, []);

  return (
    <>
      <aside className="sidebar">
        <h1 className="app-title">ASL Recogniser</h1>
        <nav>
          {PAGES.map((p) => (
            <button
              key={p.id}
              className={`nav-btn ${page === p.id ? "active" : ""}`}
              onClick={() => setPage(p.id)}
            >
              {p.label}
            </button>
          ))}
        </nav>
      </aside>

      {/* Only the active page is rendered. Leaving Recognise unmounts it,
          and its cleanup stops the camera. */}
      <main>
        {page === "home" && <Home goTo={setPage} />}
        {page === "recognise" && <Recognise showToast={showToast} />}
        {page === "library" && <Library showToast={showToast} />}
        {page === "history" && <History showToast={showToast} />}
      </main>

      <div className={`toast ${toast.visible ? "show" : ""}`}>{toast.message}</div>
    </>
  );
}

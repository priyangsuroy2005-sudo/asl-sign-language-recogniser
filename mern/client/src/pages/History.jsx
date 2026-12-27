import { useCallback, useEffect, useState } from "react";
import { api, formatTime } from "../api.js";

export default function History({ showToast }) {
  const [tab, setTab] = useState("sentences");
  const [sentences, setSentences] = useState([]);
  const [log, setLog] = useState([]);

  const load = useCallback(async () => {
    try {
      const [s, l] = await Promise.all([api("GET", "/api/sentences"), api("GET", "/api/history")]);
      setSentences(s);
      setLog(l);
    } catch (e) {
      showToast(e.message);
    }
  }, [showToast]);

  useEffect(() => { load(); }, [load]);

  async function deleteSentence(s) {
    if (!confirm(`Delete "${s.text}"?`)) return;
    try {
      await api("DELETE", `/api/sentences/${s.id}`);
    } catch (e) {
      showToast(e.message);
    }
    load();
  }

  async function clearLog() {
    if (!confirm("Delete the entire recognition log?")) return;
    try {
      await api("DELETE", "/api/history");
    } catch (e) {
      showToast(e.message);
    }
    load();
  }

  const speak = (s) => api("POST", `/api/sentences/${s.id}/speak`).catch((e) => showToast(e.message));

  return (
    <section>
      <h2>History</h2>
      <div className="tabs">
        <button className={`tab ${tab === "sentences" ? "active" : ""}`} onClick={() => setTab("sentences")}>
          Saved Sentences
        </button>
        <button className={`tab ${tab === "log" ? "active" : ""}`} onClick={() => setTab("log")}>
          Recognition Log
        </button>
      </div>

      {tab === "sentences" && (
        <table>
          <thead><tr><th>Sentence</th><th>Saved at</th><th></th></tr></thead>
          <tbody>
            {sentences.length === 0 && (
              <tr><td colSpan={3} className="muted">No saved sentences yet</td></tr>
            )}
            {sentences.map((s) => (
              <tr key={s.id}>
                <td>{s.text}</td>
                <td>{formatTime(s.created_at)}</td>
                <td className="row-actions">
                  <button onClick={() => speak(s)}>Speak</button>
                  <button onClick={() => deleteSentence(s)}>Delete</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      {tab === "log" && (
        <>
          <button onClick={clearLog} disabled={log.length === 0}>Clear History</button>
          <table>
            <thead><tr><th>Sign</th><th>Confidence</th><th>Time</th></tr></thead>
            <tbody>
              {log.length === 0 && <tr><td colSpan={3} className="muted">No recognitions yet</td></tr>}
              {log.map((row) => (
                <tr key={row.id}>
                  <td>{row.label}</td>
                  <td>{Math.round(row.confidence * 100)}%</td>
                  <td>{formatTime(row.created_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}
    </section>
  );
}

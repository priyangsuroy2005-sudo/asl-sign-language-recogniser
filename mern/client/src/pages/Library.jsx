import { useEffect, useState } from "react";
import { api } from "../api.js";

export default function Library({ showToast }) {
  const [signs, setSigns] = useState([]);
  const [query, setQuery] = useState("");

  useEffect(() => {
    api("GET", "/api/signs").then(setSigns).catch((e) => showToast(e.message));
  }, [showToast]);

  // One character matches a letter exactly; longer text searches the descriptions.
  const q = query.trim().toLowerCase();
  const visible = signs.filter((s) => {
    if (!q) return true;
    if (q.length === 1) return s.label.toLowerCase() === q;
    return s.description.toLowerCase().includes(q);
  });

  return (
    <section>
      <h2>Sign Library</h2>
      <input
        type="text"
        placeholder="Search a letter, or a word like 'thumb'..."
        value={query}
        onChange={(e) => setQuery(e.target.value)}
      />
      <div className="cards">
        {visible.map((s) => (
          <div className="card" key={s.label}>
            <div className="card-letter">{s.label}</div>
            <div className="tag">{s.type}</div>
            <p>{s.description}</p>
          </div>
        ))}
      </div>
      {signs.length > 0 && visible.length === 0 && <p className="muted">No signs match "{query}".</p>}
    </section>
  );
}

export default function Home({ goTo }) {
  return (
    <section className="hero">
      <h2>Sign Language Recognition</h2>
      <p className="subtitle">Sign ASL letters at your webcam and turn them into text and speech.</p>
      <p className="muted">24 static letters • J and Z with motion • Text-to-speech • Saved history</p>
      <div className="row">
        <button className="primary" onClick={() => goTo("recognise")}>Start Recognising</button>
        <button onClick={() => goTo("library")}>Open Sign Library</button>
        <button onClick={() => goTo("history")}>View History</button>
      </div>
      <p className="muted tips">
        Tips: hold a static sign steady until the green bar fills. Drop or relax your hand to type
        the same letter twice. For J and Z, draw the motion in one smooth movement.
      </p>
    </section>
  );
}

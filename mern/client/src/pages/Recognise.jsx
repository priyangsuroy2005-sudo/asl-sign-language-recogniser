import { useCallback, useEffect, useRef, useState } from "react";
import { api, sleep } from "../api.js";

const EMPTY = { letter: null, confidence: 0, progress: 0, text: "", moving: false };

export default function Recognise({ showToast }) {
  const [cameraOn, setCameraOn] = useState(false);
  const [state, setState] = useState(EMPTY);
  const [videoUrl, setVideoUrl] = useState(null);
  const cameraOnRef = useRef(false);   // read inside cleanup / event handlers
  const lastText = useRef(null);       // null = first poll, don't toast existing text

  const stopCamera = useCallback(async (quiet = false) => {
    cameraOnRef.current = false;
    setCameraOn(false);
    setVideoUrl(null);
    setState((s) => ({ ...EMPTY, text: s.text }));  // keep the text on screen
    try {
      await api("POST", "/api/camera/stop");
    } catch (e) {
      if (!quiet) showToast(e.message);
    }
  }, [showToast]);

  async function startCamera() {
    try {
      await api("POST", "/api/camera/start");
    } catch (e) {
      showToast(e.message);
      return;
    }
    cameraOnRef.current = true;
    lastText.current = null;
    setCameraOn(true);
    setVideoUrl(`/video?t=${Date.now()}`);  // unique URL so the browser never reuses an old stream
  }

  // Show text kept from an earlier session when the page opens.
  useEffect(() => {
    api("GET", "/api/state").then((s) => setState((old) => ({ ...old, text: s.text }))).catch(() => {});
  }, []);

  // Poll the engine state ~10 times a second while the camera is on.
  // Each request waits for the previous one, so requests never pile up.
  useEffect(() => {
    if (!cameraOn) return;
    let active = true;
    (async () => {
      while (active) {
        try {
          const s = await api("GET", "/api/state");
          if (!active) break;
          if (s.error) {
            showToast(s.error);
            stopCamera(true);
            break;
          }
          if (lastText.current !== null && s.text.length > lastText.current.length) {
            const typed = s.text.slice(-1);
            showToast(typed === " " ? "Typed: space" : `Typed: ${typed}`);
          }
          lastText.current = s.text;
          setState(s);
        } catch {
          // a missed poll is fine; try again next time
        }
        await sleep(100);
      }
    })();
    return () => { active = false; };
  }, [cameraOn, showToast, stopCamera]);

  // Release the webcam when leaving the page or closing the tab.
  useEffect(() => {
    const onUnload = () => {
      if (cameraOnRef.current) navigator.sendBeacon("/api/camera/stop");
    };
    window.addEventListener("beforeunload", onUnload);
    return () => {
      window.removeEventListener("beforeunload", onUnload);
      if (cameraOnRef.current) {
        cameraOnRef.current = false;
        api("POST", "/api/camera/stop").catch(() => {});
      }
    };
  }, []);

  const call = (method, url) => api(method, url).catch((e) => showToast(e.message));

  async function saveSentence() {
    try {
      await api("POST", "/api/sentences");
      showToast("Sentence saved");
    } catch (e) {
      showToast(e.message);
    }
  }

  const hasText = state.text.trim().length > 0;
  let prediction = "–";
  if (cameraOn) {
    prediction = state.letter ? `${state.letter}  ${Math.round(state.confidence * 100)}%` : "No hand";
  }

  return (
    <div className="recognise-layout">
      <div className="video-box">
        <span className="video-placeholder">{cameraOn ? "Starting camera..." : "Camera is off"}</span>
        {videoUrl && (
          <img
            className="video"
            src={videoUrl}
            alt="Webcam"
            onError={() => {
              // The stream dropped (e.g. it was requested before the first frame). Retry while the camera is on.
              setTimeout(() => {
                if (cameraOnRef.current) setVideoUrl(`/video?t=${Date.now()}`);
              }, 1000);
            }}
          />
        )}
      </div>

      <div className="side-panel">
        <p className="muted">Current sign</p>
        <p className="prediction">{prediction}</p>
        <div className="bar"><div className="hold-bar" style={{ width: `${state.progress * 100}%` }} /></div>
        <p className="muted">{state.moving ? "Moving" : "Hand still"}</p>

        <p className="muted">Text</p>
        {/* React escapes text automatically, so typed text can never run as HTML (no XSS). */}
        <div className={`text-output ${hasText ? "" : "placeholder"}`}>
          {state.text || "Your text will appear here"}
        </div>

        <div className="action-grid">
          <button disabled={!cameraOn} onClick={() => call("POST", "/api/text/space")}>Space</button>
          <button disabled={!cameraOn} onClick={() => call("POST", "/api/text/delete")}>Delete</button>
          <button disabled={!cameraOn} onClick={() => call("POST", "/api/text/clear")}>Clear</button>
          <button disabled={!hasText} onClick={saveSentence}>Save Sentence</button>
          <button disabled={!hasText} onClick={() => call("POST", "/api/speak")}>Speak</button>
          <button onClick={() => call("POST", "/api/speak/stop")}>Stop Speech</button>
        </div>

        <button className="primary wide" onClick={() => (cameraOn ? stopCamera() : startCamera())}>
          {cameraOn ? "Stop Camera" : "Start Camera"}
        </button>
      </div>
    </div>
  );
}

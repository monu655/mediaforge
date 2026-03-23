import { useState, useRef } from "react";

const API_BASE = "";

const OPERATIONS = [
  {
    id: "thumbnail",
    label: "Thumbnail",
    icon: "🖼️",
    desc: "Extract a frame at ~2 seconds",
  },
  {
    id: "compress",
    label: "Compress Video",
    icon: "📦",
    desc: "Reduce video size with H.264",
  },
  {
    id: "extract_audio",
    label: "Extract Audio",
    icon: "🎵",
    desc: "Pull audio as MP3 (192 kbps)",
  },
];

export default function App() {
  const [url, setUrl] = useState("");
  const [operation, setOperation] = useState("thumbnail");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [progress, setProgress] = useState(0);
  const timerRef = useRef(null);

  const startFakeProgress = () => {
    setProgress(0);
    let val = 0;
    timerRef.current = setInterval(() => {
      val += Math.random() * 8;
      if (val >= 90) val = 90;
      setProgress(Math.round(val));
    }, 400);
  };

  const stopFakeProgress = (success) => {
    clearInterval(timerRef.current);
    setProgress(success ? 100 : 0);
  };

  const handleSubmit = async () => {
    if (!url.trim()) return;
    setResult(null);
    setLoading(true);
    startFakeProgress();

    try {
      const res = await fetch(`/process`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url: url.trim(), operation }),
      });

      const data = await res.json();
      stopFakeProgress(data.status === "success");
      setResult(data);
    } catch (err) {
      stopFakeProgress(false);
      setResult({ status: "error", message: `Network error: ${err.message}` });
    } finally {
      setLoading(false);
    }
  };

  const outputUrl = result?.output ? `http://localhost:8000${result.output}` : null;

  return (
    <div className="app">
      <header>
        <div className="logo">
          <span className="logo-icon">⚡</span>
          <span className="logo-text">MediaForge</span>
        </div>
        <p className="tagline">FFmpeg-powered media processing in the cloud</p>
      </header>

      <main>
        <div className="card">
          <div className="field">
            <label>Media URL</label>
            <input
              type="url"
              placeholder="https://example.com/video.mp4"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleSubmit()}
              disabled={loading}
            />
          </div>

          <div className="field">
            <label>Operation</label>
            <div className="ops-grid">
              {OPERATIONS.map((op) => (
                <button
                  key={op.id}
                  className={`op-btn ${operation === op.id ? "active" : ""}`}
                  onClick={() => setOperation(op.id)}
                  disabled={loading}
                >
                  <span className="op-icon">{op.icon}</span>
                  <span className="op-label">{op.label}</span>
                  <span className="op-desc">{op.desc}</span>
                </button>
              ))}
            </div>
          </div>

          <button
            className="submit-btn"
            onClick={handleSubmit}
            disabled={loading || !url.trim()}
          >
            {loading ? (
              <span className="spinner-wrap">
                <span className="spinner" />
                Processing…
              </span>
            ) : (
              "Process Media"
            )}
          </button>

          {loading && (
            <div className="progress-wrap">
              <div className="progress-bar" style={{ width: `${progress}%` }} />
              <span className="progress-label">{progress}%</span>
            </div>
          )}
        </div>

        {result && (
          <div className={`result-card ${result.status}`}>
            {result.status === "error" ? (
              <div className="error-box">
                <span className="result-icon">❌</span>
                <div>
                  <strong>Processing failed</strong>
                  <p>{result.message}</p>
                </div>
              </div>
            ) : (
              <div className="success-box">
                <div className="result-header">
                  <span className="result-icon">✅</span>
                  <strong>Processing complete!</strong>
                </div>

                {operation === "thumbnail" && outputUrl && (
                  <div className="media-preview">
                    <img src={outputUrl} alt="Extracted thumbnail" />
                    <a href={outputUrl} download className="dl-btn">
                      ⬇ Download Thumbnail
                    </a>
                  </div>
                )}

                {operation === "compress" && outputUrl && (
                  <div className="media-preview">
                    <video controls>
                      <source src={outputUrl} type="video/mp4" />
                      Your browser does not support the video tag.
                    </video>
                    <a href={outputUrl} download className="dl-btn">
                      ⬇ Download Compressed Video
                    </a>
                  </div>
                )}

                {operation === "extract_audio" && outputUrl && (
                  <div className="media-preview audio-preview">
                    <div className="audio-visual">🎵</div>
                    <audio controls>
                      <source src={outputUrl} type="audio/mpeg" />
                      Your browser does not support audio playback.
                    </audio>
                    <a href={outputUrl} download className="dl-btn">
                      ⬇ Download MP3
                    </a>
                  </div>
                )}
              </div>
            )}
          </div>
        )}
      </main>

      <footer>
        Built with FastAPI + FFmpeg + React &nbsp;·&nbsp; subprocess-powered media processing
      </footer>
    </div>
  );
}
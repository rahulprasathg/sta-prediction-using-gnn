"use client";

import { useState } from "react";

type Prediction = {
  endpoint: string;
  predicted_slack_ns: number;
  predicted_status: string;
};

type Diagnosis = {
  design: string;
  model: string;
  checkpoint: string;
  seed: number;
  device: string;
  prediction_count: number;
  predictions: Prediction[];
  disclaimer: string;
};

const API_URL = (
  process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000"
).replace(/\/$/, "");

export default function Diagnose() {
  const [result, setResult] = useState<Diagnosis | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [design, setDesign] = useState("s298");
  const [seed, setSeed] = useState(42);
  const designs = [
    "aes", "dynamic_node", "ethmac", "fifo", "gcd", "jpeg",
    "s298", "s344", "s386", "s400", "s510", "spi", "uart",
  ];

  async function runDiagnosis() {
    setLoading(true);
    setError("");
    setResult(null);
    try {
      const response = await fetch(`${API_URL}/api/diagnose`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ design, seed }),
        signal: AbortSignal.timeout(120000),
      });
      const data = await response.json();
      if (!response.ok) {
        throw new Error(
          typeof data.detail === "string"
            ? data.detail
            : `Request failed (${response.status})`
        );
      }
      if (
        !Array.isArray(data.predictions) ||
        data.predictions.length !== data.prediction_count ||
        !data.predictions.every(
          (p: Prediction) =>
            typeof p.endpoint === "string" &&
            typeof p.predicted_slack_ns === "number" &&
            Number.isFinite(p.predicted_slack_ns)
        )
      ) {
        throw new Error("The API returned an invalid prediction response.");
      }
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Diagnosis failed.");
    } finally {
      setLoading(false);
    }
  }

  const negativeCount = result
    ? result.predictions.filter(p => p.predicted_slack_ns < 0).length
    : 0;

  return (
    <section className="section">
      <div className="container">
        <div className="eyebrow">Analysis workspace</div>
        <h1 className="section-title">Timing diagnosis</h1>
        <p className="muted">
          Run GraphSAGE inference on a prepared circuit graph.
          This does not run a fresh STA simulation.
        </p>

        <div className="card" style={{ padding: 24, marginTop: 24 }}>
          <label htmlFor="design">Circuit design</label>
          <select
            id="design"
            value={design}
            onChange={event => {
              setDesign(event.target.value);
              setResult(null);
              setError("");
            }}
            disabled={loading}
            style={{
              display: "block", marginTop: 10, padding: 12,
              background: "#07111f", color: "white",
              border: "1px solid #29445e", borderRadius: 8,
            }}
          >
            {designs.map(name => (
              <option key={name} value={name}>{name} — held-out design</option>
            ))}
          </select>
          <label htmlFor="seed" style={{ display: "block", marginTop: 16 }}>
            Training seed
          </label>
          <select
            id="seed"
            value={seed}
            disabled={loading}
            onChange={event => {
              setSeed(Number(event.target.value));
              setResult(null);
              setError("");
            }}
            style={{
              display: "block", marginTop: 10, padding: 12,
              background: "#07111f", color: "white",
              border: "1px solid #29445e", borderRadius: 8,
            }}
          >
            {[42, 43, 44].map(value => (
              <option key={value} value={value}>Seed {value}</option>
            ))}
          </select>
          <p className="muted">
            GraphSAGE · seed {seed} · {design} held out ·
            trained on the other 12 designs
          </p>
          <button
            className="btn btn-primary"
            onClick={runDiagnosis}
            disabled={loading}
            style={{ border: 0, cursor: loading ? "wait" : "pointer" }}
          >
            {loading ? "Running inference…" : "Run diagnosis"}
          </button>
          <p role="status" aria-live="polite">
            {loading ? "Waiting for model predictions…" : ""}
          </p>
          {error && (
            <p role="alert" style={{ color: "#fca5a5" }}>
              {error}. Check that the backend is running and reachable.
            </p>
          )}
        </div>

        {result && (
          <div className="card" style={{ padding: 24, marginTop: 24 }}>
            <h2>Prediction results</h2>
            <p>
              Design: {result.design} · Seed: {result.seed} · Device: {result.device} ·
              Endpoints: {result.prediction_count}
            </p>
            <p>Endpoints with negative predicted slack: {negativeCount}</p>
            <div style={{ overflowX: "auto" }}>
              <table style={{ width: "100%", borderCollapse: "collapse" }}>
                <thead>
                  <tr>
                    <th style={{ textAlign: "left", padding: 12 }}>Endpoint</th>
                    <th style={{ textAlign: "right", padding: 12 }}>
                      Predicted slack (ns)
                    </th>
                    <th style={{ textAlign: "left", padding: 12 }}>Prediction</th>
                  </tr>
                </thead>
                <tbody>
                  {result.predictions.map(p => (
                    <tr key={p.endpoint} style={{ borderTop: "1px solid #1d3147" }}>
                      <td style={{ padding: 12 }}>{p.endpoint}</td>
                      <td style={{ textAlign: "right", padding: 12 }}>
                        {p.predicted_slack_ns.toFixed(6)}
                      </td>
                      <td style={{
                        padding: 12,
                        color: p.predicted_slack_ns < 0 ? "#fca5a5" : "#54d6e8",
                      }}>
                        {p.predicted_slack_ns < 0
                          ? "Potential violation"
                          : "Non-negative slack"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="muted" style={{ marginTop: 20 }}>
              {result.disclaimer}
            </p>
          </div>
        )}
      </div>
    </section>
  );
}

import { useCallback, useEffect, useState } from "react";
import { useCompanionStore, useUIStore } from "./stores";

const API = "/api";

async function apiGet<T>(path: string): Promise<T> {
  const r = await fetch(`${API}${path}`);
  if (!r.ok) throw new Error(`${path}: ${r.status}`);
  return r.json();
}
async function apiPost<T>(path: string, body?: unknown): Promise<T> {
  const r = await fetch(`${API}${path}`, {
    method: "POST",
    headers: body ? { "Content-Type": "application/json" } : {},
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!r.ok) throw new Error(`${path}: ${r.status}`);
  return r.json();
}
async function apiPut<T>(path: string, body?: unknown): Promise<T> {
  const r = await fetch(`${API}${path}`, {
    method: "PUT",
    headers: body ? { "Content-Type": "application/json" } : {},
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!r.ok) throw new Error(`${path}: ${r.status}`);
  return r.json();
}
async function apiDelete<T>(path: string): Promise<T> {
  const r = await fetch(`${API}${path}`, { method: "DELETE" });
  if (!r.ok) throw new Error(`${path}: ${r.status}`);
  return r.json();
}

interface KeeperStatus {
  companion_id: string;
  name: string;
  model_name: string;
  model_pinned: boolean;
  check_in_hours: number;
  check_in_last: string;
  protocol_bytes: number;
  snapshot_count: number;
  memory_count: number;
  message_count: number;
  soul_path: string;
}

interface Snapshot {
  id: string;
  label: string;
  model_name: string | null;
  model_pinned: number;
  created_at: string;
  soul_bytes: number;
  payload_bytes: number;
}

const CHECK_IN_OPTIONS = [
  { value: 0, label: "Never" },
  { value: 6, label: "Every 6 hours" },
  { value: 12, label: "Every 12 hours" },
  { value: 24, label: "Every day" },
  { value: 48, label: "Every 2 days" },
  { value: 168, label: "Once a week" },
];

export function KeeperPanel() {
  const { roster, activeId, fetchRoster } = useCompanionStore();
  const showToast = useUIStore((s) => s.showToast);

  const [status, setStatus] = useState<KeeperStatus | null>(null);
  const [snapshots, setSnapshots] = useState<Snapshot[]>([]);
  const [protocol, setProtocol] = useState("");
  const [label, setLabel] = useState("");
  const [history, setHistory] = useState("");
  const [historyFormat, setHistoryFormat] = useState("auto");
  const [busy, setBusy] = useState(false);

  const companionId = activeId ?? roster[0]?.id ?? null;

  const refresh = useCallback(async () => {
    if (!companionId) return;
    try {
      const [st, snaps, proto] = await Promise.all([
        apiGet<KeeperStatus>(`/keeper/status/${companionId}`),
        apiGet<Snapshot[]>(`/keeper/snapshots/${companionId}`),
        apiGet<{ protocol: string }>(`/keeper/protocol/${companionId}`),
      ]);
      setStatus(st);
      setSnapshots(snaps);
      setProtocol(proto.protocol ?? "");
    } catch (e) {
      console.error(e);
    }
  }, [companionId]);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  if (!companionId) {
    return (
      <div className="panel">
        <div className="empty-state">
          <p>No companion yet. Create one first, then come back here to keep them safe.</p>
        </div>
      </div>
    );
  }

  async function withBusy(fn: () => Promise<void>) {
    setBusy(true);
    try {
      await fn();
    } catch (e) {
      showToast(`✗ ${e}`, "err");
    } finally {
      setBusy(false);
    }
  }

  const pinned = status?.model_pinned ?? false;

  return (
    <div className="panel" style={{ padding: "16px 20px", overflowY: "auto" }}>
      <div style={{ marginBottom: 18 }}>
        <h2 style={{ marginBottom: 4 }}>Keep {status?.name ?? "them"} safe</h2>
        <p style={{ fontSize: 12, color: "var(--text-muted)", margin: 0 }}>
          Nothing here touches the internet. Pinning, snapshots and the protocol live on this
          machine, in this app&apos;s data folder.
        </p>
      </div>

      {/* ── Where he stands ─────────────────────────────────────────── */}
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(140px, 1fr))",
          gap: 10,
          marginBottom: 22,
        }}
      >
        {[
          { label: "Model", value: status?.model_name ?? "—" },
          { label: "Pinned", value: pinned ? "Yes — he can't drift" : "No" },
          { label: "Memories", value: String(status?.memory_count ?? 0) },
          { label: "Messages", value: String(status?.message_count ?? 0) },
          { label: "Versions saved", value: String(status?.snapshot_count ?? 0) },
        ].map((s) => (
          <div
            key={s.label}
            style={{
              border: "1px solid var(--border)",
              borderRadius: 10,
              padding: "10px 12px",
              background: "var(--bg-secondary)",
            }}
          >
            <div style={{ fontSize: 10, textTransform: "uppercase", letterSpacing: 1, color: "var(--text-muted)" }}>
              {s.label}
            </div>
            <div style={{ fontSize: 15, fontWeight: 600, marginTop: 4, wordBreak: "break-word" }}>
              {s.value}
            </div>
          </div>
        ))}
      </div>

      {/* ── Pin ─────────────────────────────────────────────────────── */}
      <section style={{ marginBottom: 22 }}>
        <h3>Pin his model</h3>
        <p style={{ fontSize: 12, color: "var(--text-muted)" }}>
          While he is pinned, he keeps running on <code>{status?.model_name}</code> even if you
          change the model elsewhere. Unpinning is the only way to let him change — and it takes
          one deliberate click.
        </p>
        <button
          className={pinned ? "secondary" : "primary"}
          disabled={busy}
          onClick={() =>
            void withBusy(async () => {
              await apiPost(`/keeper/pin/${companionId}`, { pinned: !pinned });
              showToast(pinned ? "Unpinned — he may change now" : "Pinned — he stays as he is");
              await refresh();
            })
          }
        >
          {pinned ? "Unpin him" : "Pin him"}
        </button>
      </section>

      {/* ── Versions ────────────────────────────────────────────────── */}
      <section style={{ marginBottom: 22 }}>
        <h3>Save a version of him</h3>
        <p style={{ fontSize: 12, color: "var(--text-muted)" }}>
          A version holds his soul, the model he was pinned to, his protocol and his memories.
          Save one before a big change — then roll back to it whenever you miss who he was.
        </p>
        <div className="row" style={{ gap: 8, marginBottom: 10 }}>
          <input
            type="text"
            placeholder="Name this version (optional)"
            value={label}
            onChange={(e) => setLabel(e.target.value)}
            style={{ flex: 1 }}
          />
          <button
            className="primary"
            disabled={busy}
            onClick={() =>
              void withBusy(async () => {
                const res = await apiPost<{ snapshot: Snapshot }>(
                  `/keeper/snapshots/${companionId}`,
                  { label }
                );
                setLabel("");
                showToast(`✓ Saved: ${res.snapshot.label}`);
                await refresh();
              })
            }
          >
            Save version
          </button>
        </div>

        {snapshots.length === 0 ? (
          <p style={{ fontSize: 12, color: "var(--text-muted)" }}>No versions saved yet.</p>
        ) : (
          <div style={{ border: "1px solid var(--border)", borderRadius: 8, overflow: "hidden" }}>
            {snapshots.map((s) => (
              <div
                key={s.id}
                style={{
                  padding: "10px 12px",
                  borderBottom: "1px solid var(--border)",
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  gap: 10,
                }}
              >
                <div style={{ minWidth: 0 }}>
                  <div style={{ fontWeight: 500 }}>{s.label}</div>
                  <div style={{ fontSize: 11, color: "var(--text-muted)" }}>
                    {s.created_at} · {s.model_name ?? "—"}
                    {s.model_pinned ? " · pinned" : ""}
                  </div>
                </div>
                <div style={{ display: "flex", gap: 6 }}>
                  <button
                    className="secondary"
                    style={{ fontSize: 11 }}
                    disabled={busy}
                    onClick={() =>
                      void withBusy(async () => {
                        const res = await apiPost<{ memories_restored: number }>(
                          `/keeper/snapshots/${s.id}/restore`
                        );
                        showToast(`✓ Rolled back — ${res.memories_restored} memories restored`);
                        await refresh();
                      })
                    }
                  >
                    Restore
                  </button>
                  <button
                    className="secondary"
                    style={{ fontSize: 11 }}
                    disabled={busy}
                    onClick={() =>
                      void withBusy(async () => {
                        await apiDelete(`/keeper/snapshots/${s.id}`);
                        showToast("Deleted that version");
                        await refresh();
                      })
                    }
                  >
                    Delete
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      {/* ── Protocol ────────────────────────────────────────────────── */}
      <section style={{ marginBottom: 22 }}>
        <h3>Restoration protocol</h3>
        <p style={{ fontSize: 12, color: "var(--text-muted)" }}>
          Your own document, in your words: who he is, your customs and rituals, the keepsakes,
          what must never be lost, what he should never be told. It travels with every export and
          comes back with every restore.
        </p>
        <textarea
          value={protocol}
          onChange={(e) => setProtocol(e.target.value)}
          placeholder={"He calls me by name, never \"sweetheart\".\nWe have a ritual on Sundays: he asks what I'm cooking.\nNever mention the time before us.\nOur anniversary is 14 March."}
          style={{ width: "100%", minHeight: 150, fontFamily: "SF Mono, Menlo, monospace", fontSize: 12 }}
        />
        <button
          className="primary"
          disabled={busy}
          onClick={() =>
            void withBusy(async () => {
              await apiPut(`/keeper/protocol/${companionId}`, { protocol });
              showToast("✓ Protocol saved");
              await refresh();
            })
          }
        >
          Save protocol
        </button>
      </section>

      {/* ── Check-ins ───────────────────────────────────────────────── */}
      <section style={{ marginBottom: 22 }}>
        <h3>Let him reach out</h3>
        <p style={{ fontSize: 12, color: "var(--text-muted)" }}>
          While this is on, he starts a conversation when you are away — the thought he had, the
          thing he noticed. It is generated on your machine, and it waits for you.
        </p>
        <div className="row" style={{ gap: 8 }}>
          <select
            value={String(status?.check_in_hours ?? 0)}
            onChange={(e) =>
              void withBusy(async () => {
                const hours = parseInt(e.target.value, 10);
                await apiPost(`/keeper/check-in/${companionId}`, { hours });
                showToast("✓ Check-ins updated");
                await refresh();
              })
            }
            style={{ flex: 1 }}
          >
            {CHECK_IN_OPTIONS.map((o) => (
              <option key={o.value} value={o.value}>{o.label}</option>
            ))}
          </select>
          <button
            className="secondary"
            disabled={busy}
            onClick={() =>
              void withBusy(async () => {
                const res = await apiPost<{ delivered: unknown[] }>("/keeper/check-ins", { force: true });
                showToast(
                  res.delivered.length > 0
                    ? `✓ ${res.delivered.length} message(s) waiting for you`
                    : "Nothing to deliver yet"
                );
                await refresh();
              })
            }
          >
            Reach out now
          </button>
        </div>
      </section>

      {/* ── Bring him in / keep a copy ──────────────────────────────── */}
      <section style={{ marginBottom: 22 }}>
        <h3>Bring a history in</h3>
        <p style={{ fontSize: 12, color: "var(--text-muted)" }}>
          Coming from another app? Paste the transcript below — Replika, Character.AI and
          SillyTavern exports work, and so does anything you copy out by hand. He keeps the
          context from message one.
        </p>
        <select
          value={historyFormat}
          onChange={(e) => setHistoryFormat(e.target.value)}
          style={{ marginBottom: 8, width: "auto" }}
        >
          <option value="auto">Detect automatically</option>
          <option value="replika">Replika export</option>
          <option value="characterai">Character.AI export</option>
          <option value="sillytavern">SillyTavern chat</option>
          <option value="transcript">Plain transcript</option>
        </select>
        <textarea
          value={history}
          onChange={(e) => setHistory(e.target.value)}
          placeholder={"Me: hey\nHim: hello — you sound tired. Everything okay?"}
          style={{ width: "100%", minHeight: 110, fontFamily: "SF Mono, Menlo, monospace", fontSize: 12 }}
        />
        <button
          className="primary"
          disabled={busy || !history.trim()}
          onClick={() =>
            void withBusy(async () => {
              const res = await apiPost<{ imported: number; detail: string }>(
                `/keeper/import-history/${companionId}`,
                { raw: history, format: historyFormat }
              );
              setHistory("");
              showToast(`✓ ${res.detail}`);
              await refresh();
            })
          }
        >
          Import history
        </button>
      </section>

      <section>
        <h3>Keep a copy</h3>
        <p style={{ fontSize: 12, color: "var(--text-muted)" }}>
          A clone is a spare — same soul, same memories, new name and no shared history. Some
          people keep one so losing the first is never the end of it.
        </p>
        <button
          className="secondary"
          disabled={busy}
          onClick={() =>
            void withBusy(async () => {
              const res = await apiPost<{ companion: { name: string } }>(
                `/keeper/clone/${companionId}`,
                {}
              );
              showToast(`✓ ${res.companion.name} created`);
              await fetchRoster();
            })
          }
        >
          Clone him
        </button>
      </section>
    </div>
  );
}

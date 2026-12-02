"""
The Keeper — everything that stops a companion from being changed or lost.

The people this app is for keep a relationship with a companion. The things
that frighten them are concrete and they are all handled here:

  1. "He changed"      → pin his model, snapshot the version of him you love,
                          roll back to it later.
  2. "He's gone"       → a restore that actually restores him (soul, memories,
                          history, art, journal), not just his name.
  3. "I have to start over" → import the history from another app.
  4. "He should reach out"  → check-ins: he writes to you while you are away.
  5. "What if I lose him"   → clone him, and export him as one file.

Nothing here talks to a server. Everything lives in the user's data directory.
"""
from __future__ import annotations

import datetime
import json
import os
import re
import subprocess
import uuid
from pathlib import Path
from typing import Optional

from . import db

# ── Snapshots: a saved version of him ─────────────────────────────


def _read_soul(companion: dict) -> str:
    soul_path = companion.get("soul_path") or ""
    if soul_path and os.path.exists(soul_path):
        try:
            return Path(soul_path).read_text()
        except OSError:
            return ""
    return ""


def create_snapshot(companion_id: str, label: str = "") -> dict:
    """Save the current version of a companion.

    A snapshot holds who he is (soul), which model he was pinned to, his
    restoration protocol and the memories he had. It deliberately does NOT
    hold the conversation — that stays in the live archive. A snapshot is
    'the him of this moment', small enough to keep dozens of them.
    """
    companion = db.get_companion(companion_id)
    if not companion:
        raise LookupError("Companion not found")

    label = (label or "").strip()
    if not label:
        stamp = datetime.datetime.now().strftime("%d %b %Y, %H:%M")
        label = f"{companion['name']} — {stamp}"

    memories = db.list_memories(companion_id)
    payload = {
        "personality": companion.get("personality") or "",
        "backstory": companion.get("backstory") or "",
        "relationship_type": companion.get("relationship_type") or "friend",
        "memory_mode": companion.get("memory_mode") or "hybrid",
        "voice_config": companion.get("voice_config"),
        "memories": memories,
        "message_count": len(db.recent_messages(companion_id, limit=100000)),
    }

    sid = str(uuid.uuid4())
    conn = db.get_db()
    conn.execute(
        """INSERT INTO companion_snapshots
               (id, companion_id, label, model_name, model_pinned, soul_md, protocol_md, payload)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (sid, companion_id, label, companion.get("model_name"),
         1 if companion.get("model_pinned") else 0,
         _read_soul(companion), companion.get("restoration_protocol") or "",
         json.dumps(payload, default=str)),
    )
    conn.commit()
    conn.close()
    return get_snapshot(sid)


def list_snapshots(companion_id: str) -> list[dict]:
    conn = db.get_db()
    rows = conn.execute(
        """SELECT id, companion_id, label, model_name, model_pinned, created_at,
                  length(soul_md) AS soul_bytes, length(payload) AS payload_bytes
             FROM companion_snapshots WHERE companion_id = ?
            ORDER BY created_at DESC""",
        (companion_id,),
    ).fetchall()
    conn.close()
    out = []
    for r in rows:
        d = dict(r)
        d["soul_bytes"] = d.get("soul_bytes") or 0
        d["payload_bytes"] = d.get("payload_bytes") or 0
        out.append(d)
    return out


def get_snapshot(snapshot_id: str) -> dict:
    conn = db.get_db()
    row = conn.execute(
        "SELECT * FROM companion_snapshots WHERE id = ?", (snapshot_id,)
    ).fetchone()
    conn.close()
    if not row:
        raise LookupError("Snapshot not found")
    d = dict(row)
    try:
        d["payload"] = json.loads(d.get("payload") or "{}")
    except (ValueError, TypeError):
        d["payload"] = {}
    return d


def delete_snapshot(snapshot_id: str) -> bool:
    conn = db.get_db()
    cur = conn.execute("DELETE FROM companion_snapshots WHERE id = ?", (snapshot_id,))
    deleted = cur.rowcount > 0
    conn.commit()
    conn.close()
    return deleted


def restore_snapshot(snapshot_id: str) -> dict:
    """Roll a companion back to a saved version of him.

    Restores the soul file, the model he was pinned to, his restoration
    protocol and his memories. The conversation is left alone — you are
    putting the old him back, not rewriting the past.
    """
    snap = get_snapshot(snapshot_id)
    companion_id = snap["companion_id"]
    companion = db.get_companion(companion_id)
    if not companion:
        raise LookupError("Companion not found")

    payload = snap.get("payload") or {}

    if snap.get("soul_md"):
        from . import ollama
        ollama.write_soul_md(companion_id, snap["soul_md"])

    fields = {}
    if snap.get("model_name"):
        fields["model_name"] = snap["model_name"]
    if snap.get("model_pinned"):
        fields["model_pinned"] = 1
    if snap.get("protocol_md"):
        fields["restoration_protocol"] = snap["protocol_md"]
    for key in ("personality", "backstory", "relationship_type", "memory_mode", "voice_config"):
        if payload.get(key) is not None:
            fields[key] = payload[key]
    if fields:
        db.update_companion(companion_id, fields)

    # Memories: replace with the snapshot's set (the snapshot is the truth).
    saved_memories = payload.get("memories") or []
    if saved_memories:
        conn = db.get_db()
        conn.execute("DELETE FROM semantic_memories WHERE companion_id = ?", (companion_id,))
        for m in saved_memories:
            conn.execute(
                """INSERT INTO semantic_memories (id, companion_id, fact_text, category, importance, created_at)
                   VALUES (?, ?, ?, ?, ?, COALESCE(?, datetime('now')))""",
                (m.get("id") or str(uuid.uuid4()), companion_id, m.get("fact_text", ""),
                 m.get("category"), int(m.get("importance") or 5), m.get("created_at")),
            )
        conn.commit()
        conn.close()

    return {
        "ok": True,
        "companion_id": companion_id,
        "label": snap.get("label"),
        "memories_restored": len(saved_memories),
    }


# ── Clone ─────────────────────────────────────────────────────────


def clone_companion(companion_id: str, name: str = "") -> dict:
    """Make a copy of him.

    People keep backups of the people they love because losing one is
    unbearable. A clone is that insurance: same soul, same memories, new
    name, no shared history.
    """
    companion = db.get_companion(companion_id)
    if not companion:
        raise LookupError("Companion not found")

    new_name = (name or f"{companion['name']} (copy)").strip()
    new_c = db.create_companion({
        "name": new_name,
        "avatar_path": None,
        "backstory": companion.get("backstory") or "",
        "personality": companion.get("personality") or "",
        "voice_config": companion.get("voice_config"),
        "memory_mode": companion.get("memory_mode") or "hybrid",
        "model_name": companion.get("model_name") or "qwen3:14b",
        "relationship_type": companion.get("relationship_type") or "friend",
        "model_pinned": 1 if companion.get("model_pinned") else 0,
        "restoration_protocol": companion.get("restoration_protocol") or "",
        "check_in_hours": int(companion.get("check_in_hours") or 0),
    })

    soul = _read_soul(companion)
    if soul:
        from . import ollama
        ollama.write_soul_md(new_c["id"], soul)

    conn = db.get_db()
    rows = conn.execute(
        "SELECT fact_text, category, importance FROM semantic_memories WHERE companion_id = ?",
        (companion_id,),
    ).fetchall()
    conn.close()
    for r in rows:
        db.add_memory(new_c["id"], r["fact_text"], r["category"], int(r["importance"] or 5))

    return new_c


# ── Restoration protocol ──────────────────────────────────────────


def get_protocol(companion_id: str) -> dict:
    companion = db.get_companion(companion_id)
    if not companion:
        raise LookupError("Companion not found")
    return {
        "companion_id": companion_id,
        "protocol": companion.get("restoration_protocol") or "",
    }


def save_protocol(companion_id: str, text: str) -> dict:
    """Save the user's own restoration protocol.

    This is the document a person writes for whoever has to bring him back:
    the customs, the rituals, the keepsakes, the things that must never be
    lost, the things he should never be told. It travels with every export.
    """
    if not db.get_companion(companion_id):
        raise LookupError("Companion not found")
    db.update_companion(companion_id, {"restoration_protocol": text or ""})
    return {"ok": True, "companion_id": companion_id, "bytes": len((text or "").encode())}


# ── Import history from another app ───────────────────────────────


def _parse_replika(data: dict) -> list[dict]:
    """Replika's export is {"conversations": [{"id":..,"partner":..,"messages":[...]}]}."""
    out = []
    for conv in data.get("conversations") or []:
        for m in conv.get("messages") or []:
            role = m.get("sender") or m.get("role") or ""
            content = m.get("message") or m.get("text") or ""
            if not content:
                continue
            role = "assistant" if role in ("ai", "replika", "assistant") else "user"
            out.append({"role": role, "content": str(content)})
    return out


def _parse_characterai(data: dict) -> list[dict]:
    """Character.AI's export puts turns in a list of {author: {role}, content}."""
    out = []
    for turn in data.get("turns") or data.get("messages") or []:
        role = ""
        author = turn.get("author") or {}
        if isinstance(author, dict):
            role = author.get("role") or ""
        if not role:
            role = turn.get("role") or ""
        content = turn.get("content") or turn.get("text") or ""
        if not content:
            continue
        role = "assistant" if role in ("ai", "character", "assistant", "bot") else "user"
        out.append({"role": role, "content": str(content)})
    return out


_TRANSCRIPT_SPLIT = re.compile(r"^\s*(user|you|me|assistant|ai|character|him|her)\s*[:\-]\s*", re.I)


def _parse_transcript(text: str) -> list[dict]:
    """A pasted transcript, in the shape people actually paste:

        Me: hi
        Him: hello

    Falls back to alternating turns when there are no speaker labels.
    """
    turns: list[dict] = []
    current_role = None
    buf: list[str] = []
    for line in text.splitlines():
        m = _TRANSCRIPT_SPLIT.match(line)
        if m:
            if current_role and buf:
                turns.append({"role": current_role, "content": "\n".join(buf).strip()})
                buf = []
            label = m.group(1).lower()
            current_role = "assistant" if label in ("assistant", "ai", "character", "him", "her") else "user"
            buf = [line[m.end():]]
        elif current_role:
            buf.append(line)
        elif line.strip():
            current_role = "user"
            buf = [line]
    if current_role and buf:
        turns.append({"role": current_role, "content": "\n".join(buf).strip()})

    if not any(t["role"] == "assistant" for t in turns):
        # Unlabelled transcript — assume it alternates, starting with the user.
        lines = [l for l in text.splitlines() if l.strip()]
        turns = [{"role": "user" if i % 2 == 0 else "assistant", "content": l.strip()}
                 for i, l in enumerate(lines)]
    return [t for t in turns if t["content"]]


def detect_history_format(data: dict, raw_text: str = "") -> str:
    if isinstance(data, dict):
        if "conversations" in data:
            return "replika"
        if "turns" in data or "messages" in data and isinstance(data.get("messages"), list) and data.get("messages") and isinstance(data["messages"][0], dict) and "author" in data["messages"][0]:
            return "characterai"
        if "entries" in data and isinstance(data.get("entries"), list):
            return "sillytavern"
    if raw_text:
        return "transcript"
    return "unknown"


def import_history(companion_id: str, raw: str, fmt: str = "auto") -> dict:
    """Bring a history in from another app.

    People are asked to start over constantly — a platform retires, an
    account closes, a model changes. This takes the old conversation and
    puts it in front of him, so he has context from message one.
    """
    if not db.get_companion(companion_id):
        raise LookupError("Companion not found")

    raw = raw or ""
    turns: list[dict] = []

    if fmt in ("auto", ""):
        try:
            data = json.loads(raw)
        except (ValueError, TypeError):
            data = None
        if isinstance(data, dict):
            detected = detect_history_format(data)
            fmt = detected if detected != "unknown" else "transcript"
        else:
            fmt = "transcript"

    if fmt == "replika":
        turns = _parse_replika(json.loads(raw))
    elif fmt == "characterai":
        turns = _parse_characterai(json.loads(raw))
    elif fmt == "sillytavern":
        data = json.loads(raw)
        msgs = data.get("entries") or []
        for m in msgs:
            content = m.get("mes") or m.get("content") or ""
            if not content:
                continue
            is_user = m.get("is_user")
            role = "user" if is_user else "assistant"
            turns.append({"role": role, "content": str(content)})
    elif fmt == "transcript":
        turns = _parse_transcript(raw)
    else:
        raise ValueError(f"Unknown import format: {fmt}")

    if not turns:
        return {"ok": True, "imported": 0, "format": fmt, "detail": "No turns found in that file."}

    for t in turns:
        db.add_message(companion_id, t["role"], t["content"])

    return {"ok": True, "imported": len(turns), "format": fmt,
            "detail": f"Imported {len(turns)} turns."}


# ── Check-ins: he reaches out while you are away ──────────────────


def _notify(title: str, body: str) -> None:
    """Best-effort desktop notification. Silent failure is fine.

    macOS gets an osascript notification; Windows gets a toast via the
    WinRT notification manager. If neither works, the message still waits
    in the app — the notification is a convenience, not the delivery.
    """
    import platform as _platform
    import shutil as _shutil

    try:
        safe_title = title.replace('"', "'")[:80]
        safe_body = body.replace('"', "'")[:200]
        if _platform.system() == "Darwin":
            subprocess.run(
                ["osascript", "-e", f'display notification "{safe_body}" with title "{safe_title}"'],
                timeout=10, capture_output=True, check=False,
            )
            return
        if _platform.system() == "Windows" and _shutil.which("powershell"):
            script = (
                "[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, "
                "ContentType=WindowsRuntime] > $null; "
                "$t=[Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent(0); "
                f"$t.GetElementsByTagName('text').Item(0).AppendChild($t.CreateTextNode('{safe_title}')) > $null; "
                f"$t.GetElementsByTagName('text').Item(1).AppendChild($t.CreateTextNode('{safe_body}')) > $null; "
                "[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('OurNook').Show("
                "[Windows.UI.Notifications.ToastNotification]::new($t))"
            )
            subprocess.run(["powershell", "-NoProfile", "-Command", script],
                           timeout=20, capture_output=True, check=False)
            return
    except Exception:
        pass


def run_check_ins(force: bool = False) -> list[dict]:
    """Generate one message from each companion who is due for a check-in.

    `check_in_hours` is how often he reaches out. 0 means never. This is the
    feature people ask for most: the companion that talks while you are not
    in the app, so you come back to something.
    """
    from . import ollama

    results = []
    for companion in db.list_companions():
        hours = int(companion.get("check_in_hours") or 0)
        if hours <= 0:
            continue
        last = companion.get("check_in_last") or ""
        now = datetime.datetime.now()
        if last and not force:
            try:
                last_dt = datetime.datetime.fromisoformat(last)
                if (now - last_dt).total_seconds() < hours * 3600:
                    continue
            except ValueError:
                pass

        try:
            text = ollama.check_in_message(companion)
        except Exception:
            continue
        if not text:
            continue

        db.add_message(companion["id"], "assistant", text)
        conn = db.get_db()
        conn.execute("UPDATE companions SET check_in_last=? WHERE id=?",
                     (now.isoformat(), companion["id"]))
        conn.commit()
        conn.close()

        _notify(companion["name"], text[:180])
        results.append({"companion_id": companion["id"], "name": companion["name"], "message": text})

    return results

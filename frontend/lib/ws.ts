type RunEvent = { type: string; node_id?: string; status?: string; token_usage?: unknown };

import { useEffect, useState } from "react";

const WS_BASE = process.env.NEXT_PUBLIC_WS_URL ?? "ws://localhost:8000";

export function createRunWebSocket(
  runId: string,
  onMessage: (event: RunEvent) => void,
  onClose?: () => void
) {
  const url = `${WS_BASE}/ws/runs/${runId}`;
  const ws = new WebSocket(url);
  ws.onmessage = (e) => {
    try {
      const data = JSON.parse(e.data as string) as RunEvent;
      onMessage(data);
    } catch {
      onMessage({ type: "raw", raw: e.data } as RunEvent);
    }
  };
  ws.onclose = () => onClose?.();
  ws.onerror = () => onClose?.();
  return ws;
}

export function useRunStream(runId: string | null) {
  const [events, setEvents] = useState<RunEvent[]>([]);
  useEffect(() => {
    if (!runId) return undefined;
    const ws = createRunWebSocket(
      runId,
      (ev) => setEvents((prev) => [...prev, ev]),
      () => {}
    );
    return () => ws.close();
  }, [runId]);
  return events;
}

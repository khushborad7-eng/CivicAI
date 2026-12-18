import { useEffect, useState } from "react";

export function useIssueWebSocket(onEvent?: (event: string, data: any) => void) {
  const [connected, setConnected] = useState(false);

  useEffect(() => {
    const wsBase = import.meta.env.VITE_WS_BASE_URL || "ws://localhost:8000/api/v1";
    let ws: WebSocket | null = null;
    try {
      ws = new WebSocket(`${wsBase}/ws/issues`);
      ws.onopen = () => setConnected(true);
      ws.onclose = () => setConnected(false);
      ws.onmessage = (evt) => {
        try {
          const parsed = JSON.parse(evt.data);
          onEvent?.(parsed.event, parsed.data);
        } catch {
          // ignore malformed messages
        }
      };
    } catch {
      setConnected(false);
    }
    return () => {
      ws?.close();
    };
  }, [onEvent]);

  return { connected };
}

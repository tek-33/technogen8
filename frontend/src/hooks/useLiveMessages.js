import { useEffect, useRef, useState } from "react";
import {
    listMessages,
    getMessageCount,
    streamUrl,
} from "../api/messages";

// Live messages via SSE with polling fallback.
// On every server-side event (created / reset / reaction), refetches list + count.
// If EventSource is unavailable or errors, falls back to interval polling.
export const useLiveMessages = (pollInterval = 3000) => {
    const [messages, setMessages] = useState([]);
    const [count, setCount] = useState({ total: 0, today: 0 });
    const [loaded, setLoaded] = useState(false);
    const [connected, setConnected] = useState(true);
    const refetchTimer = useRef(null);

    useEffect(() => {
        let stopped = false;
        const refetch = async () => {
            try {
                const [msgs, cnt] = await Promise.all([
                    listMessages(),
                    getMessageCount(),
                ]);
                if (stopped) return;
                setMessages(msgs || []);
                setCount(cnt || { total: 0, today: 0 });
                setConnected(true);
                setLoaded(true);
            } catch {
                setConnected(false);
            }
        };

        // Debounced refetch (events can fire in quick succession)
        const scheduleRefetch = () => {
            if (refetchTimer.current) clearTimeout(refetchTimer.current);
            refetchTimer.current = setTimeout(refetch, 120);
        };

        // Initial load
        refetch();

        let es = null;
        let pollId = null;

        const startPollingFallback = () => {
            if (pollId) return;
            pollId = setInterval(refetch, pollInterval);
        };

        if (typeof window !== "undefined" && "EventSource" in window) {
            try {
                es = new EventSource(streamUrl);
                es.addEventListener("hello", () => setConnected(true));
                es.addEventListener("message.created", scheduleRefetch);
                es.addEventListener("messages.reset", scheduleRefetch);
                es.addEventListener("reaction.added", scheduleRefetch);
                es.onerror = () => {
                    // Browser will auto-reconnect; while down use polling
                    setConnected(false);
                    startPollingFallback();
                };
                es.onopen = () => {
                    setConnected(true);
                    if (pollId) {
                        clearInterval(pollId);
                        pollId = null;
                    }
                };
            } catch {
                startPollingFallback();
            }
        } else {
            startPollingFallback();
        }

        return () => {
            stopped = true;
            if (es) es.close();
            if (pollId) clearInterval(pollId);
            if (refetchTimer.current) clearTimeout(refetchTimer.current);
        };
    }, [pollInterval]);

    return { messages, count, loaded, connected };
};

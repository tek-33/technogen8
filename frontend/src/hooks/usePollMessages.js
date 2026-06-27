import { useEffect, useRef, useState } from "react";
import { listMessages, getMessageCount } from "../api/messages";

// Polls messages list + count every `interval` ms.
export const usePollMessages = (interval = 1500) => {
    const [messages, setMessages] = useState([]);
    const [count, setCount] = useState({ total: 0, today: 0 });
    const [loaded, setLoaded] = useState(false);
    const [connected, setConnected] = useState(true);
    const stopRef = useRef(false);

    useEffect(() => {
        stopRef.current = false;
        const tick = async () => {
            try {
                const [msgs, cnt] = await Promise.all([
                    listMessages(),
                    getMessageCount(),
                ]);
                if (stopRef.current) return;
                setMessages(msgs || []);
                setCount(cnt || { total: 0, today: 0 });
                setConnected(true);
                setLoaded(true);
            } catch (e) {
                setConnected(false);
            }
        };
        tick();
        const id = setInterval(tick, interval);
        return () => {
            stopRef.current = true;
            clearInterval(id);
        };
    }, [interval]);

    return { messages, count, loaded, connected };
};

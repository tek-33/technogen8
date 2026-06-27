import { useEffect, useState } from "react";

const KEY = "td_theme";

export const useTheme = () => {
    const [light, setLight] = useState(() => {
        const stored = localStorage.getItem(KEY);
        return stored === "light";
    });

    useEffect(() => {
        document.body.classList.toggle("td-light", light);
        localStorage.setItem(KEY, light ? "light" : "dark");
    }, [light]);

    return { light, toggle: () => setLight((v) => !v) };
};

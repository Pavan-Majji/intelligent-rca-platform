import { useEffect, useMemo } from "react";
import { useLocalStorage } from "@/hooks/useLocalStorage";
import { ThemeContext } from "./ThemeContext";

export const THEMES = ["system", "light", "dark"];
const STORAGE_KEY = "rca.theme";

/**
 * Stores the chosen theme and mirrors it on <html data-theme="...">.
 * "system" removes the attribute so the OS preference (CSS media query) applies.
 */
export function ThemeProvider({ children }) {
  const [theme, setTheme] = useLocalStorage(STORAGE_KEY, "system");
  const safeTheme = THEMES.includes(theme) ? theme : "system";

  useEffect(() => {
    const root = document.documentElement;
    if (safeTheme === "system") root.removeAttribute("data-theme");
    else root.setAttribute("data-theme", safeTheme);
  }, [safeTheme]);

  const value = useMemo(() => ({ theme: safeTheme, setTheme }), [safeTheme, setTheme]);
  return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>;
}

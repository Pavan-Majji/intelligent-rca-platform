import { createContext } from "react";

/** Holds { theme, setTheme } where theme is "system" | "light" | "dark". */
export const ThemeContext = createContext(null);

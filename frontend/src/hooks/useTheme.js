import { useContext } from "react";
import { ThemeContext } from "@/app/providers/ThemeContext";

/** Read or change the colour theme: const { theme, setTheme } = useTheme(); */
export function useTheme() {
  const context = useContext(ThemeContext);
  if (!context) throw new Error("useTheme must be used inside <ThemeProvider>.");
  return context;
}

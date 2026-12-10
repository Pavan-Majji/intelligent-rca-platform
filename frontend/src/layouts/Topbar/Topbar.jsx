import { Button, Icon } from "@/components";
import { useTheme } from "@/hooks";
import styles from "./Topbar.module.css";

const NEXT_THEME = { system: "light", light: "dark", dark: "system" };
const THEME_ICON = { system: "monitor", light: "sun", dark: "moon" };

/**
 * Top bar: menu button (mobile) and a quick theme switch.
 * @param {{ onMenuClick: () => void }} props
 */
export function Topbar({ onMenuClick }) {
  const { theme, setTheme } = useTheme();
  return (
    <header className={styles.topbar}>
      <Button variant="ghost" className={styles.menu} onClick={onMenuClick} aria-label="Open menu">
        <Icon name="menu" size={20} />
      </Button>
      <span className={styles.spacer} />
      <Button
        variant="ghost"
        onClick={() => setTheme(NEXT_THEME[theme])}
        aria-label={`Theme: ${theme}. Click to change.`}
        title={`Theme: ${theme}`}
      >
        <Icon name={THEME_ICON[theme]} size={18} />
      </Button>
    </header>
  );
}

import { Button, Icon } from "@/components";
import { useTheme } from "@/hooks";
import styles from "./Settings.module.css";

const OPTIONS = [
  { value: "system", label: "System", icon: "monitor" },
  { value: "light", label: "Light", icon: "sun" },
  { value: "dark", label: "Dark", icon: "moon" },
];

/** Radio-style buttons for the colour theme. */
export function ThemeSelector() {
  const { theme, setTheme } = useTheme();
  return (
    <div className={styles.row} role="radiogroup" aria-label="Theme">
      {OPTIONS.map((option) => (
        <Button
          key={option.value}
          variant={theme === option.value ? "primary" : "secondary"}
          role="radio"
          aria-checked={theme === option.value}
          onClick={() => setTheme(option.value)}
        >
          <Icon name={option.icon} size={16} /> {option.label}
        </Button>
      ))}
    </div>
  );
}

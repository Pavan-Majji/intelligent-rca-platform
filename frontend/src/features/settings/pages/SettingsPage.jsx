import { Card, PageHeader } from "@/components";
import { useDocumentTitle } from "@/hooks";
import { ApiInfo } from "../components/ApiInfo";
import styles from "../components/Settings.module.css";
import { ThemeSelector } from "../components/ThemeSelector";

/** Appearance and connection information. */
export default function SettingsPage() {
  useDocumentTitle("Settings");
  return (
    <>
      <PageHeader title="Settings" subtitle="Appearance and backend connection." />
      <div className={styles.stack}>
        <Card title="Theme">
          <ThemeSelector />
        </Card>
        <Card title="Backend">
          <ApiInfo />
        </Card>
      </div>
    </>
  );
}

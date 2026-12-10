import { BrowserRouter } from "react-router-dom";
import { HealthProvider } from "@/features/health";
import { AppRoutes } from "./AppRoutes";
import { ThemeProvider } from "./providers/ThemeProvider";

/** Root component: global providers wrap the routes. */
export default function App() {
  return (
    <ThemeProvider>
      <HealthProvider>
        <BrowserRouter>
          <AppRoutes />
        </BrowserRouter>
      </HealthProvider>
    </ThemeProvider>
  );
}

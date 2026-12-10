import { Link } from "react-router-dom";
import { Button, EmptyState } from "@/components";
import { ROUTES } from "@/config/routes";
import { useDocumentTitle } from "@/hooks";

/** Shown for any unknown URL. */
export default function NotFoundPage() {
  useDocumentTitle("Page not found");
  return (
    <EmptyState
      title="Page not found"
      message="The page you are looking for does not exist."
      action={
        <Link to={ROUTES.dashboard.path}>
          <Button variant="secondary">Back to dashboard</Button>
        </Link>
      }
    />
  );
}

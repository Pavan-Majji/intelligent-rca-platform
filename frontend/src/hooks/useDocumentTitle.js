import { useEffect } from "react";
import { env } from "@/config/env";

/** Set the browser tab title to "<title> | <app name>". */
export function useDocumentTitle(title) {
  useEffect(() => {
    document.title = title ? `${title} | ${env.appName}` : env.appName;
  }, [title]);
}

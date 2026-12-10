import { useEffect, useRef } from "react";

/**
 * Call `callback` every `delayMs` milliseconds. Pass `null` to pause.
 * @param {() => void} callback
 * @param {number | null} delayMs
 */
export function useInterval(callback, delayMs) {
  const savedCallback = useRef(callback);

  useEffect(() => {
    savedCallback.current = callback;
  });

  useEffect(() => {
    if (delayMs === null) return undefined;
    const id = setInterval(() => savedCallback.current(), delayMs);
    return () => clearInterval(id);
  }, [delayMs]);
}

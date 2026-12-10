/** Join CSS class names, skipping falsy values: classNames("a", cond && "b") */
export function classNames(...names) {
  return names.filter(Boolean).join(" ");
}

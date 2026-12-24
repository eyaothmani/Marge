/** Avoid a line break inside "p. 3" and inside "524 288". */
export function keepTogether(text: string): string {
  return text
    .replace(/\bp\. (?=\d)/g, "p.\u00a0")
    .replace(/(\d) (?=\d{3}(?!\d))/g, "$1\u00a0");
}

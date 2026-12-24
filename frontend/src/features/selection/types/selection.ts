export type SelectionAction = "explain" | "example" | "summarize";

export const ACTION_LABELS: Record<SelectionAction, string> = {
  explain: "Expliquer",
  example: "Donner un exemple",
  summarize: "Résumer",
};

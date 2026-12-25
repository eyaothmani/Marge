export interface Feedback {
  transcript: string;
  level: "understood" | "almost" | "not_yet";
  message: string;
  correct: string[];
  missing: string[];
  mistakes: { said: string; correction: string }[];
  question: string;
}

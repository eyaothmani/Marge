export interface Chapter {
  title: string;
  start: number;
}

export interface Video {
  status: "none" | "running" | "ready" | "failed";
  progress: number;
  error: string | null;
  chapters: Chapter[];
}

/** "course", "section-{index}" or "help-{number}". */
export type VideoTarget = string;

import type { CourseSection } from "../../course/types/course";

export type HelpKind = "simpler" | "example" | "calculation";

export interface Help {
  number: number;
  section_index: number;
  kind: HelpKind;
  difficulty: string;
  content: CourseSection;
}

export interface HelpRequest {
  section_index: number;
  kind: HelpKind;
  difficulty: string;
}

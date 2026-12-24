export interface KeyTerm {
  term: string;
  definition: string;
}

export interface KeyPoint {
  icon: string;
  text: string;
}

export interface VisualItem {
  label: string;
  icon: string;
  detail: string;
  points: string[];
  value: number;
}

/** A drawing described by its content. The video draws the same data. */
export interface Visual {
  type:
    | "focus"
    | "relation"
    | "steps"
    | "cycle"
    | "compare"
    | "chart"
    | "calculation"
    | "formula"
    | "tree";
  items: VisualItem[];
  /** The formula, the root of a tree, the unit of a chart, or the known values. */
  caption: string;
}

export interface CourseSection {
  title: string;
  icon: string;
  pages: number[];
  explanation: string;
  example: string;
  key_terms: KeyTerm[];
  visual: Visual;
}

export interface QuizQuestion {
  question: string;
  options: string[];
  answer_index: number;
  explanation: string;
  /** The part of the course the question is about. */
  section_index: number;
}

export interface Course {
  title: string;
  summary: string;
  key_points: KeyPoint[];
  sections: CourseSection[];
  quiz: QuizQuestion[];
}

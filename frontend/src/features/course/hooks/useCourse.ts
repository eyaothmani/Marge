import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError, errorMessage } from "../../../shared/api/errors";
import type { Language } from "../../../shared/language";
import { generateCourse, getCourse } from "../api/courseApi";
import type { Course } from "../types/course";

export type CourseState =
  | { status: "loading" | "missing" | "generating" }
  | { status: "ready"; course: Course }
  | { status: "error"; error: string };

export interface UseCourseResult {
  state: CourseState;
  generate: () => Promise<void>;
}

/** Load a course. When it does not exist yet, generate it only if `autoStart` is set. */
export function useCourse(
  documentId: string,
  language: Language,
  autoStart: boolean,
): UseCourseResult {
  const [state, setState] = useState<CourseState>({ status: "loading" });
  // Answers for a language the student has since left are ignored.
  const request = useRef({ id: 0 }).current;

  const generate = useCallback(async () => {
    const current = ++request.id;
    setState({ status: "generating" });

    try {
      const course = await generateCourse(documentId, language);
      if (current === request.id) setState({ status: "ready", course });
    } catch (error: unknown) {
      if (current === request.id) {
        setState({ status: "error", error: errorMessage(error) });
      }
    }
  }, [documentId, language, request]);

  useEffect(() => {
    const current = ++request.id;
    setState({ status: "loading" });

    getCourse(documentId, language).then(
      (course) => {
        if (current === request.id) setState({ status: "ready", course });
      },
      (error: unknown) => {
        if (current !== request.id) return;

        if (error instanceof ApiError && error.status === 404) {
          if (autoStart) void generate();
          else setState({ status: "missing" });
        } else {
          setState({ status: "error", error: errorMessage(error) });
        }
      },
    );

    return () => {
      request.id++;
    };
  }, [documentId, language, autoStart, generate, request]);

  return { state, generate };
}

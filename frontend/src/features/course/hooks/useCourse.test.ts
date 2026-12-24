import { act, renderHook, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "../../../shared/api/errors";
import { generateCourse, getCourse } from "../api/courseApi";
import type { Course } from "../types/course";
import { useCourse } from "./useCourse";

vi.mock("../api/courseApi", () => ({
  getCourse: vi.fn(),
  generateCourse: vi.fn(),
}));

const course: Course = {
  title: "La photosynthèse",
  summary: "",
  key_points: [],
  sections: [],
  quiz: [],
};

beforeEach(() => {
  vi.resetAllMocks();
});

describe("useCourse", () => {
  it("loads an existing course without generating it", async () => {
    vi.mocked(getCourse).mockResolvedValue(course);

    const { result } = renderHook(() => useCourse("1", "fr", true));

    await waitFor(() => expect(result.current.state.status).toBe("ready"));
    expect(generateCourse).not.toHaveBeenCalled();
  });

  it("waits for the student when the course does not exist", async () => {
    vi.mocked(getCourse).mockRejectedValue(new ApiError(404, "missing"));
    vi.mocked(generateCourse).mockResolvedValue(course);

    const { result } = renderHook(() => useCourse("1", "en", false));

    await waitFor(() => expect(result.current.state.status).toBe("missing"));
    await act(() => result.current.generate());
    expect(result.current.state).toEqual({ status: "ready", course });
  });

  it("generates right after an upload and reports failures", async () => {
    vi.mocked(getCourse).mockRejectedValue(new ApiError(404, "missing"));
    vi.mocked(generateCourse).mockRejectedValue(new ApiError(429, "Quota"));

    const { result } = renderHook(() => useCourse("1", "fr", true));

    await waitFor(() =>
      expect(result.current.state).toEqual({ status: "error", error: "Quota" }),
    );
  });
});

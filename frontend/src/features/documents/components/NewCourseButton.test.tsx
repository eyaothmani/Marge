import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { ApiError } from "../../../shared/api/errors";
import { uploadDocument } from "../api/documentsApi";
import { NewCourseButton } from "./NewCourseButton";

vi.mock("../api/documentsApi", () => ({ uploadDocument: vi.fn() }));

const file = new File(["%PDF"], "cours.pdf", { type: "application/pdf" });

function setup() {
  const onUploaded = vi.fn();
  const onError = vi.fn();
  const view = render(
    <NewCourseButton onUploaded={onUploaded} onError={onError} />,
  );
  const choose = () =>
    fireEvent.change(view.container.querySelector("input")!, {
      target: { files: [file] },
    });
  return { ...view, onUploaded, onError, choose };
}

beforeEach(() => {
  vi.resetAllMocks();
});

it("opens the course once it is sent", async () => {
  vi.mocked(uploadDocument).mockResolvedValue({
    id: "42",
    filename: "cours.pdf",
    content_type: "application/pdf",
    page_count: 1,
  });
  const { onUploaded, choose } = setup();

  choose();

  expect(screen.getByRole("button", { name: "Envoi…" })).toBeDisabled();
  await waitFor(() => expect(onUploaded).toHaveBeenCalledWith("42"));
});

it("reports a refused file and stays usable", async () => {
  vi.mocked(uploadDocument).mockRejectedValue(new ApiError(422, "Scan"));
  const { onUploaded, onError, choose } = setup();

  choose();

  await waitFor(() => expect(onError).toHaveBeenLastCalledWith("Scan"));
  expect(screen.getByRole("button", { name: "Nouveau cours" })).toBeEnabled();
  expect(onUploaded).not.toHaveBeenCalled();
});

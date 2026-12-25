import { render, screen, waitFor } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { openQuiz } from "../api/quizApi";
import { QuizTab } from "./QuizTab";

vi.mock("../api/quizApi", () => ({ openQuiz: vi.fn() }));

it("prepares the quiz before the tab is opened, and tries again on opening", async () => {
  vi.mocked(openQuiz)
    .mockRejectedValueOnce(new Error("quota"))
    .mockResolvedValueOnce([
      {
        question: "Que vaut U ?",
        options: ["1", "2", "3", "4"],
        answer_index: 0,
        explanation: "",
        section_index: 0,
      },
    ]);
  const tab = (opened: boolean) => (
    <QuizTab documentId="1" language="fr" opened={opened} onExplain={vi.fn()} />
  );

  const { rerender } = render(tab(false));
  await screen.findByRole("alert");
  expect(openQuiz).toHaveBeenCalledTimes(1);

  rerender(tab(true));
  await waitFor(() =>
    expect(screen.getByText("Que vaut U ?")).toBeInTheDocument(),
  );
  expect(openQuiz).toHaveBeenCalledTimes(2);
});

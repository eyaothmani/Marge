import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { QuizPanel } from "./QuizPanel";

it("corrects each answer and gives a score", () => {
  const onExplain = vi.fn();
  render(
    <QuizPanel
      language="fr"
      onExplain={onExplain}
      questions={[
        {
          question: "2 + 2 ?",
          options: ["3", "4"],
          answer_index: 1,
          explanation: "On ajoute deux fois un.",
          section_index: 0,
        },
      ]}
    />,
  );

  fireEvent.click(screen.getByRole("button", { name: "3" }));

  expect(screen.getByRole("button", { name: /3.*Ta réponse/ })).toBeDisabled();
  expect(screen.getByText("Bonne réponse")).toBeInTheDocument();
  expect(screen.getByText("On ajoute deux fois un.")).toBeInTheDocument();
  expect(screen.getByText("0 bonnes réponses sur 1")).toBeInTheDocument();

  fireEvent.click(screen.getByRole("button", { name: /réexplique-moi/ }));
  expect(onExplain).toHaveBeenCalledOnce();

  fireEvent.click(screen.getByRole("button", { name: "Recommencer" }));
  expect(screen.queryByText("Bonne réponse")).not.toBeInTheDocument();
});

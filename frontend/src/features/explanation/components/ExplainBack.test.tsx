import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { checkExplanation } from "../api/explanationApi";
import { ExplainBack } from "./ExplainBack";

vi.mock("../api/explanationApi", () => ({ checkExplanation: vi.fn() }));

it("corrects the explanation of the student", async () => {
  Element.prototype.scrollIntoView = vi.fn();
  vi.mocked(checkExplanation).mockResolvedValue({
    transcript: "Le courant se partage",
    level: "almost",
    message: "Bonne idée de départ.",
    correct: ["Le courant se partage"],
    missing: ["La tension est la même"],
    mistakes: [],
    question: "Et la résistance ?",
  });
  const onChecked = vi.fn();

  render(
    <ExplainBack
      documentId="1"
      section={2}
      language="tn"
      onChecked={onChecked}
      onClose={vi.fn()}
    />,
  );

  expect(screen.getByRole("button", { name: "Vérifier" })).toBeDisabled();
  fireEvent.change(screen.getByRole("textbox"), {
    target: { value: "Le courant se partage" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Vérifier" }));

  expect(await screen.findByText("Tu y es presque")).toBeInTheDocument();
  expect(screen.getByText("La tension est la même")).toBeInTheDocument();
  expect(screen.queryByText("À corriger")).not.toBeInTheDocument();
  expect(checkExplanation).toHaveBeenCalledWith(
    "1",
    "tn",
    2,
    "Le courant se partage",
  );
  expect(onChecked).toHaveBeenCalledWith("almost");
});

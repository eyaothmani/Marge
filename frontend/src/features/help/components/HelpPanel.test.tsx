import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import type { UseSpeechResult } from "../../speech/hooks/useSpeech";
import type { Help } from "../types/help";
import { HelpPanel } from "./HelpPanel";

const item: Help = {
  number: 3,
  section_index: 1,
  kind: "calculation",
  difficulty: "Les unités",
  content: {
    title: "Avec un seau",
    icon: "droplet",
    pages: [],
    explanation: "Imagine un seau.",
    example: "",
    key_terms: [],
    visual: {
      type: "calculation",
      caption: "W = 6",
      items: [
        { label: "6 × 7 = 42", icon: "", detail: "", points: [], value: 0 },
      ],
    },
  },
};

it("sends what blocks the student and shows earlier explanations", () => {
  const ask = vi.fn().mockResolvedValue(undefined);
  const onOpenVideo = vi.fn();
  const help = {
    items: [item, { ...item, number: 4, section_index: 0 }],
    pending: null,
    error: null,
    ask,
  };

  const onClose = vi.fn();
  const speech: UseSpeechResult = {
    target: null,
    status: "idle",
    error: null,
    finished: null,
    play: vi.fn(),
    pause: vi.fn(),
    stop: vi.fn(),
  };

  render(
    <HelpPanel
      section={1}
      language="fr"
      help={help}
      speech={speech}
      open
      onClose={onClose}
      onOpenVideo={onOpenVideo}
    />,
  );

  expect(screen.getAllByText("Avec un seau")).toHaveLength(1);
  expect(screen.getByText("6 × 7 = 42")).toBeInTheDocument();
  fireEvent.click(screen.getByText("Voir cette explication en vidéo"));
  expect(onOpenVideo).toHaveBeenCalledWith("help-3");

  fireEvent.change(screen.getByLabelText(/Qu'est-ce qui te bloque/), {
    target: { value: "La division" },
  });
  fireEvent.click(screen.getByText("Montre un calcul pas à pas"));
  expect(ask).toHaveBeenCalledWith({
    section_index: 1,
    kind: "calculation",
    difficulty: "La division",
  });
  expect(onClose).toHaveBeenCalledOnce();
});

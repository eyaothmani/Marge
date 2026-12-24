import type { CSSProperties } from "react";
import { ACTION_LABELS, type SelectionAction } from "../types/selection";

const ACTIONS: SelectionAction[] = ["explain", "example", "summarize"];

interface SelectionToolbarProps {
  onAction: (action: SelectionAction) => void;
  style?: CSSProperties;
}

export function SelectionToolbar({ onAction, style }: SelectionToolbarProps) {
  return (
    <div
      className="selection-toolbar"
      role="toolbar"
      aria-label="Passage sélectionné"
      style={style}
    >
      {ACTIONS.map((action) => (
        <button
          key={action}
          type="button"
          // Keep the text selected while the button is pressed.
          onMouseDown={(event) => event.preventDefault()}
          onClick={() => onAction(action)}
        >
          {ACTION_LABELS[action]}
        </button>
      ))}
    </div>
  );
}

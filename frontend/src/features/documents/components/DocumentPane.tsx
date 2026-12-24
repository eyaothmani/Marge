import { useEffect, useRef, useState } from "react";
import { SelectionToolbar } from "../../selection/components/SelectionToolbar";
import type { SelectionAction } from "../../selection/types/selection";
import { documentFileUrl } from "../api/documentsApi";
import type { DocumentSummary, PageTarget } from "../types/document";
import { PdfViewer } from "./PdfViewer";
import { SlidesText } from "./SlidesText";

interface DocumentPaneProps {
  document: DocumentSummary;
  target: PageTarget | null;
  onAction: (action: SelectionAction, text: string) => void;
}

interface Selected {
  text: string;
  top: number;
  left: number;
}

export function DocumentPane({
  document: course,
  target,
  onAction,
}: DocumentPaneProps) {
  const paneRef = useRef<HTMLDivElement>(null);
  const [selected, setSelected] = useState<Selected | null>(null);

  useEffect(() => {
    if (!target) return;
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)");
    paneRef.current
      ?.querySelector(`[data-page="${target.page}"]`)
      ?.scrollIntoView({
        behavior: reduced.matches ? "auto" : "smooth",
        block: "start",
      });
  }, [target]);

  useEffect(() => {
    function readSelection(): void {
      const pane = paneRef.current;
      const selection = window.getSelection();
      const text = selection?.toString().trim() ?? "";

      if (
        !pane ||
        !selection ||
        text.length < 3 ||
        selection.rangeCount === 0 ||
        !pane.contains(selection.anchorNode)
      ) {
        setSelected(null);
        return;
      }

      const range = selection.getRangeAt(0).getBoundingClientRect();
      const frame = pane.getBoundingClientRect();
      const middle = range.left + range.width / 2 - frame.left;
      setSelected({
        text,
        top: range.bottom - frame.top + pane.scrollTop + 10,
        left: Math.max(190, Math.min(middle, frame.width - 200)),
      });
    }

    // Wait for the end of the gesture: a toolbar that follows the drag gets in the way.
    let timer = 0;
    function schedule(): void {
      window.clearTimeout(timer);
      timer = window.setTimeout(readSelection, 250);
    }

    window.document.addEventListener("selectionchange", schedule);
    return () => {
      window.clearTimeout(timer);
      window.document.removeEventListener("selectionchange", schedule);
    };
  }, []);

  function run(action: SelectionAction): void {
    if (!selected) return;
    onAction(action, selected.text.slice(0, 8000));
    window.getSelection()?.removeAllRanges();
    setSelected(null);
  }

  return (
    <div
      ref={paneRef}
      className="document-pane"
      tabIndex={0}
      role="region"
      aria-label={`Document : ${course.filename}`}
    >
      {course.content_type === "application/pdf" ? (
        <PdfViewer url={documentFileUrl(course.id)} />
      ) : (
        <SlidesText documentId={course.id} />
      )}

      {selected && (
        <SelectionToolbar
          style={{ top: selected.top, left: selected.left }}
          onAction={run}
        />
      )}
    </div>
  );
}

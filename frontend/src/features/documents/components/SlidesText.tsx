import { useEffect, useState } from "react";
import { errorMessage } from "../../../shared/api/errors";
import { Waiting } from "../../../shared/ui/Waiting";
import { getPages } from "../api/documentsApi";
import type { DocumentPage } from "../types/document";

interface SlidesTextProps {
  documentId: string;
}

/** Browsers cannot display a .pptx, so its text is shown slide by slide. */
export function SlidesText({ documentId }: SlidesTextProps) {
  const [pages, setPages] = useState<DocumentPage[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    getPages(documentId).then(
      (result) => active && setPages(result),
      (reason: unknown) => active && setError(errorMessage(reason)),
    );
    return () => {
      active = false;
    };
  }, [documentId]);

  if (error) {
    return (
      <p className="notice" role="alert">
        {error}
      </p>
    );
  }

  if (!pages) return <Waiting title="Ouverture du document" />;

  return pages.map((page) => (
    <article key={page.page} className="page slide-page" data-page={page.page}>
      <h3>Diapo {page.page}</h3>
      <p>{page.content}</p>
    </article>
  ));
}

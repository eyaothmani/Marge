import { useEffect, useState } from "react";
import { DocumentPage } from "../pages/document/DocumentPage";
import { HomePage } from "../pages/home/HomePage";
import { isLanguage, type Language } from "../shared/language";

interface Route {
  documentId: string;
  language: Language;
}

/** `#/cours/{id}/{language}` opens a course; anything else is the home page. */
function readRoute(): Route | null {
  const [, page, documentId, language] = window.location.hash.split("/");
  if (page !== "cours" || !documentId) return null;
  return { documentId, language: isLanguage(language) ? language : "fr" };
}

export function App() {
  const [route, setRoute] = useState(readRoute);
  const [newDocumentId, setNewDocumentId] = useState<string | null>(null);

  useEffect(() => {
    const update = () => setRoute(readRoute());
    window.addEventListener("hashchange", update);
    return () => window.removeEventListener("hashchange", update);
  }, []);

  function open(documentId: string, language: Language): void {
    window.location.hash = `/cours/${documentId}/${language}`;
  }

  if (!route) {
    return (
      <HomePage
        onOpen={(documentId, language, isNew) => {
          setNewDocumentId(isNew ? documentId : null);
          open(documentId, language);
        }}
      />
    );
  }

  return (
    <DocumentPage
      key={route.documentId}
      documentId={route.documentId}
      language={route.language}
      isNew={route.documentId === newDocumentId}
      onLanguageChange={(language) => {
        setNewDocumentId(null);
        open(route.documentId, language);
      }}
      onNewCourse={(documentId) => {
        setNewDocumentId(documentId);
        open(documentId, route.language);
      }}
      onClose={() => {
        window.location.hash = "/";
      }}
    />
  );
}

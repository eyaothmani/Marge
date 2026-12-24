import { useEffect, useRef, useState, type DragEvent } from "react";
import {
  listDocuments,
  uploadDocument,
} from "../../features/documents/api/documentsApi";
import type { DocumentSummary } from "../../features/documents/types/document";
import { errorMessage } from "../../shared/api/errors";
import type { Language } from "../../shared/language";
import { LanguageSwitch } from "../../shared/ui/LanguageSwitch";
import { Waiting } from "../../shared/ui/Waiting";

interface HomePageProps {
  onOpen: (documentId: string, language: Language, isNew: boolean) => void;
}

export function HomePage({ onOpen }: HomePageProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [language, setLanguage] = useState<Language>("fr");
  const [documents, setDocuments] = useState<DocumentSummary[]>([]);
  const [uploading, setUploading] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [dragging, setDragging] = useState(false);

  useEffect(() => {
    let active = true;
    listDocuments().then(
      (result) => active && setDocuments(result),
      (reason: unknown) => active && setError(errorMessage(reason)),
    );
    return () => {
      active = false;
    };
  }, []);

  async function upload(file: File | undefined): Promise<void> {
    if (!file || uploading) return;
    setUploading(file.name);
    setError(null);

    try {
      const document = await uploadDocument(file);
      onOpen(document.id, language, true);
    } catch (reason: unknown) {
      setError(errorMessage(reason));
      setUploading(null);
    }
  }

  function handleDrop(event: DragEvent<HTMLElement>): void {
    event.preventDefault();
    setDragging(false);
    void upload(event.dataTransfer.files[0]);
  }

  return (
    <main className="home">
      <p className="brand">Marge</p>

      <div className="home-intro">
        <h1>Dépose ton cours, on le reprend ensemble.</h1>
        <p>
          Chaque partie est expliquée simplement, avec un exemple, un quiz et
          une vidéo. Tu poses tes questions, et la réponse indique la page.
        </p>
        <LanguageSwitch
          legend="Langue des explications"
          value={language}
          onChange={setLanguage}
        />
      </div>

      <section
        className="sheet"
        data-dragging={dragging || undefined}
        aria-label="Déposer un cours"
        onDragOver={(event) => {
          event.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
      >
        {uploading ? (
          <Waiting title="Lecture du document" detail={uploading} />
        ) : (
          <>
            <h2>Glisse ton fichier ici</h2>
            <p>PDF ou PowerPoint (.pptx), 20 Mo au maximum</p>
            <button
              type="button"
              className="button"
              onClick={() => inputRef.current?.click()}
            >
              Choisir un fichier
            </button>
          </>
        )}
        <input
          ref={inputRef}
          type="file"
          hidden
          accept=".pdf,.pptx"
          onChange={(event) => {
            void upload(event.target.files?.[0]);
            event.target.value = "";
          }}
        />
        {error && (
          <p className="notice" role="alert">
            {error}
          </p>
        )}
      </section>

      {documents.length > 0 && (
        <section className="library">
          <h2>Tes cours</h2>
          <ul>
            {documents.map((document) => (
              <li key={document.id}>
                <button
                  type="button"
                  onClick={() => onOpen(document.id, language, false)}
                >
                  <span>{document.filename}</span>
                  <span className="muted">
                    {document.page_count}{" "}
                    {document.page_count > 1 ? "pages" : "page"}
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </section>
      )}

      <p className="privacy">
        Le texte de ton cours est envoyé à Google Gemini, qui peut l'utiliser
        pour améliorer ses produits. N'y dépose rien de confidentiel.
      </p>
    </main>
  );
}

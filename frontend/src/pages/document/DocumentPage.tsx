import {
  useCallback,
  useEffect,
  useState,
  type KeyboardEvent,
  type ReactNode,
} from "react";
import { CourseView } from "../../features/course/components/CourseView";
import { useCourse } from "../../features/course/hooks/useCourse";
import type { Course, QuizQuestion } from "../../features/course/types/course";
import { getDocument } from "../../features/documents/api/documentsApi";
import { DocumentPane } from "../../features/documents/components/DocumentPane";
import { NewCourseButton } from "../../features/documents/components/NewCourseButton";
import type {
  DocumentSummary,
  PageTarget,
} from "../../features/documents/types/document";
import { useHelp } from "../../features/help/hooks/useHelp";
import { QuizTab } from "../../features/quiz/components/QuizTab";
import { QuestionPanel, useRag } from "../../features/rag";
import { processSelection } from "../../features/selection/api/selectionApi";
import {
  ACTION_LABELS,
  type SelectionAction,
} from "../../features/selection/types/selection";
import { useSpeech } from "../../features/speech/hooks/useSpeech";
import { VideoPanel } from "../../features/video/components/VideoPanel";
import type { VideoTarget } from "../../features/video/types/video";
import { errorMessage } from "../../shared/api/errors";
import { languageName, type Language } from "../../shared/language";
import { LanguageSwitch } from "../../shared/ui/LanguageSwitch";
import { Waiting } from "../../shared/ui/Waiting";

const TABS = [
  { id: "document", label: "Document" },
  { id: "course", label: "Cours" },
  { id: "video", label: "Vidéo" },
  { id: "questions", label: "Questions" },
  { id: "quiz", label: "Quiz" },
] as const;

type Tab = (typeof TABS)[number]["id"];

interface DocumentPageProps {
  documentId: string;
  language: Language;
  /** Just uploaded: the explanation starts by itself. */
  isNew: boolean;
  onLanguageChange: (language: Language) => void;
  /** Another course was just uploaded from this page. */
  onNewCourse: (documentId: string) => void;
  onClose: () => void;
}

export function DocumentPage({
  documentId,
  language,
  isNew,
  onLanguageChange,
  onNewCourse,
  onClose,
}: DocumentPageProps) {
  const [document, setDocument] = useState<DocumentSummary | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [tab, setTab] = useState<Tab>("course");
  const [pageTarget, setPageTarget] = useState<PageTarget | null>(null);
  const [videoTarget, setVideoTarget] = useState<VideoTarget>("course");
  const { state, generate } = useCourse(documentId, language, isNew);
  const rag = useRag(documentId);
  const help = useHelp(documentId, language);
  const speech = useSpeech(documentId, language);

  useEffect(() => {
    let active = true;
    getDocument(documentId).then(
      (result) => active && setDocument(result),
      (reason: unknown) => active && setError(errorMessage(reason)),
    );
    return () => {
      active = false;
    };
  }, [documentId]);

  const openPage = useCallback((page: number) => {
    // On a small screen the document is a tab of its own.
    if (window.matchMedia("(max-width: 960px)").matches) setTab("document");
    setPageTarget((previous) => ({ page, key: (previous?.key ?? 0) + 1 }));
  }, []);

  function handleSelection(action: SelectionAction, text: string): void {
    const excerpt = text.length > 90 ? `${text.slice(0, 90)}…` : text;
    setTab("questions");
    void rag.run(`${ACTION_LABELS[action]} : « ${excerpt} »`, async () => ({
      answer: await processSelection(documentId, action, text, language),
      sources: [],
    }));
  }

  function explainQuestion(question: QuizQuestion): void {
    setTab("course");
    void help.ask({
      section_index: question.section_index,
      kind: "simpler",
      difficulty: `${question.question} ${question.options[question.answer_index]}`,
    });
  }

  function handleTabKey(event: KeyboardEvent<HTMLButtonElement>): void {
    const step =
      event.key === "ArrowRight" ? 1 : event.key === "ArrowLeft" ? -1 : 0;
    const list = event.currentTarget.parentElement;
    if (!step || !list) return;

    const tabs = [...list.querySelectorAll<HTMLElement>("[role=tab]")].filter(
      (element) => element.offsetParent !== null,
    );
    const index = tabs.indexOf(event.currentTarget);
    const next = tabs[(index + step + tabs.length) % tabs.length];
    next?.focus();
    next?.click();
  }

  if (error) {
    return (
      <main className="panel-message">
        <p role="alert">{error}</p>
        <button type="button" className="button" onClick={onClose}>
          Revenir à tes cours
        </button>
      </main>
    );
  }

  /** The course, video and quiz tabs all need the generated course. */
  function withCourse(content: (course: Course) => ReactNode): ReactNode {
    switch (state.status) {
      case "ready":
        return content(state.course);
      case "loading":
        return <Waiting title="Ouverture du cours" />;
      case "generating":
        return (
          <Waiting
            title="Lecture et explication de ton cours"
            detail="Un long chapitre peut prendre quelques minutes. Tu peux déjà lire le document."
          />
        );
      case "missing":
        return (
          <div className="panel-message">
            <h2>
              Ce cours n'est pas encore expliqué en {languageName(language)}
            </h2>
            <button
              type="button"
              className="button"
              onClick={() => void generate()}
            >
              Expliquer ce cours
            </button>
          </div>
        );
      case "error":
        return (
          <div className="panel-message">
            <h2>Le cours n'a pas pu être expliqué</h2>
            <p role="alert">{state.error}</p>
            <button
              type="button"
              className="button"
              onClick={() => void generate()}
            >
              Réessayer
            </button>
          </div>
        );
    }
  }

  const panels: Record<Exclude<Tab, "document">, ReactNode> = {
    course: withCourse((course) => (
      <CourseView
        key={language}
        documentId={documentId}
        speech={speech}
        help={help}
        course={course}
        language={language}
        onOpenPage={openPage}
        onOpenVideo={(target) => {
          speech.stop();
          setVideoTarget(target);
          setTab("video");
        }}
      />
    )),
    video: withCourse((course) => (
      <VideoPanel
        documentId={documentId}
        language={language}
        sections={course.sections}
        help={help.items}
        target={videoTarget}
        onTargetChange={setVideoTarget}
      />
    )),
    questions: <QuestionPanel rag={rag} onOpenPage={openPage} />,
    quiz: withCourse(() => (
      <QuizTab
        key={language}
        documentId={documentId}
        language={language}
        opened={tab === "quiz"}
        onExplain={explainQuestion}
      />
    )),
  };

  return (
    <main className="workspace" data-tab={tab}>
      <header className="topbar">
        <button type="button" className="brand" onClick={onClose}>
          Marge
        </button>
        <p className="document-name" title={document?.filename}>
          {document?.filename}
        </p>
        <LanguageSwitch
          legend="Langue des explications"
          value={language}
          onChange={(next) => {
            // Parts and explanations differ from one language to the other.
            setVideoTarget("course");
            onLanguageChange(next);
          }}
        />
        <nav className="topbar-actions" aria-label="Cours">
          <button type="button" className="button-outline" onClick={onClose}>
            Mes cours
          </button>
          <NewCourseButton onUploaded={onNewCourse} onError={setUploadError} />
        </nav>
        {uploadError && (
          <p className="notice topbar-notice" role="alert">
            {uploadError}
          </p>
        )}
      </header>

      <div className="tabs" role="tablist" aria-label="Contenu du cours">
        {TABS.map(({ id, label }) => (
          <button
            key={id}
            type="button"
            role="tab"
            id={`tab-${id}`}
            className={id === "document" ? "tab-document" : undefined}
            aria-selected={tab === id}
            aria-controls={`panel-${id}`}
            tabIndex={tab === id ? 0 : -1}
            onClick={() => setTab(id)}
            onKeyDown={handleTabKey}
          >
            {label}
          </button>
        ))}
      </div>

      <div className="document-column" id="panel-document">
        {document && (
          <DocumentPane
            document={document}
            target={pageTarget}
            onAction={handleSelection}
          />
        )}
      </div>

      <div className="panels">
        {Object.entries(panels).map(([id, content]) => (
          <div
            key={id}
            role="tabpanel"
            id={`panel-${id}`}
            aria-labelledby={`tab-${id}`}
            // Hidden rather than removed: answers and scroll position are kept.
            hidden={tab !== id}
          >
            {content}
          </div>
        ))}
      </div>
    </main>
  );
}

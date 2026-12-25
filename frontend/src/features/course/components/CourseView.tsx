import { useState } from "react";
import { htmlLang, type Language } from "../../../shared/language";
import { Icon } from "../../../shared/ui/Icon";
import { Prose } from "../../../shared/ui/Prose";
import { ExplainBack } from "../../explanation/components/ExplainBack";
import { HelpPanel } from "../../help/components/HelpPanel";
import type { UseHelpResult } from "../../help/hooks/useHelp";
import { useProgress } from "../../progress/useProgress";
import { ListenButton } from "../../speech/components/ListenButton";
import type { UseSpeechResult } from "../../speech/hooks/useSpeech";
import type { Course, CourseSection } from "../types/course";
import { CourseMap } from "./CourseMap";
import { UnderstandingCheck } from "./UnderstandingCheck";
import { VisualView } from "./VisualView";

interface CourseViewProps {
  documentId: string;
  speech: UseSpeechResult;
  help: UseHelpResult;
  course: Course;
  language: Language;
  onOpenPage: (page: number) => void;
  onOpenVideo: (target: string) => void;
}

export function CourseView({
  documentId,
  speech,
  help,
  course,
  language,
  onOpenPage,
  onOpenVideo,
}: CourseViewProps) {
  const { understood, mark } = useProgress(documentId, language);

  return (
    <article className="notebook">
      <header className="notebook-row">
        <div className="notebook-body">
          <h1 lang={htmlLang(language)}>{course.title}</h1>
          <Prose text={course.summary} lang={htmlLang(language)} />
          <ListenButton
            speech={speech}
            target="summary"
            label="Écouter le résumé"
          />

          <CourseMap
            course={course}
            language={language}
            understood={understood}
          />

          {course.key_points.length > 0 && (
            <>
              <h2>À retenir</h2>
              <ul className="key-points" lang={htmlLang(language)}>
                {course.key_points.map((point) => (
                  <li key={point.text}>
                    <Icon name={point.icon} size={30} />
                    <span>
                      <mark>{point.text}</mark>
                    </span>
                  </li>
                ))}
              </ul>
            </>
          )}
        </div>
      </header>

      {course.sections.map((section, index) => (
        <SectionView
          key={index}
          documentId={documentId}
          speech={speech}
          last={index === course.sections.length - 1}
          understood={understood.includes(index)}
          onUnderstood={(value) => mark(index, value)}
          help={help}
          section={section}
          number={index + 1}
          language={language}
          onOpenPage={onOpenPage}
          onOpenVideo={onOpenVideo}
        />
      ))}
    </article>
  );
}

interface SectionViewProps {
  documentId: string;
  speech: UseSpeechResult;
  last: boolean;
  understood: boolean;
  onUnderstood: (value: boolean) => void;
  help: UseHelpResult;
  section: CourseSection;
  number: number;
  language: Language;
  onOpenPage: (page: number) => void;
  onOpenVideo: (target: string) => void;
}

function SectionView({
  documentId,
  speech,
  last,
  understood,
  onUnderstood,
  help,
  section,
  number,
  language,
  onOpenPage,
  onOpenVideo,
}: SectionViewProps) {
  const [panel, setPanel] = useState<"help" | "explain" | null>(null);
  const index = number - 1;

  function openNext(): void {
    document
      .getElementById(`section-${number + 1}`)
      ?.scrollIntoView({ block: "start" });
    void speech.play(`section-${index + 1}`);
  }

  return (
    <section className="notebook-row" aria-labelledby={`section-${number}`}>
      <div className="notebook-margin">
        <span className="section-number">{number}</span>
        <Icon name={section.icon} size={32} />
        {section.pages.length > 0 && (
          <div className="page-links">
            {section.pages.map((page) => (
              <button
                key={page}
                type="button"
                aria-label={`Voir la page ${page} du document`}
                onClick={() => onOpenPage(page)}
              >
                p. {page}
              </button>
            ))}
          </div>
        )}
      </div>

      <div className="notebook-body">
        <h2 id={`section-${number}`} lang={htmlLang(language)}>
          {section.title}
        </h2>
        <ListenButton
          speech={speech}
          target={`section-${index}`}
          label="Écouter cette partie"
        />
        <VisualView visual={section.visual} language={language} />
        <Prose text={section.explanation} lang={htmlLang(language)} />

        {section.example && (
          <div className="example">
            <h3>Exemple</h3>
            <Prose text={section.example} lang={htmlLang(language)} />
          </div>
        )}

        {section.key_terms.length > 0 && (
          <dl className="terms" lang={htmlLang(language)}>
            {section.key_terms.map((item) => (
              <div key={item.term}>
                <dt>{item.term}</dt>
                <dd>{item.definition}</dd>
              </div>
            ))}
          </dl>
        )}

        <HelpPanel
          section={index}
          language={language}
          help={help}
          speech={speech}
          open={panel === "help"}
          onClose={() => setPanel(null)}
          onOpenVideo={onOpenVideo}
        />

        {panel === "explain" && (
          <ExplainBack
            documentId={documentId}
            section={index}
            language={language}
            onChecked={(level) => {
              if (level !== "almost") onUnderstood(level === "understood");
            }}
            onClose={() => setPanel(null)}
          />
        )}

        {panel !== "help" && help.pending !== index && (
          <UnderstandingCheck
            language={language}
            understood={understood}
            justHeard={speech.finished === `section-${index}`}
            onUnderstood={() => {
              onUnderstood(true);
              setPanel("explain");
            }}
            onNotUnderstood={() => {
              onUnderstood(false);
              setPanel("help");
            }}
            onExplain={
              panel === "explain" ? undefined : () => setPanel("explain")
            }
            onNext={last ? undefined : openNext}
            onOpenVideo={() => onOpenVideo(`section-${index}`)}
          />
        )}
      </div>
    </section>
  );
}

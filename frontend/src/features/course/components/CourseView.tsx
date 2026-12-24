import type { Language } from "../../../shared/language";
import { Icon } from "../../../shared/ui/Icon";
import { Prose } from "../../../shared/ui/Prose";
import { HelpPanel } from "../../help/components/HelpPanel";
import type { UseHelpResult } from "../../help/hooks/useHelp";
import type { Course, CourseSection } from "../types/course";
import { CourseMap } from "./CourseMap";
import { VisualView } from "./VisualView";

interface CourseViewProps {
  help: UseHelpResult;
  course: Course;
  language: Language;
  onOpenPage: (page: number) => void;
  onOpenVideo: (target: string) => void;
}

export function CourseView({
  help,
  course,
  language,
  onOpenPage,
  onOpenVideo,
}: CourseViewProps) {
  return (
    <article className="notebook">
      <header className="notebook-row">
        <div className="notebook-body">
          <h1 lang={language}>{course.title}</h1>
          <Prose text={course.summary} lang={language} />

          <CourseMap course={course} language={language} />

          {course.key_points.length > 0 && (
            <>
              <h2>À retenir</h2>
              <ul className="key-points" lang={language}>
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
  help: UseHelpResult;
  section: CourseSection;
  number: number;
  language: Language;
  onOpenPage: (page: number) => void;
  onOpenVideo: (target: string) => void;
}

function SectionView({
  help,
  section,
  number,
  language,
  onOpenPage,
  onOpenVideo,
}: SectionViewProps) {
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
        <h2 id={`section-${number}`} lang={language}>
          {section.title}
        </h2>
        <VisualView visual={section.visual} language={language} />
        <Prose text={section.explanation} lang={language} />

        {section.example && (
          <div className="example">
            <h3>Exemple</h3>
            <Prose text={section.example} lang={language} />
          </div>
        )}

        {section.key_terms.length > 0 && (
          <dl className="terms" lang={language}>
            {section.key_terms.map((item) => (
              <div key={item.term}>
                <dt>{item.term}</dt>
                <dd>{item.definition}</dd>
              </div>
            ))}
          </dl>
        )}

        <HelpPanel
          section={number - 1}
          language={language}
          help={help}
          onOpenVideo={onOpenVideo}
        />
      </div>
    </section>
  );
}

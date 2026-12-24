import type { Language } from "../../../shared/language";
import { Icon } from "../../../shared/ui/Icon";
import type { Course } from "../types/course";

interface CourseMapProps {
  course: Course;
  language: Language;
}

/** The whole course at a glance. Each branch leads to its part. */
export function CourseMap({ course, language }: CourseMapProps) {
  function open(number: number): void {
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)");
    document.getElementById(`section-${number}`)?.scrollIntoView({
      behavior: reduced.matches ? "auto" : "smooth",
      block: "start",
    });
  }

  return (
    <nav className="course-map" aria-label="Carte du cours" lang={language}>
      <div className="course-map-root">{course.title}</div>
      <ol>
        {course.sections.map((section, index) => (
          <li key={index}>
            <button type="button" onClick={() => open(index + 1)}>
              <Icon name={section.icon} size={34} />
              <span>
                <strong>{section.title}</strong>
                {section.key_terms.length > 0 && (
                  <small>
                    {section.key_terms
                      .slice(0, 3)
                      .map((item) => item.term)
                      .join(", ")}
                  </small>
                )}
              </span>
            </button>
          </li>
        ))}
      </ol>
    </nav>
  );
}

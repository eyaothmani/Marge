import type { CSSProperties, ReactNode } from "react";
import { htmlLang, type Language } from "../../../shared/language";
import { keepTogether } from "../../../shared/text";
import { Icon } from "../../../shared/ui/Icon";
import type { Visual } from "../types/course";

const AGAIN: Record<Language, string> = {
  fr: "Puis on recommence",
  en: "Then it starts again",
  tn: "W n3awdou mel awel",
};

interface VisualViewProps {
  visual: Visual;
  language: Language;
}

export function VisualView({ visual, language }: VisualViewProps) {
  return (
    <figure
      className={`visual visual-${visual.type}`}
      lang={htmlLang(language)}
    >
      {draw(visual, language)}
    </figure>
  );
}

function draw({ type, items, caption }: Visual, language: Language): ReactNode {
  switch (type) {
    case "focus":
      return items.map((item) => (
        <div key={item.label} className="visual-focus">
          <Icon name={item.icon} size={96} />
          <strong>{item.label}</strong>
          {item.detail && <span>{item.detail}</span>}
        </div>
      ));

    case "relation":
      return (
        <ol>
          {items.map((item, index) => (
            <li key={index}>
              <span className="visual-actor">
                <Icon name={item.icon} size={68} />
                <strong>{item.label}</strong>
              </span>
              {index < items.length - 1 && (
                <span className="visual-arrow">{item.detail}</span>
              )}
            </li>
          ))}
        </ol>
      );

    case "steps":
    case "cycle":
      return (
        <>
          <ol>
            {items.map((item, index) => (
              <li key={index}>
                <Icon name={item.icon} size={40} />
                <strong>{item.label}</strong>
              </li>
            ))}
          </ol>
          {type === "cycle" && (
            <p className="visual-return">
              <Icon name="repeat" size={22} />
              {AGAIN[language]}
            </p>
          )}
        </>
      );

    case "compare":
      return (
        <ul>
          {items.map((item) => (
            <li key={item.label}>
              <div className="visual-title">
                <Icon name={item.icon} size={42} />
                <strong>{item.label}</strong>
              </div>
              <ul>
                {item.points.map((point) => (
                  <li key={point}>{point}</li>
                ))}
              </ul>
            </li>
          ))}
        </ul>
      );

    case "chart": {
      const largest = Math.max(...items.map((item) => item.value));
      return (
        <ul>
          {items.map((item, index) => (
            <li key={index}>
              <strong>{item.label}</strong>
              <span
                className="visual-bar"
                data-largest={item.value === largest || undefined}
                style={{ "--share": item.value / largest } as CSSProperties}
              >
                {item.value.toLocaleString(language === "en" ? "en" : "fr")}{" "}
                {caption}
              </span>
            </li>
          ))}
        </ul>
      );
    }

    case "calculation":
      return (
        <>
          {caption && <p>{caption}</p>}
          <ol>
            {items.map((item, index) => (
              <li key={index}>
                <strong>{keepTogether(item.label)}</strong>
                <span>{item.detail}</span>
              </li>
            ))}
          </ol>
        </>
      );

    case "formula":
      return (
        <>
          <p>{caption}</p>
          <dl>
            {items.map((item) => (
              <div key={item.label}>
                <dt>{item.label}</dt>
                <dd>{item.detail}</dd>
              </div>
            ))}
          </dl>
        </>
      );

    case "tree":
      return (
        <>
          <strong>{caption}</strong>
          <ul>
            {items.map((item, index) => (
              <li key={index}>
                <Icon name={item.icon} size={46} />
                <strong>{item.label}</strong>
                {item.detail && <small>{item.detail}</small>}
              </li>
            ))}
          </ul>
        </>
      );
  }
}

import { keepTogether } from "../text";

interface ProseProps {
  text: string;
  lang?: string;
}

/** Plain text from the API: blank lines separate paragraphs. */
export function Prose({ text, lang }: ProseProps) {
  return (
    <div className="prose" lang={lang}>
      {text
        .split(/\n\s*\n/)
        .filter((paragraph) => paragraph.trim())
        .map((paragraph, index) => (
          <p key={index}>{keepTogether(paragraph.trim())}</p>
        ))}
    </div>
  );
}

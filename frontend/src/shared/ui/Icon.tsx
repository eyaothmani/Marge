import icons from "./icons.json";

const ICONS: Record<string, string> = icons;

interface IconProps {
  name: string;
  size?: number;
}

/** Line icons from Lucide (ISC licence). The backend draws the videos with the same file. */
export function Icon({ name, size = 24 }: IconProps) {
  return (
    <svg
      className="icon"
      viewBox="0 0 24 24"
      width={size}
      height={size}
      aria-hidden="true"
      // Local file, never user content.
      dangerouslySetInnerHTML={{
        __html: ICONS[name] ?? ICONS["lightbulb"] ?? "",
      }}
    />
  );
}

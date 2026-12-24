interface WaitingProps {
  title: string;
  detail?: string;
  /** Between 0 and 1. Leave out when the duration is unknown. */
  progress?: number;
}

export function Waiting({ title, detail, progress }: WaitingProps) {
  return (
    <div className="waiting" role="status">
      <p className="waiting-title">{title}</p>
      {detail && <p>{detail}</p>}
      <progress max={1} value={progress} aria-label={title} />
    </div>
  );
}

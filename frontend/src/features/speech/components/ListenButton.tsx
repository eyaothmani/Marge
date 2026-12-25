import type { UseSpeechResult } from "../hooks/useSpeech";

interface ListenButtonProps {
  speech: UseSpeechResult;
  target: string;
  label: string;
}

export function ListenButton({ speech, target, label }: ListenButtonProps) {
  const status = speech.target === target ? speech.status : "idle";
  const text = {
    idle: label,
    loading: "La prof se prépare…",
    playing: "Pause",
    paused: "Reprendre",
  }[status];

  return (
    <div className="listen">
      <button
        type="button"
        className="button-outline"
        data-status={status}
        disabled={status === "loading"}
        onClick={() =>
          status === "playing" ? speech.pause() : void speech.play(target)
        }
      >
        <svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true">
          {status === "playing" ? (
            <path d="M7 5h3.5v14H7zM13.5 5H17v14h-3.5z" />
          ) : (
            <path d="M7 4.5v15l12-7.5z" />
          )}
        </svg>
        {text}
      </button>
      {speech.error?.target === target && (
        <p className="notice" role="alert">
          {speech.error.message}
        </p>
      )}
    </div>
  );
}

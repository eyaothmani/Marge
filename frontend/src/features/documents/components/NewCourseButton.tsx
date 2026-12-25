import { useEffect, useRef } from "react";
import { useUpload } from "../hooks/useUpload";

interface NewCourseButtonProps {
  onUploaded: (documentId: string) => void;
  onError: (message: string | null) => void;
}

/** Choose another course without going back to the menu. */
export function NewCourseButton({ onUploaded, onError }: NewCourseButtonProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const { uploading, error, upload } = useUpload(onUploaded);

  useEffect(() => onError(error), [error, onError]);

  return (
    <>
      <button
        type="button"
        className="button"
        disabled={uploading !== null}
        onClick={() => inputRef.current?.click()}
      >
        {uploading ? "Envoi…" : "Nouveau cours"}
      </button>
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
    </>
  );
}

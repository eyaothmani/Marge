import { useCallback, useEffect, useRef, useState } from "react";
import { errorMessage } from "../../../shared/api/errors";
import { uploadDocument } from "../api/documentsApi";

export interface UseUploadResult {
  /** Name of the file being sent. */
  uploading: string | null;
  error: string | null;
  upload: (file: File | undefined) => Promise<void>;
}

export function useUpload(
  onUploaded: (documentId: string) => void,
): UseUploadResult {
  const [uploading, setUploading] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const mounted = useRef(true);

  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);

  const upload = useCallback(
    async (file: File | undefined) => {
      if (!file || uploading) return;
      setUploading(file.name);
      setError(null);

      try {
        const document = await uploadDocument(file);
        // The student may have opened another page meanwhile: do not pull them back.
        if (mounted.current) onUploaded(document.id);
      } catch (reason: unknown) {
        setError(errorMessage(reason));
      } finally {
        setUploading(null);
      }
    },
    [onUploaded, uploading],
  );

  return { uploading, error, upload };
}

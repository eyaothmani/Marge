import { useEffect, useRef, useState } from "react";
import {
  getDocument,
  GlobalWorkerOptions,
  TextLayer,
  type PDFDocumentProxy,
} from "pdfjs-dist/legacy/build/pdf.mjs";
import workerUrl from "pdfjs-dist/legacy/build/pdf.worker.min.mjs?url";
import { Waiting } from "../../../shared/ui/Waiting";

GlobalWorkerOptions.workerSrc = workerUrl;

interface PdfViewerProps {
  url: string;
}

export function PdfViewer({ url }: PdfViewerProps) {
  const [pdf, setPdf] = useState<PDFDocumentProxy | null>(null);
  const [ratio, setRatio] = useState(1.414);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let active = true;
    const task = getDocument({ url });

    task.promise
      .then(async (document) => {
        const viewport = (await document.getPage(1)).getViewport({ scale: 1 });
        if (!active) return;
        setRatio(viewport.height / viewport.width);
        setPdf(document);
      })
      .catch(() => {
        if (active) setFailed(true);
      });

    return () => {
      active = false;
      void task.destroy();
    };
  }, [url]);

  if (failed) {
    return (
      <p className="notice" role="alert">
        Ce PDF ne s'affiche pas ici.{" "}
        <a href={url} target="_blank" rel="noreferrer">
          Ouvre-le dans un nouvel onglet.
        </a>
      </p>
    );
  }

  if (!pdf) return <Waiting title="Ouverture du document" />;

  return Array.from({ length: pdf.numPages }, (_, index) => (
    <PdfPage key={index} pdf={pdf} number={index + 1} ratio={ratio} />
  ));
}

interface PdfPageProps {
  pdf: PDFDocumentProxy;
  number: number;
  ratio: number;
}

/** Drawn only when it comes near the visible area, and redrawn when its width changes. */
function PdfPage({ pdf, number, ratio }: PdfPageProps) {
  const frameRef = useRef<HTMLDivElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const textRef = useRef<HTMLDivElement>(null);
  const [near, setNear] = useState(false);
  const [width, setWidth] = useState(0);
  const [pageRatio, setPageRatio] = useState(ratio);

  useEffect(() => {
    const frame = frameRef.current;
    if (!frame) return;

    const visibility = new IntersectionObserver(
      ([entry]) => setNear(entry?.isIntersecting ?? false),
      { root: frame.closest(".document-pane"), rootMargin: "800px 0px" },
    );
    const size = new ResizeObserver(([entry]) => {
      setWidth(Math.round(entry?.contentRect.width ?? 0));
    });
    visibility.observe(frame);
    size.observe(frame);

    return () => {
      visibility.disconnect();
      size.disconnect();
    };
  }, []);

  useEffect(() => {
    const canvas = canvasRef.current;
    const text = textRef.current;
    if (!near || !width || !canvas || !text) return;

    let active = true;
    let cancel = () => {};

    async function draw(
      target: HTMLCanvasElement,
      container: HTMLDivElement,
    ): Promise<void> {
      const page = await pdf.getPage(number);
      if (!active) return;

      const natural = page.getViewport({ scale: 1 });
      const viewport = page.getViewport({ scale: width / natural.width });
      const density = Math.min(window.devicePixelRatio || 1, 2);
      setPageRatio(natural.height / natural.width);

      target.width = Math.round(viewport.width * density);
      target.height = Math.round(viewport.height * density);
      container.replaceChildren();
      container.style.setProperty("--total-scale-factor", `${viewport.scale}`);

      const drawing = page.render({
        canvas: target,
        viewport,
        transform: [density, 0, 0, density, 0, 0],
      });
      const layer = new TextLayer({
        textContentSource: page.streamTextContent(),
        container,
        viewport,
      });
      cancel = () => {
        drawing.cancel();
        layer.cancel();
      };

      await Promise.all([drawing.promise, layer.render()]);
    }

    draw(canvas, text).catch((error: unknown) => {
      // Cancelled drawings also land here: only report the others.
      if (active) console.error("PDF page could not be drawn", error);
    });

    return () => {
      active = false;
      cancel();
    };
  }, [pdf, number, near, width]);

  return (
    <div
      ref={frameRef}
      className="page pdf-page"
      data-page={number}
      style={{ aspectRatio: `1 / ${pageRatio}` }}
    >
      <canvas ref={canvasRef} aria-hidden="true" />
      <div ref={textRef} className="textLayer" />
    </div>
  );
}

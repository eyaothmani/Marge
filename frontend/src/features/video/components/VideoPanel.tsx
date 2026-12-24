import { useRef } from "react";
import type { Language } from "../../../shared/language";
import { Teacher } from "../../../shared/ui/Teacher";
import { Waiting } from "../../../shared/ui/Waiting";
import type { CourseSection } from "../../course/types/course";
import type { Help } from "../../help/types/help";
import { videoUrls } from "../api/videoApi";
import { useVideo } from "../hooks/useVideo";
import type { VideoTarget } from "../types/video";

interface VideoPanelProps {
  documentId: string;
  language: Language;
  sections: CourseSection[];
  help: Help[];
  target: VideoTarget;
  onTargetChange: (target: VideoTarget) => void;
}

export function VideoPanel({
  documentId,
  language,
  sections,
  help,
  target,
  onTargetChange,
}: VideoPanelProps) {
  return (
    <div className="video-panel">
      <div className="video-choice">
        <label htmlFor="video-target">Vidéo</label>
        <select
          id="video-target"
          value={target}
          onChange={(event) => onTargetChange(event.target.value)}
        >
          <option value="course">Tout le cours</option>
          {sections.map((section, index) => (
            <option key={index} value={`section-${index}`}>
              Partie {index + 1} : {section.title}
            </option>
          ))}
          {help.map((item) => (
            <option key={item.number} value={`help-${item.number}`}>
              Réexplication : {item.content.title}
            </option>
          ))}
        </select>
      </div>

      <VideoPlayer
        key={`${language}-${target}`}
        documentId={documentId}
        language={language}
        target={target}
      />
    </div>
  );
}

interface VideoPlayerProps {
  documentId: string;
  language: Language;
  target: VideoTarget;
}

function VideoPlayer({ documentId, language, target }: VideoPlayerProps) {
  const playerRef = useRef<HTMLVideoElement>(null);
  const { video, error, start } = useVideo(documentId, language, target);
  const failure = error ?? video?.error;

  function openChapter(time: number): void {
    const player = playerRef.current;
    if (!player) return;
    player.currentTime = time;
    void player.play();
  }

  if (video?.status === "ready") {
    const urls = videoUrls(documentId, language, target);

    return (
      <>
        <video
          ref={playerRef}
          controls
          crossOrigin="anonymous"
          preload="metadata"
          src={urls.file}
        >
          <track
            default
            kind="subtitles"
            srcLang={language}
            label={language === "fr" ? "Français" : "English"}
            src={urls.subtitles}
          />
        </video>

        {video.chapters.length > 1 && (
          <>
            <h2>Chapitres</h2>
            <ol className="chapters">
              {video.chapters.map((chapter) => (
                <li key={chapter.start}>
                  <button
                    type="button"
                    onClick={() => openChapter(chapter.start)}
                  >
                    <span>{formatTime(chapter.start)}</span>
                    <span lang={language}>{chapter.title}</span>
                  </button>
                </li>
              ))}
            </ol>
          </>
        )}
      </>
    );
  }

  return (
    <div className="video-page">
      <Teacher size={150} />
      <div>
        {video?.status === "running" ? (
          <Waiting
            title="Création de la vidéo"
            detail="Tu peux continuer à lire le cours, elle apparaîtra ici."
            progress={video.progress}
          />
        ) : (
          <>
            <h2>
              {target === "course"
                ? "Ta prof t'explique tout le cours"
                : "Ta prof t'explique cette partie"}
            </h2>
            <p>
              Elle dessine chaque idée dans le cahier pendant qu'elle parle.
            </p>
            {failure && <p role="alert">{failure}</p>}
            <button
              type="button"
              className="button"
              disabled={!video && !error}
              onClick={() => void start()}
            >
              Créer la vidéo
            </button>
          </>
        )}
      </div>
    </div>
  );
}

function formatTime(seconds: number): string {
  const minutes = Math.floor(seconds / 60);
  return `${minutes}:${String(Math.floor(seconds % 60)).padStart(2, "0")}`;
}

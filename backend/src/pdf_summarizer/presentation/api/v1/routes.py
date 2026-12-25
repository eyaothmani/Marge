# backend/src/pdf_summarizer/presentation/api/v1/routes.py

import logging
from dataclasses import asdict
from typing import Annotated
from uuid import UUID

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    UploadFile,
    status,
)
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse

from apps.api.bootstrap import (
    get_ask_document_use_case,
    get_check_explanation_use_case,
    get_document_extractor,
    get_document_repository,
    get_document_storage,
    get_explain_again_use_case,
    get_generate_course_use_case,
    get_make_video_use_case,
    get_process_selection_use_case,
    get_read_aloud_use_case,
    get_upload_document_use_case,
)
from pdf_summarizer.application.course_mapper import course_to_dict
from pdf_summarizer.application.ports.document_repository import DocumentRepository
from pdf_summarizer.application.ports.document_storage import DocumentStorage
from pdf_summarizer.application.ports.pdf_extractor import PdfExtractor
from pdf_summarizer.application.use_cases.ask_document import AskDocument
from pdf_summarizer.application.use_cases.check_explanation import CheckExplanation
from pdf_summarizer.application.use_cases.explain_again import ExplainAgain
from pdf_summarizer.application.use_cases.generate_course import GenerateCourse
from pdf_summarizer.application.use_cases.make_video import (
    MakeVideo,
    VideoJob,
    VideoStatus,
)
from pdf_summarizer.application.use_cases.process_selection import ProcessSelection
from pdf_summarizer.application.use_cases.read_aloud import ReadAloud
from pdf_summarizer.application.use_cases.upload_document import UploadDocument
from pdf_summarizer.domain.entities.document import Document
from pdf_summarizer.domain.entities.help import Help
from pdf_summarizer.domain.exceptions import DocumentNotFoundError
from pdf_summarizer.infrastructure.pdf.document_inspector import (
    CONTENT_TYPES,
    inspect_document,
)
from pdf_summarizer.presentation.api.v1.schemas.course import (
    CourseLanguage,
    CourseResponse,
    FeedbackResponse,
    HelpRequest,
    HelpResponse,
    QuizQuestionResponse,
    SelectionRequest,
    SelectionResponse,
    VideoResponse,
)
from pdf_summarizer.presentation.api.v1.schemas.document import (
    PageResponse,
    UploadDocumentResponse,
)
from pdf_summarizer.presentation.api.v1.schemas.rag import (
    AskDocumentRequest,
    AskDocumentResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/documents",
    tags=["documents"],
)

MAX_FILE_SIZE = 20 * 1024 * 1024  # 20 MB
MAX_RECORDING_SIZE = 10 * 1024 * 1024  # 10 MB

Language = Annotated[CourseLanguage, Query()]
VideoTarget = Annotated[
    str,
    Query(
        pattern=r"^(course|section-\d{1,3}|help-\d{1,4})$",
        description="course, section-{index} or help-{number}",
    ),
]

SpeechTarget = Annotated[
    str,
    Query(
        pattern=r"^(summary|section-\d{1,3}|help-\d{1,4})$",
        description="summary, section-{index} or help-{number}",
    ),
]


@router.get("", response_model=list[UploadDocumentResponse])
def list_documents(
    repository: DocumentRepository = Depends(get_document_repository),
) -> list[UploadDocumentResponse]:
    return [_to_response(document) for document in repository.list_all()]


@router.post(
    "/upload",
    response_model=UploadDocumentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_document(
    background: BackgroundTasks,
    file: UploadFile = File(...),
    use_case: UploadDocument = Depends(get_upload_document_use_case),
    questions: AskDocument = Depends(get_ask_document_use_case),
) -> UploadDocumentResponse:
    filename = file.filename or ""

    # The extension decides: Windows browsers often send no useful type for a .pptx.
    if not filename.lower().endswith(tuple(CONTENT_TYPES)):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Dépose un fichier PDF ou PowerPoint (.pptx).",
        )

    content = await file.read(MAX_FILE_SIZE + 1)

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="Ce fichier dépasse 20 Mo. Dépose un chapitre à la fois.",
        )

    try:
        info = await run_in_threadpool(inspect_document, filename, content)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ce fichier est vide, protégé ou abîmé. Essaie de l'exporter à nouveau.",
        ) from exc

    if not info.has_text:
        raise HTTPException(
            status_code=422,
            detail="Ce PDF est un scan : il ne contient pas de texte à lire. "
            "Dépose la version d'origine du cours.",
        )

    document = await run_in_threadpool(
        use_case.execute,
        filename=filename,
        content_type=info.content_type,
        content=content,
        page_count=info.page_count,
    )

    background.add_task(_prepare_questions, questions, document.id)

    return _to_response(document)


@router.get("/{document_id}", response_model=UploadDocumentResponse)
def get_document(
    document_id: UUID,
    repository: DocumentRepository = Depends(get_document_repository),
) -> UploadDocumentResponse:
    return _to_response(_require(repository, document_id))


@router.get("/{document_id}/file")
def get_file(
    document_id: UUID,
    repository: DocumentRepository = Depends(get_document_repository),
    storage: DocumentStorage = Depends(get_document_storage),
) -> FileResponse:
    document = _require(repository, document_id)
    return FileResponse(
        storage.path_for(document.id, document.filename),
        media_type=document.content_type,
    )


@router.get("/{document_id}/pages", response_model=list[PageResponse])
def get_pages(
    document_id: UUID,
    repository: DocumentRepository = Depends(get_document_repository),
    storage: DocumentStorage = Depends(get_document_storage),
    extractor: PdfExtractor = Depends(get_document_extractor),
) -> list[PageResponse]:
    document = _require(repository, document_id)
    chunks = extractor.extract(
        file_path=str(storage.path_for(document.id, document.filename)),
        document_id=document.id,
    )
    return [PageResponse(page=chunk.page_number, content=chunk.content) for chunk in chunks]


@router.get("/{document_id}/course", response_model=CourseResponse)
def get_course(
    document_id: UUID,
    language: Language = CourseLanguage.FRENCH,
    use_case: GenerateCourse = Depends(get_generate_course_use_case),
) -> CourseResponse:
    """Return the course if it was already generated, without calling the model."""
    course = use_case.find(document_id, language.to_domain())

    if course is None:
        raise DocumentNotFoundError("This course has not been generated yet.")

    return CourseResponse.model_validate(course_to_dict(course))


@router.post("/{document_id}/course", response_model=CourseResponse)
def generate_course(
    document_id: UUID,
    language: Language = CourseLanguage.FRENCH,
    use_case: GenerateCourse = Depends(get_generate_course_use_case),
) -> CourseResponse:
    course = use_case.execute(document_id, language.to_domain())
    return CourseResponse.model_validate(course_to_dict(course))


@router.post("/{document_id}/quiz", response_model=list[QuizQuestionResponse])
def open_quiz(
    document_id: UUID,
    language: Language = CourseLanguage.FRENCH,
    use_case: GenerateCourse = Depends(get_generate_course_use_case),
) -> list[QuizQuestionResponse]:
    """Return the quiz, written the first time it is needed."""
    quiz = use_case.quiz(document_id, language.to_domain())
    return [QuizQuestionResponse.model_validate(asdict(question)) for question in quiz]


@router.get("/{document_id}/help", response_model=list[HelpResponse])
def list_help(
    document_id: UUID,
    language: Language = CourseLanguage.FRENCH,
    use_case: ExplainAgain = Depends(get_explain_again_use_case),
) -> list[HelpResponse]:
    return [_help_response(item) for item in use_case.list_all(document_id, language.to_domain())]


@router.post(
    "/{document_id}/help",
    response_model=HelpResponse,
    status_code=status.HTTP_201_CREATED,
)
def explain_again(
    document_id: UUID,
    request: HelpRequest,
    use_case: ExplainAgain = Depends(get_explain_again_use_case),
) -> HelpResponse:
    return _help_response(
        use_case.execute(
            document_id,
            request.language.to_domain(),
            request.section_index,
            request.kind,
            request.difficulty,
        )
    )


@router.post("/{document_id}/speech", status_code=status.HTTP_204_NO_CONTENT)
def prepare_speech(
    document_id: UUID,
    target: SpeechTarget,
    language: Language = CourseLanguage.FRENCH,
    use_case: ReadAloud = Depends(get_read_aloud_use_case),
) -> None:
    """Record a part of the course, unless it was already recorded."""
    use_case.prepare(document_id, language.to_domain(), target)


@router.get("/{document_id}/speech")
def get_speech(
    document_id: UUID,
    target: SpeechTarget,
    language: Language = CourseLanguage.FRENCH,
    use_case: ReadAloud = Depends(get_read_aloud_use_case),
) -> FileResponse:
    path = use_case.path(document_id, language.to_domain(), target)

    if not path.is_file():
        raise DocumentNotFoundError("This part has not been recorded yet.")

    return FileResponse(path, media_type="audio/mpeg")


@router.post("/{document_id}/explanation", response_model=FeedbackResponse)
def check_explanation(
    document_id: UUID,
    section_index: Annotated[int, Form(ge=0)],
    language: Annotated[CourseLanguage, Form()] = CourseLanguage.FRENCH,
    text: Annotated[str, Form(max_length=4000)] = "",
    recording: Annotated[UploadFile | None, File()] = None,
    use_case: CheckExplanation = Depends(get_check_explanation_use_case),
) -> FeedbackResponse:
    """Compare the explanation of a student, written or recorded, with the lesson."""
    audio = recording.file.read(MAX_RECORDING_SIZE + 1) if recording else None

    if audio and len(audio) > MAX_RECORDING_SIZE:
        raise HTTPException(status_code=413, detail="Cet enregistrement est trop long.")

    feedback = use_case.execute(document_id, language.to_domain(), section_index, text, audio)
    return FeedbackResponse.model_validate(asdict(feedback))


@router.post(
    "/{document_id}/ask",
    response_model=AskDocumentResponse,
    status_code=status.HTTP_200_OK,
)
def ask_document(
    document_id: UUID,
    request: AskDocumentRequest,
    use_case: AskDocument = Depends(get_ask_document_use_case),
) -> AskDocumentResponse:
    result = use_case.execute(
        document_id=document_id,
        question=request.question,
        top_k=request.top_k,
    )

    return AskDocumentResponse(
        answer=result.answer,
        sources=[
            {
                "page": source.page_number,
                "chunk_id": str(source.id),
                "content": source.content,
            }
            for source in result.sources
        ],
    )


@router.post("/{document_id}/selection", response_model=SelectionResponse)
def process_selection(
    document_id: UUID,
    request: SelectionRequest,
    repository: DocumentRepository = Depends(get_document_repository),
    use_case: ProcessSelection = Depends(get_process_selection_use_case),
) -> SelectionResponse:
    _require(repository, document_id)

    if not request.selected_text.strip():
        raise HTTPException(status_code=422, detail="Sélectionne d'abord un passage.")

    return SelectionResponse(
        content=use_case.execute(
            request.action,
            request.selected_text,
            request.language.to_domain(),
        )
    )


@router.get("/{document_id}/video", response_model=VideoResponse)
def get_video(
    document_id: UUID,
    language: Language = CourseLanguage.FRENCH,
    target: VideoTarget = "course",
    use_case: MakeVideo = Depends(get_make_video_use_case),
) -> VideoResponse:
    job = use_case.status(document_id, language.to_domain(), target)
    return _video_response(job, use_case, document_id, language, target)


@router.post(
    "/{document_id}/video",
    response_model=VideoResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def make_video(
    document_id: UUID,
    language: Language = CourseLanguage.FRENCH,
    target: VideoTarget = "course",
    use_case: MakeVideo = Depends(get_make_video_use_case),
) -> VideoResponse:
    job = use_case.start(document_id, language.to_domain(), target)
    return _video_response(job, use_case, document_id, language, target)


@router.get("/{document_id}/video/file")
def get_video_file(
    document_id: UUID,
    language: Language = CourseLanguage.FRENCH,
    target: VideoTarget = "course",
    use_case: MakeVideo = Depends(get_make_video_use_case),
) -> FileResponse:
    return _video_asset(use_case, document_id, language, target, "video.mp4", "video/mp4")


@router.get("/{document_id}/video/subtitles")
def get_video_subtitles(
    document_id: UUID,
    language: Language = CourseLanguage.FRENCH,
    target: VideoTarget = "course",
    use_case: MakeVideo = Depends(get_make_video_use_case),
) -> FileResponse:
    return _video_asset(use_case, document_id, language, target, "subtitles.vtt", "text/vtt")


def _to_response(document: Document) -> UploadDocumentResponse:
    return UploadDocumentResponse(
        id=str(document.id),
        filename=document.filename,
        content_type=document.content_type,
        page_count=document.page_count,
    )


def _help_response(item: Help) -> HelpResponse:
    return HelpResponse.model_validate(asdict(item))


def _require(repository: DocumentRepository, document_id: UUID) -> Document:
    document = repository.get_by_id(document_id)

    if document is None:
        raise DocumentNotFoundError("Document not found.")

    return document


def _prepare_questions(questions: AskDocument, document_id: UUID) -> None:
    """Index a long document early. A failure here is retried when a question is asked."""
    try:
        questions.prepare(document_id)
    except Exception:
        logger.exception("Background indexing failed")


def _video_response(
    job: VideoJob,
    use_case: MakeVideo,
    document_id: UUID,
    language: CourseLanguage,
    target: str,
) -> VideoResponse:
    ready = job.status is VideoStatus.READY

    return VideoResponse(
        status=job.status.value,
        progress=job.progress,
        error=job.error,
        chapters=use_case.chapters(document_id, language.to_domain(), target) if ready else [],
    )


def _video_asset(
    use_case: MakeVideo,
    document_id: UUID,
    language: CourseLanguage,
    target: str,
    name: str,
    media_type: str,
) -> FileResponse:
    path = use_case.directory(document_id, language.to_domain(), target) / name

    if not path.is_file():
        raise DocumentNotFoundError("This video has not been created yet.")

    return FileResponse(path, media_type=media_type)

# backend/apps/api/bootstrap.py

from __future__ import annotations

from collections.abc import Callable
from functools import wraps
from threading import RLock
from typing import TYPE_CHECKING

from apps.api.settings import get_settings
from pdf_summarizer.application.use_cases.ask_document import AskDocument
from pdf_summarizer.application.use_cases.check_explanation import CheckExplanation
from pdf_summarizer.application.use_cases.ensure_document_indexed import (
    EnsureDocumentIndexed,
)
from pdf_summarizer.application.use_cases.explain_again import ExplainAgain
from pdf_summarizer.application.use_cases.generate_course import GenerateCourse
from pdf_summarizer.application.use_cases.index_document_for_rag import (
    IndexDocumentForRAG,
)
from pdf_summarizer.application.use_cases.make_video import MakeVideo
from pdf_summarizer.application.use_cases.process_selection import ProcessSelection
from pdf_summarizer.application.use_cases.read_aloud import ReadAloud
from pdf_summarizer.application.use_cases.upload_document import UploadDocument
from pdf_summarizer.domain.services.document_validator import DocumentValidator
from pdf_summarizer.domain.value_objects.document_language import DocumentLanguage
from pdf_summarizer.infrastructure.llm.gemini_client import GeminiClient
from pdf_summarizer.infrastructure.llm.gemini_course_generator import (
    GeminiCourseGenerator,
)
from pdf_summarizer.infrastructure.llm.gemini_interaction_engine import (
    GeminiInteractionEngine,
)
from pdf_summarizer.infrastructure.nlp.text_chunker import WordTextChunker
from pdf_summarizer.infrastructure.nlp.text_processor import BasicTextProcessor
from pdf_summarizer.infrastructure.pdf.document_extractor import DocumentExtractor
from pdf_summarizer.infrastructure.pdf.pptx_extractor import PptxExtractor
from pdf_summarizer.infrastructure.pdf.pymupdf_extractor import PyMuPDFExtractor
from pdf_summarizer.infrastructure.persistence.json_course_repository import (
    JsonCourseRepository,
)
from pdf_summarizer.infrastructure.persistence.json_document_repository import (
    JsonDocumentRepository,
)
from pdf_summarizer.infrastructure.persistence.json_help_repository import (
    JsonHelpRepository,
)
from pdf_summarizer.infrastructure.persistence.local_document_storage import (
    LocalDocumentStorage,
)
from pdf_summarizer.infrastructure.speech.derja_speech_synthesizer import (
    DerjaSpeechSynthesizer,
)
from pdf_summarizer.infrastructure.speech.edge_speech_synthesizer import (
    EdgeSpeechSynthesizer,
)
from pdf_summarizer.infrastructure.speech.ffmpeg_audio_converter import FfmpegAudioConverter
from pdf_summarizer.infrastructure.video.notebook_video_renderer import (
    NotebookVideoRenderer,
)

if TYPE_CHECKING:
    from pdf_summarizer.infrastructure.embeddings.sentence_transformer_service import (
        SentenceTransformerEmbeddingService,
    )
    from pdf_summarizer.infrastructure.rag.simple_rag_service import SimpleRAGService
    from pdf_summarizer.infrastructure.vector_store.faiss_vector_store import (
        FAISSVectorStore,
    )

_lock = RLock()


def singleton[T](factory: Callable[[], T]) -> Callable[[], T]:
    """Build once, even when two requests ask for it at the same moment."""
    instances: list[T] = []

    @wraps(factory)
    def get() -> T:
        with _lock:
            if not instances:
                instances.append(factory())
            return instances[0]

    return get


@singleton
def get_document_repository() -> JsonDocumentRepository:
    return JsonDocumentRepository(get_settings().storage_dir)


@singleton
def get_document_storage() -> LocalDocumentStorage:
    return LocalDocumentStorage(get_settings().storage_dir)


@singleton
def get_course_repository() -> JsonCourseRepository:
    return JsonCourseRepository(get_settings().storage_dir)


@singleton
def get_help_repository() -> JsonHelpRepository:
    return JsonHelpRepository(get_settings().storage_dir)


@singleton
def get_document_extractor() -> DocumentExtractor:
    return DocumentExtractor({".pdf": PyMuPDFExtractor(), ".pptx": PptxExtractor()})


# The embedding model and FAISS are imported on first use: loading PyTorch takes several
# seconds, and only the questions need it.


@singleton
def get_embedding_service() -> SentenceTransformerEmbeddingService:
    from pdf_summarizer.infrastructure.embeddings.sentence_transformer_service import (
        SentenceTransformerEmbeddingService,
    )

    return SentenceTransformerEmbeddingService(get_settings().embedding_model)


@singleton
def get_vector_store() -> FAISSVectorStore:
    from pdf_summarizer.infrastructure.vector_store.faiss_vector_store import (
        FAISSVectorStore,
    )

    return FAISSVectorStore(dimension=get_settings().embedding_dimension)


@singleton
def get_gemini_client() -> GeminiClient:
    settings = get_settings()
    return GeminiClient(
        settings.gemini_api_key, settings.gemini_model_list, thinking=settings.gemini_thinking
    )


@singleton
def get_quick_gemini_client() -> GeminiClient:
    settings = get_settings()
    return GeminiClient(settings.gemini_api_key, settings.gemini_quick_model_list)


@singleton
def get_rag_service() -> SimpleRAGService:
    from pdf_summarizer.infrastructure.rag.simple_rag_service import SimpleRAGService

    return SimpleRAGService(
        # E5 models expect these prefixes.
        embedding_service=get_embedding_service().with_prefix("query: "),
        vector_store=get_vector_store(),
        text_generator=get_quick_gemini_client(),
    )


@singleton
def get_index_document_for_rag() -> IndexDocumentForRAG:
    return IndexDocumentForRAG(
        pdf_extractor=get_document_extractor(),
        text_processor=BasicTextProcessor(),
        text_chunker=WordTextChunker(chunk_size=200, overlap=40),
        embedding_service=get_embedding_service().with_prefix("passage: "),
        vector_store=get_vector_store(),
    )


@singleton
def get_ensure_document_indexed() -> EnsureDocumentIndexed:
    return EnsureDocumentIndexed(
        document_repository=get_document_repository(),
        document_storage=get_document_storage(),
        indexer_factory=get_index_document_for_rag,
    )


def get_ask_document_use_case() -> AskDocument:
    return AskDocument(
        document_repository=get_document_repository(),
        document_storage=get_document_storage(),
        extractor=get_document_extractor(),
        text_generator=get_quick_gemini_client(),
        ensure_indexed=get_ensure_document_indexed(),
        rag_factory=get_rag_service,
    )


def get_upload_document_use_case() -> UploadDocument:
    return UploadDocument(
        document_repository=get_document_repository(),
        document_storage=get_document_storage(),
        index_document=None,  # Indexed in the background, see EnsureDocumentIndexed.
        document_validator=DocumentValidator(),
    )


@singleton
def get_generate_course_use_case() -> GenerateCourse:
    return GenerateCourse(
        document_repository=get_document_repository(),
        document_storage=get_document_storage(),
        extractor=get_document_extractor(),
        course_repository=get_course_repository(),
        course_generator=GeminiCourseGenerator(get_gemini_client()),
        quiz_writer=GeminiCourseGenerator(get_quick_gemini_client()),
    )


@singleton
def get_explain_again_use_case() -> ExplainAgain:
    return ExplainAgain(
        document_repository=get_document_repository(),
        document_storage=get_document_storage(),
        extractor=get_document_extractor(),
        course_repository=get_course_repository(),
        help_repository=get_help_repository(),
        course_generator=GeminiCourseGenerator(get_quick_gemini_client()),
    )


@singleton
def get_process_selection_use_case() -> ProcessSelection:
    return ProcessSelection(GeminiInteractionEngine(get_quick_gemini_client()))


@singleton
def get_speech_synthesizer() -> DerjaSpeechSynthesizer:
    settings = get_settings()

    return DerjaSpeechSynthesizer(
        EdgeSpeechSynthesizer(
            {
                DocumentLanguage.FRENCH: settings.voice_fr,
                DocumentLanguage.ENGLISH: settings.voice_en,
                DocumentLanguage.TUNISIAN: settings.voice_tn,
            }
        ),
        GeminiCourseGenerator(get_quick_gemini_client()),
        terms_apart=settings.voice_tn_terms_apart,
    )


@singleton
def get_read_aloud_use_case() -> ReadAloud:
    return ReadAloud(
        course_repository=get_course_repository(),
        help_repository=get_help_repository(),
        course_generator=GeminiCourseGenerator(get_quick_gemini_client()),
        speech=get_speech_synthesizer(),
        base_dir=get_settings().storage_dir,
    )


@singleton
def get_check_explanation_use_case() -> CheckExplanation:
    return CheckExplanation(
        course_repository=get_course_repository(),
        course_generator=GeminiCourseGenerator(get_quick_gemini_client()),
        audio_converter=FfmpegAudioConverter(),
    )


@singleton
def get_make_video_use_case() -> MakeVideo:
    settings = get_settings()

    return MakeVideo(
        course_repository=get_course_repository(),
        help_repository=get_help_repository(),
        course_generator=GeminiCourseGenerator(get_gemini_client()),
        renderer=NotebookVideoRenderer(get_speech_synthesizer()),
        base_dir=settings.storage_dir,
    )

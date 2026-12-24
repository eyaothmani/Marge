export interface RAGSource {
  page: number;
  chunk_id: string;
  content: string;
}

export interface RAGResponse {
  answer: string;
  sources: RAGSource[];
}

export interface AskDocumentRequest {
  question: string;
  top_k?: number;
}

export interface Exchange {
  question: string;
  response: RAGResponse;
}

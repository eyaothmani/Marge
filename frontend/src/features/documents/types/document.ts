export interface DocumentSummary {
  id: string;
  filename: string;
  content_type: string;
  page_count: number;
}

export interface DocumentPage {
  page: number;
  content: string;
}

/** A page the reader must scroll to. `key` changes on every request. */
export interface PageTarget {
  page: number;
  key: number;
}

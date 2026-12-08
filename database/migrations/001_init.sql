CREATE TABLE IF NOT EXISTS benefit_programs (
  id CHAR(36) PRIMARY KEY DEFAULT (UUID()),
  slug VARCHAR(160) UNIQUE NOT NULL,
  name TEXT NOT NULL,
  provider TEXT NOT NULL,
  category TEXT NOT NULL,
  summary TEXT NOT NULL,
  benefit_text TEXT NOT NULL,
  application_period JSON NOT NULL,
  eligibility_rules JSON NOT NULL DEFAULT (JSON_ARRAY()),
  documents JSON NOT NULL DEFAULT (JSON_ARRAY()),
  manual_checks JSON NOT NULL DEFAULT (JSON_ARRAY()),
  source_note TEXT NOT NULL,
  official_url TEXT NOT NULL,
  apply_url TEXT NOT NULL,
  verified_at DATE NOT NULL,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6)
);

CREATE TABLE IF NOT EXISTS source_documents (
  id CHAR(36) PRIMARY KEY DEFAULT (UUID()),
  benefit_id CHAR(36) NOT NULL,
  source_url VARCHAR(700) NOT NULL,
  title TEXT NOT NULL,
  content_hash CHAR(64) NOT NULL,
  raw_text TEXT NOT NULL,
  fetched_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  http_status INTEGER NOT NULL,
  UNIQUE (source_url, content_hash),
  FOREIGN KEY (benefit_id) REFERENCES benefit_programs(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS document_chunks (
  id CHAR(36) PRIMARY KEY DEFAULT (UUID()),
  document_id CHAR(36) NOT NULL,
  chunk_index INTEGER NOT NULL,
  content TEXT NOT NULL,
  embedding JSON,
  created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  UNIQUE (document_id, chunk_index),
  FOREIGN KEY (document_id) REFERENCES source_documents(id) ON DELETE CASCADE,
  CHECK (embedding IS NULL OR (JSON_TYPE(embedding) = 'ARRAY' AND JSON_LENGTH(embedding) = 1024))
);

CREATE TABLE IF NOT EXISTS crawl_runs (
  id CHAR(36) PRIMARY KEY DEFAULT (UUID()),
  started_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  finished_at DATETIME(6),
  status TEXT NOT NULL CHECK (status IN ('running', 'succeeded', 'partial', 'failed')),
  discovered_count INTEGER NOT NULL DEFAULT 0,
  changed_count INTEGER NOT NULL DEFAULT 0,
  error_count INTEGER NOT NULL DEFAULT 0,
  details JSON NOT NULL DEFAULT (JSON_OBJECT())
);

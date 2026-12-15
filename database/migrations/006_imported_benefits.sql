CREATE TABLE IF NOT EXISTS imported_benefits (
  source_code ENUM('bokjiro','gov24','youth') NOT NULL,
  external_id VARCHAR(100) NOT NULL,
  name VARCHAR(500) NOT NULL,
  provider VARCHAR(250) NOT NULL,
  summary TEXT NOT NULL,
  official_url TEXT NOT NULL,
  scopes JSON NOT NULL,
  period_text TEXT NULL,
  source_modified VARCHAR(64) NULL,
  checked_at DATE NOT NULL,
  PRIMARY KEY (source_code, external_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

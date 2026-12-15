CREATE TABLE IF NOT EXISTS notice_facts (
  notice_id VARCHAR(60) PRIMARY KEY,
  source_hash CHAR(64) NOT NULL,
  extractor INT NOT NULL,
  facts JSON NOT NULL,
  processed_at DATETIME NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS source_passages (
    owner_hash CHAR(64) NOT NULL,
    source_id CHAR(64) NOT NULL,
    owner_url TEXT NOT NULL,
    url TEXT NOT NULL,
    name VARCHAR(500) NOT NULL,
    format VARCHAR(20) NOT NULL,
    version_hash CHAR(64) NOT NULL,
    content_hash CHAR(64) NOT NULL,
    extractor SMALLINT NOT NULL,
    status VARCHAR(24) NOT NULL,
    reason VARCHAR(100) NOT NULL,
    passages JSON NOT NULL,
    facts JSON NOT NULL,
    checked_at DATETIME NOT NULL,
    PRIMARY KEY(owner_hash,source_id),
    INDEX by_content(content_hash,extractor)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

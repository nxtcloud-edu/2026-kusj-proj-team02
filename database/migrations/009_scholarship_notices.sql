CREATE TABLE IF NOT EXISTS scholarship_notices (
 id VARCHAR(60) PRIMARY KEY,
 board VARCHAR(30) NOT NULL,
 title VARCHAR(600) NOT NULL,
 posted DATE NOT NULL,
 url VARCHAR(500) NOT NULL,
 digest CHAR(64) NOT NULL,
 summary TEXT NOT NULL,
 body MEDIUMTEXT,
 attachments JSON,
 version_hash CHAR(64),
 checked DATETIME,
 changed DATETIME,
 prior_hash CHAR(64),
 INDEX by_date(posted)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

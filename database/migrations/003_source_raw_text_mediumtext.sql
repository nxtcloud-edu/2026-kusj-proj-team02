-- Korean UTF-8 text within the 80-chunk budget can exceed TEXT's 65,535 bytes.
ALTER TABLE source_documents MODIFY raw_text MEDIUMTEXT NOT NULL;

ALTER TABLE imported_benefits
  MODIFY source_code ENUM('bokjiro','gov24','youth','local','lh') NOT NULL,
  ADD COLUMN facts JSON NULL,
  ADD COLUMN closes_on DATE NULL,
  ADD COLUMN withdrawn BOOLEAN NOT NULL DEFAULT FALSE;

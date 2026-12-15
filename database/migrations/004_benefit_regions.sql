ALTER TABLE benefit_programs
  ADD COLUMN regions JSON NOT NULL DEFAULT (JSON_ARRAY('national')),
  ADD CONSTRAINT benefit_regions_contract CHECK (
    JSON_SCHEMA_VALID('{"type":"array","minItems":1,"items":{"enum":["national","seoul","sejong"]}}', regions)
  );

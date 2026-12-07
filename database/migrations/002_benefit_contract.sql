-- Unknown profile inputs are allowed; malformed reviewed rules must fail on write.
CREATE OR REPLACE FUNCTION valid_benefit_rules(rules jsonb) RETURNS boolean
LANGUAGE plpgsql IMMUTABLE STRICT AS $$
DECLARE
  r jsonb;
  v jsonb;
  expected_type text;
  op text;
BEGIN
  IF jsonb_typeof(rules) <> 'array' THEN RETURN false; END IF;
  FOR r IN SELECT jsonb_array_elements(rules) LOOP
    IF jsonb_typeof(r) <> 'object' OR NOT r ?& ARRAY['field','op','value','label']
       OR jsonb_typeof(r->'label') <> 'string' OR btrim(r->>'label') = '' THEN RETURN false; END IF;
    expected_type := CASE
      WHEN r->>'field' IN ('age','incomeBracket','gradeScore') THEN 'number'
      WHEN r->>'field' IN ('ownsHome','participatingRegion') THEN 'boolean'
      WHEN r->>'field' IN ('citizenship','studentStatus','housing') THEN 'string' END;
    IF expected_type IS NULL THEN RETURN false; END IF;
    op := r->>'op';
    v := r->'value';
    IF op = 'eq' THEN
      IF jsonb_typeof(v) <> expected_type THEN RETURN false; END IF;
    ELSIF op IN ('gte','lte') THEN
      IF expected_type <> 'number' OR jsonb_typeof(v) <> 'number' THEN RETURN false; END IF;
    ELSIF op IN ('oneOf','between') THEN
      IF jsonb_typeof(v) <> 'array' THEN RETURN false; END IF;
      IF jsonb_array_length(v) = 0 OR EXISTS (
        SELECT 1 FROM jsonb_array_elements(v) x WHERE jsonb_typeof(x) <> expected_type
      ) THEN RETURN false; END IF;
      IF op = 'between' AND (expected_type <> 'number' OR jsonb_array_length(v) <> 2 OR v->0 > v->1)
        THEN RETURN false; END IF;
    ELSE RETURN false;
    END IF;
  END LOOP;
  RETURN true;
END $$;

DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'benefit_contract' AND conrelid = 'benefit_programs'::regclass) THEN
    ALTER TABLE benefit_programs ADD CONSTRAINT benefit_contract CHECK (
      slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$' AND
      official_url ~ '^https://[a-zA-Z0-9.-]+(/|$)' AND apply_url ~ '^https://[a-zA-Z0-9.-]+(/|$)' AND
      valid_benefit_rules(eligibility_rules) AND
      COALESCE(application_period->>'type' = 'always' OR (
        application_period->>'type' = 'range' AND application_period->>'start' ~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' AND
        application_period->>'end' ~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' AND
        (application_period->>'start')::date <= (application_period->>'end')::date
      ), false)
    );
  END IF;
END $$;

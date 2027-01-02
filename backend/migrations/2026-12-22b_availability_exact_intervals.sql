-- Preserve exact instants for one-off availability windows; date columns remain for recurring templates.
ALTER TABLE staff_availability_request ADD COLUMN starts_at_utc TEXT;
ALTER TABLE staff_availability_request ADD COLUMN ends_at_utc TEXT;
CREATE TRIGGER staff_availability_exact_interval_pair
BEFORE INSERT ON staff_availability_request
WHEN (NEW.starts_at_utc IS NULL) != (NEW.ends_at_utc IS NULL)
  OR (NEW.starts_at_utc IS NOT NULL AND NEW.ends_at_utc <= NEW.starts_at_utc)
BEGIN
  SELECT RAISE(ABORT, 'exact availability interval must be a positive paired UTC range');
END;

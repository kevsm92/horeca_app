-- Defence in depth for the recurring-availability correction request time fields.
-- Domain validation already enforces HH:MM; these triggers protect direct SQL writers too.
CREATE TRIGGER IF NOT EXISTS staff_availability_correction_time_insert_guard
BEFORE INSERT ON staff_weekly_availability_correction_request
WHEN NOT (
    (substr(NEW.requested_local_start, 1, 2) GLOB '[01][0-9]' OR
     substr(NEW.requested_local_start, 1, 2) GLOB '2[0-3]') AND
    substr(NEW.requested_local_start, 4, 2) GLOB '[0-5][0-9]' AND
    (substr(NEW.requested_local_end, 1, 2) GLOB '[01][0-9]' OR
     substr(NEW.requested_local_end, 1, 2) GLOB '2[0-3]') AND
    substr(NEW.requested_local_end, 4, 2) GLOB '[0-5][0-9]' AND
    length(NEW.requested_local_start) = 5 AND
    length(NEW.requested_local_end) = 5
)
BEGIN
    SELECT RAISE(ABORT, 'availability correction times must use valid 24-hour HH:MM');
END;

CREATE TRIGGER IF NOT EXISTS staff_availability_correction_time_update_guard
BEFORE UPDATE OF requested_local_start, requested_local_end
ON staff_weekly_availability_correction_request
WHEN NOT (
    (substr(NEW.requested_local_start, 1, 2) GLOB '[01][0-9]' OR
     substr(NEW.requested_local_start, 1, 2) GLOB '2[0-3]') AND
    substr(NEW.requested_local_start, 4, 2) GLOB '[0-5][0-9]' AND
    (substr(NEW.requested_local_end, 1, 2) GLOB '[01][0-9]' OR
     substr(NEW.requested_local_end, 1, 2) GLOB '2[0-3]') AND
    substr(NEW.requested_local_end, 4, 2) GLOB '[0-5][0-9]' AND
    length(NEW.requested_local_start) = 5 AND
    length(NEW.requested_local_end) = 5
)
BEGIN
    SELECT RAISE(ABORT, 'availability correction times must use valid 24-hour HH:MM');
END;

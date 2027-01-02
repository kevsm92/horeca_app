-- One handover per venue, station, outgoing shift and incoming shift.
-- A distinct station may still have its own handover for the same shift pair.
CREATE UNIQUE INDEX IF NOT EXISTS uq_staff_handover_shift_pair
ON staff_handovers(venue_id, station_id, outgoing_shift_id, incoming_shift_id);

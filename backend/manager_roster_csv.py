"""Manager-only offline CSV export of a trusted weekly roster snapshot.

No attendance inference, employee contact details, or external delivery.
"""
import csv
import io
from datetime import datetime

from manager_roster_snapshot import manager_roster_snapshot


FIELDS = ("shift_id", "staff_id", "station_id", "starts_at", "ends_at")


def _safe_cell(value):
    if not isinstance(value, str) or len(value) > 256:
        raise ValueError("invalid roster CSV field")
    if value.lstrip().startswith(("=", "+", "-", "@", "\t", "\r", "\n")):
        return "'" + value
    return value


def export_manager_roster_csv(*, principal, db, week_start):
    roster = manager_roster_snapshot(principal=principal, db=db, week_start=week_start)
    if roster["status"] == "missing":
        raise ValueError("no persisted roster to export")
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\r\n")
    writer.writerow(("week_start", "revision", "publication_status", *FIELDS))
    for shift in roster["shifts"]:
        if any(field not in shift for field in FIELDS):
            raise ValueError("incomplete shift")
        starts = datetime.fromisoformat(shift["starts_at"])
        ends = datetime.fromisoformat(shift["ends_at"])
        if starts.tzinfo is None or starts.utcoffset() is None or ends.tzinfo is None or ends.utcoffset() is None or ends <= starts:
            raise ValueError("invalid aware shift interval")
        writer.writerow((week_start, roster["revision"], roster["status"], *(_safe_cell(shift[k]) for k in FIELDS)))
    return output.getvalue()

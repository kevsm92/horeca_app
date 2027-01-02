"""Authenticated kiosk-to-attendance command boundary.

This offline command authenticates against the device registry, derives venue
and device identity from that registry, and revalidates the credential
generation inside the attendance store's write transaction. It is not an HTTP
handler or a provisioning mechanism.
"""
from backend.kiosk_attendance_events import KioskPrincipal, record_kiosk_event
from backend.kiosk_device_registry import authenticate_kiosk


def record_authenticated_kiosk_event(
    db, *, device_id, credential, staff_id, event_type, idempotency_key,
    server_now, staff_active, device_observed_at=None,
):
    """Authenticate and append one event without trusting request venue claims.

    The registry check runs on the exact SQLite connection already holding
    the attendance BEGIN IMMEDIATE transaction. A concurrent credential
    rotation/revocation therefore cannot commit between revalidation and
    event append. The plaintext credential is never returned or persisted.
    """
    authenticated = authenticate_kiosk(
        db, device_id=device_id, credential=credential
    )
    principal = KioskPrincipal(
        venue_id=authenticated.venue_id,
        device_id=authenticated.device_id,
        authenticated=True,
        enabled=True,
        generation=authenticated.generation,
    )

    def revalidate_registry(conn, candidate):
        row = conn.execute(
            """SELECT venue_id, credential_digest, enabled, generation
               FROM kiosk_devices WHERE device_id=?""",
            (candidate.device_id,),
        ).fetchone()
        if row is None:
            return False
        import hashlib
        import hmac
        digest = hashlib.sha256(credential.encode("utf-8")).hexdigest()
        return bool(
            row[0] == candidate.venue_id
            and row[2] == 1
            and row[3] == candidate.generation
            and hmac.compare_digest(row[1], digest)
        )

    return record_kiosk_event(
        db,
        kiosk=principal,
        staff_id=staff_id,
        event_type=event_type,
        idempotency_key=idempotency_key,
        server_now=server_now,
        device_observed_at=device_observed_at,
        staff_active=staff_active,
        principal_revalidator=revalidate_registry,
    )

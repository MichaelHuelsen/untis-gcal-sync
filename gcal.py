"""Write lessons into a per-kid Google Calendar."""
import os
from datetime import datetime
from pathlib import Path

from untis import Lesson

SCOPES = ["https://www.googleapis.com/auth/calendar"]
HERE = Path(__file__).parent
TOKEN = Path(os.environ.get("UNTIS_SYNC_TOKEN", HERE / "token.json"))
CLIENT_SECRET = Path(os.environ.get("UNTIS_SYNC_CREDENTIALS", HERE / "credentials.json"))
MARKER = {"source": "untis-sync"}  # tags events we own, so we never touch manual ones


class AuthRequired(RuntimeError):
    """No valid Google token and interactive consent is not allowed."""


def token_status() -> str:
    """'missing' | 'valid' | 'refreshable' | 'expired' for token.json (no network)."""
    if not TOKEN.exists():
        return "missing"
    try:
        from google.oauth2.credentials import Credentials

        creds = Credentials.from_authorized_user_file(TOKEN, SCOPES)
    except Exception:
        return "expired"
    if creds.valid:
        return "valid"
    return "refreshable" if creds.refresh_token else "expired"


def service(interactive: bool = True):
    from google.auth.exceptions import RefreshError
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build

    creds = Credentials.from_authorized_user_file(TOKEN, SCOPES) if TOKEN.exists() else None
    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
        except RefreshError:
            # Token revoked or expired (e.g. app was in Testing mode); force re-auth.
            TOKEN.unlink(missing_ok=True)
            creds = None
    if not creds or not creds.valid:
        if not interactive:
            raise AuthRequired("Google authorization required")
        flow = InstalledAppFlow.from_client_secrets_file(CLIENT_SECRET, SCOPES)
        creds = flow.run_local_server(port=0)
    TOKEN.write_text(creds.to_json())
    return build("calendar", "v3", credentials=creds)


def get_or_create_calendar(svc, name: str, tz: str) -> tuple[str, bool]:
    page = None
    while True:
        res = svc.calendarList().list(pageToken=page).execute()
        for c in res["items"]:
            if c["summary"] == name:
                return c["id"], False
        page = res.get("nextPageToken")
        if not page:
            break
    return svc.calendars().insert(body={"summary": name, "timeZone": tz}).execute()["id"], True


def _events(svc, cal_id: str, tagged_only: bool = True, **bounds):
    """Yield events within bounds; optionally restricted to tagged sync events."""
    page = None
    while True:
        params = {
            "calendarId": cal_id,
            "singleEvents": True,
            "pageToken": page,
            **bounds,
        }
        if tagged_only:
            params["privateExtendedProperty"] = "source=untis-sync"
        res = svc.events().list(**params).execute()
        yield from res["items"]
        page = res.get("nextPageToken")
        if not page:
            return


def _delete_all(svc, cal_id: str, events) -> int:
    n = 0
    for ev in events:
        svc.events().delete(calendarId=cal_id, eventId=ev["id"]).execute()
        n += 1
    return n


def _event_dedup_key(ev: dict) -> tuple[str, str, str, str, str]:
    start = ev.get("start", {}).get("dateTime", "")
    end = ev.get("end", {}).get("dateTime", "")
    return (
        start,
        end,
        ev.get("summary", ""),
        ev.get("location", ""),
        ev.get("description", ""),
    )


def replace_week(
    svc,
    cal_id: str,
    lessons: list[Lesson],
    start: datetime,
    end: datetime,
    tz: str,
    labels: dict,
) -> dict[str, int]:
    """Insert the given lessons, then delete our previous events in [start, end).

    Inserting first means a failure midway leaves duplicates (pruned on the next
    run) rather than an empty week.
    """
    old = list(_events(svc, cal_id, timeMin=start.isoformat(), timeMax=end.isoformat()))

    inserted = 0
    for l in lessons:
        title = l.subject + (labels["cancelled_suffix"] if l.cancelled else "")
        svc.events().insert(calendarId=cal_id, body={
            "summary": title,
            "location": l.rooms,
            "description": f"{labels['teacher_label']}: {l.teachers}" if l.teachers else "",
            "start": {"dateTime": l.start.isoformat(), "timeZone": tz},
            "end": {"dateTime": l.end.isoformat(), "timeZone": tz},
            "extendedProperties": {"private": MARKER},
        }).execute()
        inserted += 1
    deleted = _delete_all(svc, cal_id, old)
    return {"deleted": deleted, "inserted": inserted}


def prune_before(svc, cal_id: str, cutoff: datetime, tagged_only: bool = True) -> int:
    """Delete events that end before `cutoff`; default is tagged sync events only."""
    return _delete_all(svc, cal_id, _events(svc, cal_id, tagged_only=tagged_only, timeMax=cutoff.isoformat()))


def prune_duplicates(svc, cal_id: str, from_time: datetime, tagged_only: bool = True) -> int:
    """Delete duplicate events from `from_time` onward, keeping one copy."""
    seen: set[tuple[str, str, str, str, str]] = set()
    duplicates = []
    for ev in _events(svc, cal_id, tagged_only=tagged_only, timeMin=from_time.isoformat()):
        key = _event_dedup_key(ev)
        if key in seen:
            duplicates.append(ev)
            continue
        seen.add(key)
    return _delete_all(svc, cal_id, duplicates)

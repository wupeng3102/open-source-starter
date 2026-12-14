"""Turn a verified exam-notice CSV into an iCalendar file. Standard library only."""
import argparse
import csv
import hashlib
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

FIELDS = ("id", "title", "start", "end", "source_url", "status")
DAY = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
TIME = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}(?::[0-9]{2})?(?:Z|[+-][0-9]{2}:[0-9]{2})")


def parse_time(value):
    if DAY.fullmatch(value):
        return date.fromisoformat(value)
    if not TIME.fullmatch(value):
        raise ValueError("use YYYY-MM-DD or an ISO datetime with an explicit UTC offset")
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)


def escape(value):
    return (value.replace("\\", "\\\\").replace("\r\n", "\n").replace("\r", "\n")
            .replace("\n", "\\n").replace(";", "\\;").replace(",", "\\,"))


def fold(line):
    """Fold at 75 UTF-8 octets including continuation whitespace."""
    chunks = []
    part, size = "", 0
    for ch in line:
        width = len(ch.encode("utf-8"))
        if size + width > 75:
            chunks.append(part)
            part, size = " ", 1
        part += ch
        size += width
    chunks.append(part)
    return "\r\n".join(chunks)


def date_line(key, value):
    if isinstance(value, datetime):
        return f"{key}:{value:%Y%m%dT%H%M%SZ}"
    return f"{key};VALUE=DATE:{value:%Y%m%d}"


def build_calendar(csv_file, now):
    reader = csv.DictReader(csv_file)
    if not reader.fieldnames or sorted(reader.fieldnames) != sorted(FIELDS):
        raise ValueError("CSV header must contain exactly: " + ", ".join(FIELDS))
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Exam Notice Calendar//EN",
             "CALSCALE:GREGORIAN"]
    seen = set()
    confirmed = skipped = 0
    for row in reader:
        try:
            if None in row or any(row.get(key) is None for key in FIELDS):
                raise ValueError("wrong number of columns")
            item = {key: row[key].strip() for key in FIELDS}
            event_id = item["id"]
            if not event_id or not item["title"]:
                raise ValueError("id and title are required")
            if event_id in seen:
                raise ValueError(f"duplicate id: {event_id}")
            seen.add(event_id)
            if item["status"] == "tentative":
                skipped += 1
                continue
            if item["status"] != "confirmed":
                raise ValueError("status must be confirmed or tentative")
            url = item["source_url"]
            parsed = urlsplit(url)
            if (parsed.scheme != "https" or not parsed.hostname or parsed.username
                    or parsed.password or any(ch.isspace() or ord(ch) < 32 for ch in url)):
                raise ValueError("confirmed events need a public HTTPS source URL")
            start = parse_time(item["start"])
            end = parse_time(item["end"]) if item["end"] else None
            if end is not None and (type(start) is not type(end) or end <= start):
                raise ValueError("end must use the same date type and be after start")
            if end is None and not isinstance(start, datetime):
                end = start + timedelta(days=1)
            uid_data = hashlib.sha256(event_id.encode("utf-8")).hexdigest()
            lines.extend(["BEGIN:VEVENT", f"UID:{uid_data}@exam-notice-calendar",
                          date_line("DTSTAMP", now.astimezone(timezone.utc)),
                          date_line("DTSTART", start)])
            if end is not None:
                lines.append(date_line("DTEND", end))
            lines.extend(["SUMMARY:" + escape(item["title"]),
                          "DESCRIPTION:" + escape("Source: " + url), "END:VEVENT"])
            confirmed += 1
        except (ValueError, OverflowError) as exc:
            raise ValueError(f"CSV line {reader.line_num}: {exc}") from exc
    lines.append("END:VCALENDAR")
    return "\r\n".join(map(fold, lines)) + "\r\n", confirmed, skipped


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", "-o", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.input.resolve() == args.output.resolve():
            raise ValueError("input and output must be different files")
        with args.input.open(newline="", encoding="utf-8-sig") as infile:
            calendar, confirmed, skipped = build_calendar(infile, datetime.now(timezone.utc))
        args.output.write_bytes(calendar.encode("utf-8"))
    except (ValueError, OSError, csv.Error) as exc:
        print(exc, file=sys.stderr)
        return 2
    print(f"Exported {confirmed} confirmed event(s); skipped {skipped} tentative.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

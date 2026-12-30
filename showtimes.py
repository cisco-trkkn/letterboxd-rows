"""Turns the dates cinemas print (usually without a year) into labels."""
import datetime
import re

MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()

def iso(month, day, today):
    """The next such date on or after today."""
    number = MONTHS.index(month[:3].title()) + 1
    for year in (today.year, today.year + 1):
        try:
            found = datetime.date(year, number, int(day))
        except ValueError:
            continue
        if found >= today:
            return found.isoformat()
    return None

def in_text(text, today):
    """Every "Jan 3" or "January 3" style date in a piece of text."""
    pattern = rf"(?<![A-Za-z])({'|'.join(MONTHS)})[a-z]*[ _](\d{{1,2}})\b"
    return tuple(sorted({d for m, day in re.findall(pattern, text) if (d := iso(m, day, today))}))

def next_label(dates, today_iso):
    coming = sorted(d for d in dates if d >= today_iso)
    if not coming:
        return ""
    when = datetime.date.fromisoformat(coming[0])
    return "today" if coming[0] == today_iso else f"{MONTHS[when.month - 1]} {when.day}"

def full(listing):
    """(title, year, venue, director, dates, last date) from a shorter listing."""
    return tuple(listing) + (None, (), None)[len(listing) - 3:]

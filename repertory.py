"""Readers for more New York repertory cinemas. Each returns (title, year, venue, director)."""
import datetime
import html
import re

import showtimes
import venues

def text(fragment):
    """Visible text, with tags turned into " | "."""
    fragment = re.sub(r"<script.*?</script>|<style.*?</style>", "", fragment, flags=re.S)
    plain = html.unescape(re.sub(r"<[^>]+>", " | ", fragment))
    return re.sub(r"(\|\s*)+", "| ", re.sub(r"\s+", " ", plain)).strip(" |")

def pages(urls, parse, get):
    """Parses each page, skipping any that fail."""
    found = []
    for url in dict.fromkeys(urls):
        try:
            found += parse(get(url))
        except (OSError, ValueError) as error:
            print("page skipped:", url, type(error).__name__)
    return found

def one(venue, title, year, director=None, dates=(), last=None):
    title = re.sub(r"^EC:\s*|\s*(\+ Q&A|[-–] (35|16)MM|\((35|16)mm\))\s*$", "", title.strip(), flags=re.I)
    director = re.sub(r"^Dir\.\s*", "", director.strip()) if director else None
    title = re.sub(r"\s+in (35|16)mm$", "", title, flags=re.I)
    if director:
        title = re.sub("^" + re.escape(director) + r"[’']s\s+", "", title, flags=re.I)
    listing = (title, int(year) if year else None, venue, director)
    return listing + (tuple(dates), last) if dates or last else listing

def filmforum_film(page):
    title = re.search(r"<title>\s*Film Forum · (.*?)</title>", page, re.S)
    plain = text(page)
    year = re.search(r"\b(19\d\d|20\d\d)\s+\d{2,3}\s*MIN", plain)
    director = re.search(r"Directed by ([^|,]+)", plain, re.I)
    if not title or not (year or director):
        return []
    return [one("Film Forum", html.unescape(title.group(1)), year and year.group(1), director and director.group(1))]

def filmforum(get, today):
    home = get("https://filmforum.org/now_playing")
    return pages(re.findall(r'href="(https://filmforum\.org/film/[^"#?]+)"', home), filmforum_film, get)

def bam_film(page):
    title = re.search(r'og:title" content="([^"]+)"', page)
    credit = re.search(r"Directed by ([^<]+)</span>\s*<span>\((\d{4})\)", page)
    if not title or not credit:
        return []
    return [one("BAM", html.unescape(title.group(1)), credit.group(2), html.unescape(credit.group(1)).split(",")[0])]

def bam(get, today):
    home = get("https://www.bam.org/film").split("Past events")[0]
    slugs = re.findall(r'href="(/film/20\d\d/[^"#?]+)"', home)
    return pages(["https://www.bam.org" + slug for slug in slugs], bam_film, get)

def roxy_film(page):
    title = re.search(r"<h1[^>]*>(.*?)</h1>", page, re.S)
    year = re.search(r"\| (19\d\d|20\d\d) \| \d{2,3}\s*MIN", text(page), re.I)
    if not title or not year:
        return []
    own = re.search(r"\| \d{2,3}\s*MIN \| (.{0,120}?) \| Please select", text(page), re.I)
    dates = showtimes.in_text(own.group(1), datetime.date.today()) if own else ()
    return [one("Roxy", text(title.group(1)), year.group(1), dates=dates)]

def roxy(get, today):
    home = get("https://www.roxycinemanewyork.com/")
    links = re.findall(r'href="(https://www\.roxycinemanewyork\.com/screenings/[^"#?]+/)"', home)
    return pages([link for link in links if not link.endswith("/screenings/")], roxy_film, get)

def nitehawk_film(page):
    titles = [text(t) for t in re.findall(r"<h1[^>]*>(.*?)</h1>", page, re.S)]
    plain = text(page)
    year = re.search(r"Release Year: \| (\d{4})", plain)
    director = re.search(r"Director: \| ([^|]+)", plain)
    if not titles or not year:
        return []
    return [one("Nitehawk", titles[-1], year.group(1), director and director.group(1).split(",")[0])]

def nitehawk(get, today):
    home = get("https://nitehawkcinema.com/prospectpark/")
    links = re.findall(r'href="(https://nitehawkcinema\.com/prospectpark/movies/[^"#?]+/)"', home)
    return pages(links, nitehawk_film, get)

def japan_series(page):
    found = []
    for chunk in re.split(r"simple-grid__item__title", page)[1:]:
        title = re.match(r'[^>]*>(.*?)</h4>', chunk, re.S)
        credit = re.search(r"Dir\. ([^<,.]+(?:\.[^<,.]+)*?)[,.] (\d{4})\b", chunk[:1500])
        if title and credit:
            found.append(one("Japan Society", text(title.group(1)), credit.group(2), credit.group(1)))
    return found

def japan_society(get, today):
    current = get("https://japansociety.org/film/").split('class="past-series')[0]
    links = re.findall(r'href="(?:https://japansociety\.org)?(/film/[^"#?/]+/)"', current)
    return pages(["https://japansociety.org" + link for link in links], japan_series, get)

def spectacle_calendar(page):
    """{series page path: film titles} for the next seven days."""
    found = {}
    for path, title in re.findall(r'<a href="(/[^"#]+/)(?:#[^"]*)?">(?:(?!</a>).)*?title="([^"]+)"', page, re.S):
        found.setdefault(path, set()).add(html.unescape(title))
    return found

def spectacle_credits(page, titles):
    plain, found = text(page), []
    for title in sorted(titles):
        credit = re.search(re.escape(title) + r" \| ([^|]{3,60}?), (19\d\d|20\d\d)\b", plain, re.I)
        if credit:
            found.append(one("Spectacle", title, credit.group(2), credit.group(1)))
    return found

def spectacle(get, today):
    calendar = spectacle_calendar(get("https://www.spectacletheater.com/spex-rolling.html"))
    found = []
    for path, titles in calendar.items():
        found += pages(["https://www.spectacletheater.com" + path],
                       lambda page: spectacle_credits(page, titles), get)
    return found

def paris_films(page, today_iso):
    """The home page carries each film's director and last date."""
    found = []
    for chunk in page.replace('\\"', '"').split('"FilmName":"')[1:]:
        name = chunk.split('"', 1)[0]
        director = re.search(r'"Director":"([^"]+)"', chunk[:3000])
        closing = re.search(r'"ClosingDate":"(\d{4}-\d\d-\d\d)', chunk[:4000])
        if director and closing and closing.group(1) >= today_iso:
            opening = re.search(r'"OpeningDate":"(\d{4}-\d\d-\d\d)', chunk[:4000])
            dates = [max(opening.group(1), today_iso)] if opening else []
            found.append(one("Paris Theater", name, None, director.group(1).split(",")[0],
                             dates, closing.group(1)))
    return list(dict.fromkeys(found))

def paris(get, today):
    return paris_films(get("https://www.paristheaternyc.com/"), today.isoformat())

def anthology_listing(page):
    found = []
    for item in re.findall(r"<li>((?:(?!<li>).)*?)</li>", page, re.S):
        link = re.search(r'<a href="[^"]*#showing-\d+">(.*?)</a>', item, re.S)
        if not link:
            continue
        director = text(item[:link.start()]) or None
        title = text(link.group(1))
        year = re.search(r"\s(19\d\d|20\d\d)$", title)
        if year:
            title = title[:year.start()]
        if director or year:
            dates = showtimes.in_text(text(item[link.end():]), datetime.date.today())
            found.append(one("Anthology", title, year and year.group(1), director, dates))
    return list(dict.fromkeys(found))

def anthology(get, today):
    # The calendar page is off limits to crawlers in robots.txt; the series page is not.
    return anthology_listing(get("https://www.anthologyfilmarchives.org/film_screenings/series"))

SITES = (filmforum, bam, roxy, nitehawk, japan_society, spectacle, paris, anthology)

"""Finds which of the user's films are showing at New York cinemas."""
import html
import re
import time
import unicodedata
import urllib.request

def fetch(url):
    time.sleep(1)
    request = urllib.request.Request(url, headers={"User-Agent": "letterboxd-rows/1.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8")

def metrograph(get=fetch):
    page = get("https://metrograph.com/film/")
    found = []
    for block in page.split('class="movie_title">')[1:]:
        title = re.search(r"<a [^>]*>(.*?)</a>", block, re.S)
        year = re.search(r"<h5>\s*(\d{4})\s*/", block)
        found.append((html.unescape(title.group(1)).strip(), int(year.group(1)) if year else 0, "Metrograph"))
    if not found:
        raise ValueError("no films found at Metrograph")
    return found

def ifc(get=fetch):
    home = get("https://www.ifccenter.com/")
    links = dict.fromkeys(re.findall(r'href="(https://www\.ifccenter\.com/films/[a-z0-9-]+/)"', home))
    if not links:
        raise ValueError("no films found at IFC Center")
    found = []
    for link in links:
        page = get(link)
        title = re.search(r'<h1 class="title">(.*?)</h1>', page, re.S)
        year = re.search(r"<strong>Year</strong>\s*(\d{4})", page)
        if title:
            found.append((html.unescape(title.group(1)).strip(), int(year.group(1)) if year else 0, "IFC Center"))
    return found

def recorded(saved, today):
    """Listings noted by hand, for sites that refuse scripts. Dates are ISO."""
    return [(s["title"], s["year"], s["venue"]) for s in saved if s["until"] >= today]

def diary(user, get=fetch):
    """{slug: rating out of 10, or 0} for the latest watches in the public feed."""
    feed = get(f"https://letterboxd.com/{user}/rss/")
    found = {}
    for item in feed.split("<item>")[1:]:
        film = re.search(rf"letterboxd\.com/{user}/film/([a-z0-9-]+)/", item)
        stars = re.search(r"<letterboxd:memberRating>([\d.]+)<", item)
        if film:
            found.setdefault(film.group(1), round(float(stars.group(1)) * 2) if stars else 0)
    return found

def key(title):
    text = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode().lower()
    text = re.sub(r"\(.*?\)|(:| [-–] )?\s*(the )?(final cut|director'?s cut|4k restoration|restoration|open captioning)", "", text)
    return re.sub(r"[^a-z0-9]", "", text)

def playing(listings, films):
    """Films matching a listing by title and year (within one). No year, no match."""
    found = {}
    for title, year, venue in listings:
        for film in films:
            if year and abs(film["year"] - year) <= 1 and key(film["name"]) == key(title):
                entry = found.setdefault(film["imdb"], (film, []))
                if venue not in entry[1]:
                    entry[1].append(venue)
    return [{**film, "name": f"{film['name']} · {', '.join(where)}"} for film, where in found.values()]

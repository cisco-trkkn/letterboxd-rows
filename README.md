# Watchlist rows

A Stremio add-on that shows a Letterboxd watchlist as rows, plus themed rows of films playing
in New York repertory cinemas. Rebuilt daily.

Double features come from `double.json`, topped up from shared credits.

`/ballot/` is a phone page for choosing a film together: deal five, pass the phone, vote in secret.

Install: in Nuvio or Stremio, open Add-ons and paste
`https://cisco-trkkn.github.io/letterboxd-rows/manifest.json`

Moods are rules in `moods.json`. Film data and posters come from TMDB. This product uses the TMDB API but is not endorsed or certified by TMDB.


## Make your own

The link above shows my watchlist. For rows from yours, you need a public Letterboxd watchlist, a GitHub
account and a free TMDB API key. There is nothing to install on your computer.

1. **Get a TMDB key.** Make an account at [themoviedb.org](https://www.themoviedb.org), then open
   Settings → API and copy the **API Key** (the short one, not the Read Access Token).
2. **Fork this repo** with the Fork button at the top of the page. Keep it public: free GitHub accounts
   can only use Pages with public repos.
3. **Turn on Actions.** In your fork, open the Actions tab and enable workflows. Then select **publish** and
   enable it too if GitHub says it is disabled. Without this there are no daily updates.
4. **Turn on Pages.** Settings → Pages → Source: **GitHub Actions**.
5. **Add your key.** Settings → Secrets and variables → Actions → New repository secret. Name it
   `TMDB_API_KEY`. Never put the key in a file.
6. **Clear my history.** Edit these files so they contain only what is shown:
   - `watched.json`: `[]`
   - `ratings.json`: `{}`
   - `picks.json`: `[]`
7. **Put in your username.** In `build.py`, change the name on the `USER = ` line near the top.
   In `addon.py`, also change `"id"` and `"name"` in the manifest at the bottom, so yours doesn't clash with mine.
8. **Build it.** Actions → publish → Run workflow. The first run reads every film on your list, about
   one a second or slower, so a long watchlist takes a while. After that it runs by itself every day.
9. **Install it.** In Nuvio or Stremio, add
   `https://YOUR-GITHUB-NAME.github.io/letterboxd-rows/manifest.json`

This add-on only lists films. Playing them needs a separate streaming add-on.

### Good to know

- Your fork is public, so your Letterboxd username, and any films and ratings you add to these files, are too.
- Recommendations start out thin. Your recent Letterboxd diary entries are picked up daily, and they improve as
  you rate more. To give them a head start, add films to `ratings.json` as `"heat-1995": 9`: the name from
  the film's Letterboxd address, and your rating out of 10. Unrated films go in `watched.json`.
- For the rows based on friends' taste, add a secret called `CIRCLE` with their Letterboxd usernames, separated by spaces.
- The cinema rows cover New York. `screenings.json` holds listings typed in by hand, which expire on their own.
- Stremio shows every row on its home screen. Nuvio shows three; the rest are meant for Nuvio collections,
  which you make in your own Nuvio account. To put more on the home screen, add row names to `ON_HOME` in `addon.py`.

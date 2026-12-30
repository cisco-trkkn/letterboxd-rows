// The rules, kept apart from the page so they can be tested.

export const VOTES = { keen: 2, fine: 1, no: -2 };

export const REACH = {
  known: (f) => f.votes >= 2000,
  mixed: () => true,
  deep: (f) => f.votes < 500,
};

export function filter(films, { length = 0, mood = "", reach = "mixed", friend = false } = {}) {
  return films.filter((f) =>
    (!length || f.runtime <= length) && (!mood || f.moods.includes(mood)) &&
    (REACH[reach] ?? REACH.mixed)(f) && (!friend || f.shared));
}

export function shuffle(list, random = Math.random) {
  const result = [...list];
  for (let i = result.length - 1; i > 0; i--) {
    const j = Math.floor(random() * (i + 1));
    [result[i], result[j]] = [result[j], result[i]];
  }
  return result;
}

const decade = (f) => Math.floor(f.year / 10);

// Fills up to `count`, keeping `kept`. Avoids a shared director, decade or main genre while it can.
export function deal(pool, count = 5, kept = [], random = Math.random) {
  const chosen = [...kept];
  const order = shuffle(pool, random);
  const clashes = [
    (a, b) => a.directors.some((d) => b.directors.includes(d)) || decade(a) === decade(b) || a.genres[0] === b.genres[0],
    (a, b) => a.directors.some((d) => b.directors.includes(d)),
    () => false,
  ];
  for (const clash of clashes) {
    for (const film of order) {
      if (chosen.length >= count) return chosen;
      if (!chosen.some((c) => c.id === film.id || clash(film, c))) chosen.push(film);
    }
  }
  return chosen;
}

// Each vote is {filmId: "keen" | "fine" | "no"}. Ties go to fewer noes, then to the ballot's order.
export function count(films, votes) {
  return films
    .map((film, order) => {
      const tally = { keen: 0, fine: 0, no: 0 };
      for (const vote of votes) if (vote[film.id]) tally[vote[film.id]]++;
      const points = Object.keys(tally).reduce((sum, k) => sum + tally[k] * VOTES[k], 0);
      return { film, ...tally, points, order };
    })
    .sort((a, b) => b.points - a.points || a.no - b.no || a.order - b.order);
}

export function verdict([first, second], voters) {
  if (first.keen === voters) return "Everyone is keen.";
  if (!first.no) return "Nobody said no.";
  if (second && second.points === first.points && second.no === first.no) return "A dead heat, settled by the order on the ballot.";
  return first.no === 1 ? "One of you said no. They pick next time." : `${first.no} of you said no. It still came out ahead.`;
}

import assert from "node:assert/strict";
import { test } from "node:test";
import { count, deal, filter, verdict } from "../web/ballot/ballot.js";

const film = (id, extra = {}) => ({ id, year: 1980, runtime: 100, votes: 1000, moods: [], genres: ["Drama"], directors: [id], ...extra });

test("a no costs as much as keen earns", () => {
  const films = [film("a"), film("b")];
  const results = count(films, [{ a: "keen", b: "fine" }, { a: "no", b: "fine" }]);
  assert.deepEqual(results.map((r) => [r.film.id, r.points]), [["b", 2], ["a", 0]]);
  assert.equal(verdict(results, 2), "Nobody said no.");
});

test("equal points go to the film with fewer noes, then ballot order", () => {
  const films = [film("a"), film("b"), film("c")];
  const votes = [{ a: "keen", b: "fine", c: "fine" }, { a: "keen", b: "fine", c: "fine" }, { a: "no", b: "fine", c: "fine" }, { a: "fine", b: "fine", c: "fine" }];
  assert.deepEqual(count(films, votes).map((r) => r.film.id), ["b", "c", "a"]);
});

test("a deal varies decade and genre, keeps what it is given, never repeats", () => {
  const pool = [film("a"), film("b"), film("c", { year: 1950, genres: ["Horror"] }), film("d", { year: 2001, genres: ["Comedy"] })];
  const dealt = deal(pool, 3, [pool[0]]);
  assert.deepEqual(dealt.map((f) => f.id).sort(), ["a", "c", "d"]);
  assert.equal(new Set(deal(pool, 5).map((f) => f.id)).size, 4);
});

test("filters combine", () => {
  const pool = [film("a", { runtime: 80, moods: ["Tense"], votes: 100, shared: true }), film("b", { runtime: 80, votes: 9000 }), film("c", { runtime: 200 })];
  assert.deepEqual(filter(pool, { length: 90, reach: "deep", mood: "Tense", friend: true }).map((f) => f.id), ["a"]);
  assert.equal(filter(pool, { reach: "" }).length, 3);
});

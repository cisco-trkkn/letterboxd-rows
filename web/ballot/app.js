import { filter, deal, count, verdict } from "./ballot.js";

const app = document.getElementById("app");
const KEY = "ballot";
let data, state;

const el = (tag, props = {}, ...children) => {
  const node = document.createElement(tag);
  for (const [name, value] of Object.entries(props)) {
    if (name.startsWith("on")) node.addEventListener(name.slice(2), value);
    else if (name in node && name !== "list") node[name] = value;
    else node.setAttribute(name, value);
  }
  node.append(...children.filter((c) => c != null));
  return node;
};
const time = (m) => (m >= 60 ? `${Math.floor(m / 60)}h ${m % 60 ? `${m % 60}m` : ""}`.trim() : `${m}m`);
const facts = (f) => `${f.directors.slice(0, 2).join(" and ") || "Unknown director"}, ${f.year}`;
const detail = (f) => [time(f.runtime), f.countries[0], f.genres.slice(0, 2).join(" and ").toLowerCase()].filter(Boolean).join(", ");
const poster = (f, alt = "") => el("img", { src: f.poster.replace("/w500/", "/w342/"), alt, width: 342, height: 513 });
const film = (id) => data.films.find((f) => f.id === id);
const ballot = () => state.ids.map(film);

// Survives the phone locking or the page reloading halfway through.
const save = () => { try { sessionStorage.setItem(KEY, JSON.stringify(state)); } catch {} };
const fresh = () => ({ day: data.day, step: "deal", ids: [...data.tonight], voters: state?.voters ?? 3, votes: [], options: {} });

function show(...nodes) {
  save();
  app.replaceChildren(...nodes);
  const heading = app.querySelector("h1");
  if (heading) { heading.tabIndex = -1; heading.focus({ preventScroll: true }); }
  scrollTo(0, 0);
}
const bar = (label, onclick, disabled = false) => el("div", { className: "bar" }, el("button", { className: "ticket", type: "button", onclick, disabled }, label));
const go = (step) => { state.step = step; steps[step](); };

function card(f, extra) {
  return el("li", { className: "film" }, poster(f),
    el("div", { className: "about" }, el("h2", {}, f.name), el("p", {}, facts(f)), el("p", {}, detail(f)), extra));
}

const steps = {
  deal() {
    const list = el("ol", { className: "films" });
    const note = el("p", { className: "lead", role: "status" });
    const start = bar("Start voting", () => { state.votes = []; go("pass"); });
    const draw = () => {
      save();
      list.replaceChildren(...ballot().map((f) => card(f, el("button", {
        className: "swap", type: "button", "aria-label": `Swap out ${f.name}`, onclick: () => swap(f.id) }, "Swap"))));
      const onTv = state.ids.length === data.tonight.length && state.ids.every((id) => data.tonight.includes(id));
      note.textContent = state.ids.length < 2 ? "Too few films fit those choices. Loosen one and deal again."
        : onTv ? "These five are on your TV now, in the Tonight's Ballot row."
        : "This ballot is your own mix, so search for the winner by name on the TV.";
      start.firstChild.disabled = state.ids.length < 2;
    };
    const swap = (id) => {
      const kept = ballot().filter((f) => f.id !== id);
      const at = state.ids.indexOf(id);
      const pool = filter(data.films, state.options).filter((f) => !state.ids.includes(f.id));
      const next = deal(pool, kept.length + 1, kept).at(-1);
      if (!next || kept.includes(next)) { note.textContent = "Nothing else fits those choices."; return; }
      state.ids[at] = next.id;
      draw();
      list.children[at].querySelector("button").focus({ preventScroll: true });
    };
    const pick = (name, label, choices) => el("label", {}, label, el("select", {
      onchange: (e) => { state.options[name] = name === "length" ? Number(e.target.value) : e.target.value; redeal(); },
    }, ...choices.map(([value, text]) => el("option", { value, selected: String(state.options[name] ?? "") === String(value) }, text))));
    const redeal = () => { state.ids = deal(filter(data.films, state.options)).map((f) => f.id); draw(); };
    const moods = [...new Set(data.films.flatMap((f) => f.moods))].sort();
    const people = el("output", { "aria-live": "polite" }, String(state.voters));
    const step = (by) => { state.voters = Math.min(12, Math.max(2, state.voters + by)); people.textContent = state.voters; save(); };

    show(el("h1", {}, "Tonight's Ballot"), note, list,
      el("div", { className: "people" }, el("span", {}, "People voting"), el("div", { className: "stepper" },
        el("button", { type: "button", "aria-label": "One fewer person", onclick: () => step(-1) }, "−"), people,
        el("button", { type: "button", "aria-label": "One more person", onclick: () => step(1) }, "+"))),
      el("details", { open: Object.keys(state.options).length > 0 }, el("summary", {}, "Deal a different five"), el("div", { className: "fields" },
        pick("length", "How long have you got?", [["", "Any length"], [90, "Under 90 minutes"], [120, "Under 2 hours"], [150, "Under 2½ hours"]]),
        pick("mood", "Mood", [["", "Any mood"], ...moods.map((m) => [m, m])]),
        pick("reach", "How adventurous?", [["", "A mix"], ["known", "Well-known films"], ["deep", "Films few people have seen"]]),
        el("label", { className: "tick" }, el("input", { type: "checkbox", checked: !!state.options.friend,
          onchange: (e) => { state.options.friend = e.target.checked; redeal(); } }), "Only films my friend wants to see too"),
        el("button", { type: "button", onclick: redeal }, "Deal again"),
        el("button", { type: "button", onclick: () => { state = fresh(); steps.deal(); } }, "Back to the five on the TV"))),
      start);
    draw();
  },

  pass() {
    const n = state.votes.length + 1;
    show(el("div", { className: "pass" }, el("h1", {}, `Voter ${n}`),
      el("p", { className: "lead" }, n === 1 ? "You go first. Keep your answers to yourself." : "Pass the phone. The last vote is hidden.")),
      bar("I'm ready", () => go("vote")));
  },

  vote() {
    const vote = {};
    const submit = bar("Cast my vote", () => {
      state.votes.push(vote);
      go(state.votes.length < state.voters ? "pass" : "count");
    }, true);
    const labels = { keen: "Keen", fine: "Fine", no: "No" };
    show(el("h1", {}, `Voter ${state.votes.length + 1}`), el("p", { className: "lead" }, "Answer for all of them. A no counts against a film as much as keen counts for it."),
      el("ol", { className: "films" }, ...ballot().map((f) => card(f, el("fieldset", { "aria-label": f.name },
        el("div", { className: "choices" }, ...Object.entries(labels).map(([value, text]) => el("label", { className: value },
          el("input", { type: "radio", name: f.id, value, onchange: () => {
            vote[f.id] = value;
            submit.firstChild.disabled = Object.keys(vote).length < state.ids.length;
          } }), text))))))),
      submit);
  },

  count() {
    show(el("div", { className: "pass" }, el("h1", {}, "The votes are in"), el("p", { className: "lead" }, "Get everyone looking at the phone.")),
      bar("Show the winner", () => go("result")));
  },

  result() {
    const results = count(ballot(), state.votes);
    const { film: won } = results[0];
    const onTv = data.tonight.includes(won.id);
    show(el("div", { className: "winner" }, poster(won, `Poster for ${won.name}`), el("h1", {}, won.name), el("p", {}, facts(won)), el("p", {}, detail(won))),
      el("div", { className: "how" }, el("p", {}, `${verdict(results, state.votes.length)} ${onTv ? "Open it from the Tonight's Ballot row on your TV." : "Search for it by name on your TV."}`)),
      el("table", { className: "tally" },
        el("thead", {}, el("tr", {}, ...["Film", "Keen", "Fine", "No"].map((t) => el("th", { scope: "col" }, t)))),
        el("tbody", {}, ...results.map((r) => el("tr", {}, el("th", { scope: "row" }, r.film.name), ...[r.keen, r.fine, r.no].map((n) => el("td", {}, String(n))))))),
      el("button", { className: "again", type: "button", onclick: () => { state = fresh(); steps.deal(); } }, "Start a new ballot"));
  },
};

try {
  const response = await fetch("films.json", { cache: "no-cache" });
  if (!response.ok) throw new Error(response.status);
  data = await response.json();
  try { state = JSON.parse(sessionStorage.getItem(KEY)); } catch {}
  if (state?.day !== data.day || !state.ids.every(film)) state = fresh();
  steps[state.step]();
} catch {
  app.replaceChildren(el("h1", {}, "Tonight's Ballot"), el("p", { className: "lead" }, "The film list didn't load. Check your connection, then reload this page."));
}

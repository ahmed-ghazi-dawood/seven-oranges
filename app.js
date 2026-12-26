// the page opens like the bottle: the film plays, its juice fills the screen, then it runs off and a little
// of it stays at the bottom
const $ = (s) => document.querySelector(s),
  film = $("#pour"),
  [back, front, skin] = ["back", "front", "skin"].map((c) => $("#juice ." + c)),
  calm = matchMedia("(prefers-reduced-motion: reduce)").matches;

// ---------- the juice: a row of springs, each one pulls at its neighbours ----------
const N = 97,
  W = 1440,
  H = 900,
  REST = 846,
  h = new Float32Array(N),
  v = new Float32Array(N);

let level = -60,
  fall = 0,
  open = false,
  last = 0,
  rest = 0,
  seed = 1;

const chance = () => (seed = (seed * 16807) % 2147483647) / 2147483647;

function step(dt) {
  if (open && level < REST) {
    fall = Math.min(1500, fall + 2300 * dt);
    const left = REST - level;
    level += Math.min(fall, 90 + left * 3.6) * dt;
    if (chance() < 0.24) {
      const at = chance() * N,
        push = (chance() - 0.5) * Math.min(520, left * 1.7);
      for (let i = 0; i < N; i++) v[i] += push * Math.exp(-(((i - at) / 9) ** 2));
    }
  }
  for (let i = 0; i < N; i++) {
    const a = h[Math.max(0, i - 1)],
      b = h[Math.min(N - 1, i + 1)];
    v[i] += ((a + b - 2 * h[i]) * 2100 - h[i] * 26 - v[i] * 1.15) * dt;
  }
  for (let i = 0; i < N; i++) h[i] += v[i] * dt;
}

function draw(t) {
  const y = (i, more = 0) =>
    level + h[i] + 3.2 * Math.sin(i * 0.21 + t * 1.5) + 2.1 * Math.sin(i * 0.47 - t * 2.1) + more;
  let line = "",
    low = "";
  for (let i = 0; i < N; i++) {
    const x = (i / (N - 1)) * W;
    line += (i ? "L" : "M") + x.toFixed(1) + " " + y(i).toFixed(1);
    low +=
      (i ? "L" : "M") +
      x.toFixed(1) +
      " " +
      (level - 13 - h[i] * 0.5 + 5 * Math.sin(i * 0.17 - t * 1.2 + 2)).toFixed(1);
  }
  skin.setAttribute("d", line);
  front.setAttribute("d", `${line}L${W} ${H + 9}L0 ${H + 9}Z`);
  back.setAttribute("d", `${low}L${W} ${H + 9}L0 ${H + 9}Z`);
}

function run(now) {
  requestAnimationFrame(run);
  const t = now / 1000,
    dt = Math.min(0.05, t - last || 0);
  last = t;
  if (!open && (film.ended || (film.duration > 0 && film.currentTime > film.duration - 0.04))) pour();
  if (!open || scrollY > innerHeight) return;
  for (rest += dt; rest > 1 / 240; rest -= 1 / 240) step(1 / 240);
  draw(t);
}

function pour() {
  if (open) return;
  open = true;
  fall = 0;
  level = -60;
  h.fill(0);
  v.fill(0);
  draw(0);
  document.body.classList.remove("closed");
  film.pause();
}

function shut() {
  open = false;
  level = -60;
  film.currentTime = 0;
  film.muted = false;
  document.body.classList.add("closed");
  scrollTo({ top: 0 });
  film.play().catch(pour);
}

if (calm) {
  level = REST - 1;
  pour();
  level = REST - 1;
} else {
  film.play().catch(() => setTimeout(pour, 400));
  film.addEventListener("error", pour);
  film.addEventListener("click", pour);
}

requestAnimationFrame(run);
$("#again").addEventListener("click", shut);

$("#top").addEventListener("pointermove", (e) => {
  const y = (e.clientY / innerHeight) * H;
  if (!open || Math.abs(y - level) > 90) return;
  const at = (e.clientX / innerWidth) * N,
    push = Math.max(-260, Math.min(260, e.movementY * 26 + Math.abs(e.movementX) * 5));
  for (let i = 0; i < N; i++) v[i] += push * Math.exp(-(((i - at) / 3.5) ** 2));
});

// ---------- the oranges roll in when somebody looks ----------
document.querySelectorAll("figcaption span").forEach((s, i) => s.style.setProperty("--i", i));

new IntersectionObserver(
  ([e], me) => {
    if (!e.isIntersecting) return;
    me.disconnect();
    $("#inside").classList.add("here");
    const r = $("#roll");
    calm ? (r.currentTime = r.duration || 9) : r.play().catch(() => {});
  },
  { threshold: 0.5 },
).observe($("#inside figure"));

// ---------- the basket is a glass that fills up ----------
let bottles = 0;
const basket = $("#basket");

document.querySelectorAll("[data-add]").forEach((b) =>
  b.addEventListener("click", () => {
    bottles += +b.dataset.add;
    basket.hidden = false;
    basket.lastElementChild.textContent = bottles + " bottles";
    requestAnimationFrame(() => basket.style.setProperty("--full", Math.min(1, 0.16 + bottles / 60)));
  }),
);

basket.addEventListener("click", () => {
  bottles = 0;
  basket.style.setProperty("--full", 0);
  basket.lastElementChild.textContent = "All drunk";
  setTimeout(() => !bottles && (basket.hidden = true), 1100);
});

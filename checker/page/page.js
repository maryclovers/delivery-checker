// the photo is cleaned and read in here, on the visitor's phone. only the words go to the server.
const $ = id => document.getElementById(id);
const today = new Date(2027, 0, 4);
const month = iso => new Date(iso + "T12:00").toLocaleDateString("en-GB", { month: "short", year: "numeric" });

const stock = [
  { name: "Furosemide 40mg tablets", batch: "KP2210M", expiry: "2027-03-01", boxes: 14 },
  { name: "Omeprazole 20mg capsules", batch: "TA5531C", expiry: "2027-05-01", boxes: 9 },
  { name: "Metformin 500mg tablets", batch: "WE0918H", expiry: "2027-11-01", boxes: 40 },
  { name: "Amoxicillin 500mg capsules", batch: "GR7742B", expiry: "2028-02-01", boxes: 22 },
];

// the shelf, soonest at the top. a full bar is two years
function showStock() {
  stock.sort((a, b) => a.expiry < b.expiry ? -1 : 1);
  $("stock").replaceChildren(...stock.map(s => {
    const row = document.createElement("li"), days = (new Date(s.expiry) - today) / 864e5;
    const name = document.createElement("b"), when = document.createElement("span"), what = document.createElement("span"), life = document.createElement("div");
    name.textContent = s.name;
    when.textContent = month(s.expiry);
    what.textContent = `${s.boxes} boxes, batch ${s.batch}`;
    life.className = days < 180 ? "life soon" : "life";
    life.append(document.createElement("i"));
    life.style.setProperty("--w", Math.max(4, Math.min(100, days / 7.3)) + "%");
    row.append(name, when, what, life);
    return row;
  }));
}

// the same cleaning as checker/photo.py. smooth the grain, take the shadow off, make it twice the size
function clean(image) {
  const scale = Math.min(1, 1600 / Math.max(image.width, image.height)), w = Math.round(image.width * scale), h = Math.round(image.height * scale);
  const canvas = Object.assign(document.createElement("canvas"), { width: w, height: h }), c = canvas.getContext("2d", { willReadFrequently: true });
  c.drawImage(image, 0, 0, w, h);
  const all = c.getImageData(0, 0, w, h), px = all.data, grey = new Uint8Array(w * h), smooth = new Uint8Array(w * h);
  for (let i = 0; i < grey.length; i++) grey[i] = 0.299 * px[4 * i] + 0.587 * px[4 * i + 1] + 0.114 * px[4 * i + 2];
  const nine = new Uint8Array(9);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    let n = 0;
    for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) nine[n++] = grey[Math.min(h - 1, Math.max(0, y + dy)) * w + Math.min(w - 1, Math.max(0, x + dx))];
    smooth[y * w + x] = nine.sort()[4];
  }
  // how bright is the paper near here? the brightest spot in each small square is a good guess
  const size = 32, cw = Math.ceil(w / size), ch = Math.ceil(h / size), paper = new Float32Array(cw * ch);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const k = (y / size | 0) * cw + (x / size | 0); if (smooth[y * w + x] > paper[k]) paper[k] = smooth[y * w + x]; }
  const near = (y, x) => paper[Math.min(ch - 1, Math.max(0, y)) * cw + Math.min(cw - 1, Math.max(0, x))];
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const fy = y / size - 0.5, fx = x / size - 0.5, y0 = Math.floor(fy), x0 = Math.floor(fx), a = fy - y0, b = fx - x0;
    const bright = (1 - a) * ((1 - b) * near(y0, x0) + b * near(y0, x0 + 1)) + a * ((1 - b) * near(y0 + 1, x0) + b * near(y0 + 1, x0 + 1));
    const v = (255 - Math.max(0, bright - smooth[y * w + x]) - 90) * 255 / 130, i = 4 * (y * w + x);
    px[i] = px[i + 1] = px[i + 2] = Math.max(0, Math.min(255, v)); px[i + 3] = 255;
  }
  c.putImageData(all, 0, 0);
  const big = Object.assign(document.createElement("canvas"), { width: w * 2, height: h * 2 }), g = big.getContext("2d");
  g.imageSmoothingQuality = "high"; g.drawImage(canvas, 0, 0, w * 2, h * 2);
  return big;
}

// how far it has got. loading is the first third, reading is the rest
const far = ({ status, progress }) => { $("meter").style.width = (status === "recognizing text" ? 33 + progress * 67 : Math.max(parseFloat($("meter").style.width) || 0, progress * 33)) + "%"; };

let reader;  // it is a few megabytes, so it only gets fetched when somebody picks a note
async function readWords(image) {
  reader ??= Tesseract.createWorker("eng", 1, { logger: far }).then(async w => { await w.setParameters({ tessedit_pageseg_mode: "6", preserve_interword_spaces: "1" }); return w; });
  return (await (await reader).recognize(clean(image))).data.text;
}

let turn = 0;
async function check(source) {
  const mine = ++turn;  // if somebody picks another note while this one is being read, this one gives up
  $("result").hidden = false; $("list").replaceChildren(); $("yes").hidden = true;
  $("heading").textContent = "Reading it"; $("say").textContent = "About 10 seconds the first time.";
  $("shot").src = source; $("meter").style.width = "0"; $("desk").classList.add("reading");
  $("result").scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
  try {
    const image = new Image(); image.src = source; await image.decode();
    const text = await readWords(image);
    const reply = await fetch("/api/check", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text }) });
    const answer = await reply.json();
    if (mine !== turn) return;
    if (!reply.ok) throw new Error(typeof answer.detail === "string" ? answer.detail : "I could not check that one.");
    show(answer);
  } catch (problem) {
    if (mine !== turn) return;
    reader = undefined; $("desk").classList.remove("reading");
    $("heading").textContent = "I could not read that"; $("say").textContent = problem.message || "Try another photo.";
  }
}

function show({ order, problems, ready }) {
  $("desk").classList.remove("reading");
  $("heading").textContent = problems.length ? `${problems.length} thing${problems.length > 1 ? "s" : ""} to look at` : "Everything matches";
  $("say").textContent = order ? `Order ${order}` : "";
  const item = (title, text, ask) => { const li = document.createElement("li"), b = document.createElement("b"); li.className = ask ? "ask" : ""; b.textContent = title; li.append(b, text); return li; };
  $("list").replaceChildren(...problems.map(p => item(`${p.item}, ${p.kind}`, p.detail, true)), ...ready.map(r => item(r.name, `${r.boxes} boxes, batch ${r.batch}, until ${month(r.expiry)}`)));
  [...$("list").children].forEach((li, n) => li.style.setProperty("--n", n));
  $("yes").hidden = !ready.length;
  $("yes").textContent = problems.length ? (ready.length > 1 ? `Put the other ${ready.length} into stock` : "Put the good one into stock") : `Yes, put all ${ready.length} into stock`;
  $("yes").onclick = () => { stock.push(...ready); showStock(); $("yes").hidden = true; $("say").textContent = `Done. ${ready.length} went into stock.${problems.length ? " The rest wait for a person." : ""}`; };
  $("heading").focus({ preventScroll: true });
}

$("pick").addEventListener("click", event => {
  const button = event.target.closest("button"); if (!button) return;
  document.querySelectorAll("#pick button").forEach(b => b.setAttribute("aria-pressed", b === button));
  check(button.dataset.photo);
});
$("own").addEventListener("change", event => { const file = event.target.files[0]; if (file) check(URL.createObjectURL(file)); event.target.value = ""; });
showStock();

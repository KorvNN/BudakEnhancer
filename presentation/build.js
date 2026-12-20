// assets/ -> Budak.pptx.  PPTX_SKILL: apply_theme.js'in bulunduğu klasör.
const path = require("path"), fs = require("fs");
const pptxgen = require("pptxgenjs"), JSZip = require("jszip");
const { applyTheme } = require(path.join(process.env.PPTX_SKILL, "scripts/apply_theme.js"));
const A = n => path.join(__dirname, "assets", n + ".png");
const { info, tree, avg, wins } = JSON.parse(fs.readFileSync(path.join(__dirname, "assets/data.json")));
const OUT = path.join(__dirname, process.argv[2] || "Budak.pptx");

const THEME = { name: "Budak", headFontFace: "Arial", bodyFontFace: "Arial", colors: {
  dk1: "1B1F1D", lt1: "FFFFFF", dk2: "163828", lt2: "EDF3EF", accent1: "2E8B57", accent2: "F47230",
  accent3: "257DE0", accent4: "F2A600", accent5: "EE7FAC", accent6: "6A4CE2", hlink: "257DE0", folHlink: "6A4CE2" } };
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; pres.title = "Budak: a denoising layer that picks its own filters"; pres.author = "Efe Körün";
pres.theme = { headFontFace: "Arial", bodyFontFace: "Arial" };
const C = pres.SchemeColor, GRAY = "6B706D", PALE = "D5DBD7";
const ph = (name, type, x, y, w, h, o) => ({ placeholder: { options: { name, type, x, y, w, h, margin: 0, ...o }, text: "" } });
pres.defineSlideMaster({ title: "CONTENT", background: { color: C.background1 }, margin: 0.5,
  objects: [ph("title", "title", 0.5, 0.4, 12.33, 0.7, { fontSize: 32, bold: true, color: C.text2, align: "left", valign: "middle" })],
  slideNumber: { x: 12.23, y: 7.0, w: 0.6, h: 0.3, fontSize: 10, color: GRAY, align: "right" } });
pres.defineSlideMaster({ title: "DARK", background: { color: C.text2 }, margin: 0.5,
  objects: [ph("title", "title", 0.7, 0.9, 6.6, 1.2, { fontSize: 44, bold: true, color: C.background1, align: "left", valign: "middle" })] });

let section;
const slide = (title, notes, master = "CONTENT") => {
  const s = pres.addSlide({ masterName: master, sectionTitle: section });
  s.addText(title, { placeholder: "title" }); s.addNotes(notes); return s;
};
const begin = t => { section = t; pres.addSection({ title: t }); };
const text = (s, t, x, y, w, h, o = {}) => s.addText(t, { isTextBox: true, x, y, w, h, margin: 0, fontSize: 16, color: C.text1, valign: "top", ...o });
const card = (s, x, y, w, h, o = {}) => s.addShape(pres.ShapeType.roundRect, { x, y, w, h, rectRadius: 0.08, fill: { color: C.background2 }, line: { color: C.background2 }, ...o });
const img = (s, n, x, y, w, h, alt, o = {}) => s.addImage({ path: A(n), x, y, w, h, altText: alt, objectName: alt, ...o });
const frame = (s, x, y, w, h, color, pt) => s.addShape(pres.ShapeType.rect, { x, y, w, h, fill: { color: C.background1, transparency: 100 }, line: { color, width: pt } });
const arrow = (s, x, y, w) => s.addShape(pres.ShapeType.line, { x, y, w, h: 0, line: { color: C.accent1, width: 2.5, endArrowType: "triangle" } });
const line = (s, x1, y1, x2, y2, color, width) => s.addShape(pres.ShapeType.line, { x: Math.min(x1, x2), y: y1, w: Math.max(Math.abs(x2 - x1), 0.001), h: y2 - y1, flipH: x2 < x1, line: { color, width } });
const art = (s, n, x, y, z, alt, h = z) => img(s, "art_" + n, x, y, z, h, alt);
const corner = (s, n, alt) => art(s, n, 11.78, 0.22, 1.05, alt); // her sayfanın konusu, sağ üstte
const db = v => v.toFixed(1) + " dB";

// ---------------------------------------------------------------- 1
begin("1 Problem and analysis");
{
  const s = slide("Budak", "Hello, we are presenting Budak. The name is Turkish: it means a knot or bud on a branch, and budamak means pruning. Our layer grows a tree of filters and prunes it.\n\nIt is an intermediate layer: noisy photo in, clean photo out.", "DARK");
  text(s, "A denoising layer that picks its own filters", 0.7, 2.2, 5.9, 1.2, { fontSize: 26, color: C.background1 });
  art(s, "branch", 0.6, 3.15, 4.7, "Drawing of a budding branch", 4.7 * 122 / 240);
  text(s, "Efe Körün", 0.7, 5.75, 5.9, 0.35, { fontSize: 18, bold: true, color: C.background1 });
  text(s, "SEC 401.1 Basic Methods of Image Processing\n28 December 2026", 0.7, 6.15, 5.9, 0.65, { fontSize: 14, color: PALE });
  img(s, "node_noisy", 7.3, 0.9, 2.75, 2.75, "Noisy crop"); img(s, "node_00", 10.15, 0.9, 2.75, 2.75, "After repair");
  img(s, "node_09", 7.3, 3.75, 2.75, 2.75, "After first filter"); img(s, "node_final", 10.15, 3.75, 2.75, 2.75, "Final result");
}
{
  const s = slide("No single filter handles every noise", "Same photo, two kinds of noise, two filters.\n\nThe median filter handles salt and pepper reasonably, but blurs under Gaussian noise. NLM is better on Gaussian noise, but does nothing for salt and pepper.\n\nSo somebody has to look at the noise and choose. We want the layer to do that itself.\n\nPSNR: higher is better. Values are for the whole photo; the slide shows a crop.");
  const cols = [["Noisy", "noisy"], ["Median 3x3", "median"], ["NLM", "nlm"]], rows = [["Salt & pepper 30%", "sp"], ["Gaussian σ = 25", "gauss"]];
  cols.forEach(([t], i) => text(s, t, 3.3 + i * 3.1, 1.3, 2.5, 0.3, { bold: true }));
  rows.forEach(([t, k], r) => {
    const y = 1.7 + r * 2.7;
    text(s, t, 0.5, y, 2.5, 2.3, { fontSize: 20, bold: true, color: C.text2, valign: "middle" });
    art(s, r ? "bell" : "shakers", 0.5, y - 0.12, 1.05, r ? "Drawing of a bell curve" : "Drawing of salt and pepper shakers");
    const best = r ? "nlm" : "median";
    cols.forEach(([, f], i) => {
      const x = 3.3 + i * 3.1;
      img(s, `problem_${k}_${f}`, x, y, 2.3, 2.3, `${t}, ${f}`);
      if (f === best) frame(s, x, y, 2.3, 2.3, C.accent1, 4);
      text(s, db(info[`problem_${k}_${f}`]), x, y + 2.33, 2.3, 0.27, { fontSize: 14, bold: f === best, color: f === best ? C.accent1 : GRAY });
    });
  });
}
{
  const s = slide("Budak analyses, repairs, searches and picks", "The four steps of the layer.\n\n1. Analyse: find broken pixels and measure the Gaussian noise level, sigma.\n2. Repair: refill only the broken pixels.\n3. Tree: try filter chains, score each one, keep the best three and continue.\n4. Pick: take the lowest score.\n\nThe layer receives only the noisy photo. Nobody tells it the noise type or level.");
  const steps = [["1  Analyse", "Find broken pixels, measure the noise (σ)", "analyse_mask"], ["2  Repair", "Refill only the broken pixels", "node_00"],
    ["3  Search", "Try filter chains as a tree, score every branch", null], ["4  Pick", "Return the branch with the lowest score", "node_final"]];
  steps.forEach(([h, t, im], i) => {
    const x = 0.5 + i * 3.16, w = 2.85;
    card(s, x, 1.5, w, 4.45);
    if (im) img(s, im, x + 0.3, 1.8, 2.25, 2.25, h);
    else {
      const cx = x + w / 2, n = (a, b, c) => s.addShape(pres.ShapeType.ellipse, { x: a - 0.14, y: b - 0.14, w: 0.28, h: 0.28, fill: { color: c }, line: { color: c } });
      const l1 = [-0.85, 0, 0.85], l2 = [-0.3, 0.3, 0.85];
      l1.forEach((d, k) => line(s, cx, 2.0, cx + d, 2.9, k ? C.accent1 : PALE, 2));
      [[0, -0.3], [0, 0.3], [0.85, 0.85]].forEach(([a, b], k) => line(s, cx + a, 2.9, cx + b, 3.85, k === 1 ? C.accent2 : PALE, 2));
      n(cx, 2.0, C.accent1); l1.forEach((d, k) => n(cx + d, 2.9, k ? C.accent1 : PALE)); l2.forEach((d, k) => n(cx + d, 3.85, k === 1 ? C.accent2 : PALE));
    }
    art(s, ["magnifier", "bandage", "plant", "trophy"][i], x + 2.0, 4.15, 0.62, "Drawing for " + h);
    text(s, h, x + 0.3, 4.3, 2.4, 0.4, { fontSize: 20, bold: true, color: C.text2 });
    text(s, t, x + 0.3, 4.75, 2.35, 1.0);
  });
  text(s, "Input: one noisy photo. No clean original, no noise type, no noise level.", 0.5, 6.3, 12.3, 0.4, { fontSize: 18, bold: true, color: C.accent1 });
}
{
  const s = slide("Step 1: the layer measures the noise itself", `Left: the noisy photo. Right: pixels the layer marked as broken, in orange.\n\nA black or white pixel is not always broken: it can be real black, or Gaussian noise cut off at 0 or 255. The layer decides by probability.\n\nWe added 30 percent salt and pepper and sigma 25. The layer found ${(100 * info.ratio).toFixed(1)} percent and sigma ${info.sigma.toFixed(1)}.`);
  corner(s, "magnifier", "Drawing of a magnifier over pixels");
  img(s, "analyse_noisy", 0.5, 1.5, 3.9, 3.9, "Noisy input"); img(s, "analyse_mask", 4.7, 1.5, 3.9, 3.9, "Broken pixels in orange");
  text(s, "Noisy input", 0.5, 5.5, 3.9, 0.35); text(s, "Broken pixels found (orange)", 4.7, 5.5, 3.9, 0.35);
  [["Broken pixels", (100 * info.ratio).toFixed(1) + "%", "we added 30%"], ["Gaussian level σ", info.sigma.toFixed(1), "we added 25"]].forEach(([a, b, c], i) => {
    const y = 1.5 + i * 2.05; card(s, 9.0, y, 3.83, 1.85);
    art(s, i ? "bell" : "pixels", 11.45, y + 0.4, 1.1, i ? "Drawing of a bell curve" : "Drawing of broken pixels");
    text(s, a, 9.3, y + 0.2, 3.3, 0.3); text(s, b, 9.3, y + 0.52, 3.3, 0.75, { fontSize: 40, bold: true, color: C.accent1 }); text(s, c, 9.3, y + 1.35, 3.3, 0.3, { fontSize: 14, color: GRAY });
  });
  text(s, "A black or white pixel is not always broken. It can be real, or Gaussian noise cut off at 0 or 255. The layer decides by probability.", 0.5, 6.15, 12.0, 0.7);
}
{
  const s = slide("Step 2: repair only the broken pixels", "Healthy pixels are never touched in this step.\n\nFirst, broken pixels are filled from healthy neighbours. Edges look jagged.\n\nThen we re-estimate only the broken pixels 25 times with a DCT filter. The threshold drops each round, so coarse structure settles first and fine detail follows.\n\nWhy 25 rounds? We compared settings on 13 separate tuning photos, never on the test photos.\n\nThis example has only salt and pepper noise. The refill is itself a branch in the tree, so the layer uses it only when it scores better.");
  corner(s, "bandage", "Drawing of a bandage");
  const it = [["Noisy", "noisy"], ["Fill from neighbours", "fill"], ["+ 25 refill rounds", "refill"], ["Original", "original"]];
  it.forEach(([t, k], i) => {
    const x = 0.5 + i * 3.16; img(s, "repair_" + k, x, 1.6, 2.85, 2.85, t);
    text(s, t, x, 4.6, 2.85, 0.35, { fontSize: 18, bold: true, color: C.text2 });
    text(s, k === "original" ? "for comparison only" : db(info["repair_" + k]), x, 5.0, 2.85, 0.4, { fontSize: k === "original" ? 14 : 22, color: k === "refill" ? C.accent1 : GRAY, bold: k === "refill" });
  });
  text(s, "Early rounds settle coarse structure, later rounds add fine detail. Healthy pixels stay exactly as they were.", 0.5, 6.0, 12.0, 0.4, { fontSize: 18 });
}
// ---------------------------------------------------------------- 2
begin("2 Score and tree");
{
  const s = slide("How do we score without the original?", "In real use there is no clean original, so we estimate the error in two ways.\n\nHide and guess: hide 5 percent of the healthy pixels, let the layer fill them, and compare with the real values we hid.\n\nSURE, Stein's unbiased risk estimate: a known formula for Gaussian noise. It uses how far the output moved from the input, the measured sigma, and how sensitive the filter is. We measure sensitivity by adding a tiny random change and watching the output.\n\nThe two parts are weighted by p, the share of broken pixels.\n\nIf asked: the score is not equal to the true error. It is often too low. What matters is that it ranks branches well.");
  corner(s, "blind", "Drawing of a blindfolded face");
  [["Salt & pepper: hide and guess", 0.5], ["Gaussian: SURE formula", 6.82]].forEach(([t, x]) => { card(s, x, 1.4, 6.01, 3.75); text(s, t, x + 0.35, 1.65, 5.3, 0.4, { fontSize: 20, bold: true, color: C.text2 }); });
  const g = [["9AA39E", "8C9690", "7F8983"], ["A5ADA8", null, "87918B"], ["B3BAB6", "A5ADA8", "949E98"]];
  g.forEach((row, r) => row.forEach((c, k) => s.addText(c ? "" : "?", { shape: pres.ShapeType.rect, x: 0.85 + k * 0.72, y: 2.4 + r * 0.72, w: 0.68, h: 0.68, margin: 0, align: "center", valign: "middle", fontSize: 24, bold: true, color: C.background1, fill: { color: c || C.accent2 }, line: { color: c || C.accent2 } })));
  text(s, [{ text: "Hide 5% of the healthy pixels", options: { breakLine: true } }, { text: "Let the layer fill them in", options: { breakLine: true } }, { text: "Compare with the real values" }], 3.35, 2.4, 2.95, 2.3, { paraSpaceAfter: 12, valign: "middle", fontSize: 18 });
  ["How far did the output move from the input?", "How strong is the noise (σ)?", "How sensitive is the filter to a tiny change?"].forEach((t, i) => {
    const y = 2.4 + i * 0.82;
    s.addText(String(i + 1), { shape: pres.ShapeType.ellipse, x: 7.17, y, w: 0.5, h: 0.5, margin: 0, align: "center", valign: "middle", fontSize: 16, bold: true, color: C.background1, fill: { color: C.accent1 }, line: { color: C.accent1 } });
    text(s, t, 7.9, y - 0.05, 4.6, 0.6, { valign: "middle", fontSize: 18 });
  });
  text(s, "score = (1 − p) × SURE + p × hidden-pixel error", 0.5, 5.5, 12.33, 0.55, { fontSize: 26, bold: true, color: C.accent1 });
  text(s, "p = share of broken pixels. The score is an estimated error: lower is better.", 0.5, 6.15, 12.33, 0.4);
}
// ağaç
const SHORT = { "refill_dct": "Refill", "filled_median": "Median fix", "filled_bilateral": "Bilat. fix", "nlm(0.4)": "NLM 0.4", "nlm(0.6)": "NLM 0.6", "nlm(0.8)": "NLM 0.8", dct: "DCT", bilateral: "Bilateral", gaussian: "Gaussian",
  "nlm_guided(0.3)": "Guide .3", "nlm_guided(0.5)": "Guide .5", dct_wiener: "Wiener", "detail(0.3)": "Detail .3", "detail(0.6)": "Detail .6", flat_smooth: "Flat" };
const key = p => p.join(">"), win = key(info.tree_path);
const L = [0, 1, 2, 3].map(d => tree.filter(n => n.path.length === d + 1));
const kept = [L[0]];
for (const d of [1, 2]) kept.push([...L[d]].sort((a, b) => a.score - b.score).slice(0, 3));
for (const d of [2, 3]) if (!L[d].every(n => kept[d - 1].some(k => key(k.path) === key(n.path.slice(0, -1))))) throw Error("beam uyuşmuyor");
const G = [{ y: 1.25, z: 0.8 }, { y: 2.4, z: 0.75 }, { y: 4.0, z: 0.58 }, { y: 5.45, z: 0.66 }];
const pos = {};
L.forEach((lv, d) => {
  const order = d ? L[d - 1].map(p => key(p.path)) : [];
  if (d) lv.sort((a, b) => order.indexOf(key(a.path.slice(0, -1))) - order.indexOf(key(b.path.slice(0, -1))) || a.id - b.id);
  lv.forEach((n, i) => { pos[key(n.path)] = { x: 0.5 + 12.33 * (i + 0.5) / lv.length, w: 12.33 / lv.length }; });
});
const is = (arr, n) => arr && arr.some(k => k.id === n.id);
function treeSlide(title, notes, open, pruned, final) {
  // open: açılmış son kat, pruned: elemesi gösterilen son kat
  const s = slide(title, notes), onPath = n => win === key(n.path) || win.startsWith(key(n.path) + ">");
  const state = (n, d) => final ? (onPath(n) ? "win" : "out") : d > pruned ? "new" : is(kept[d], n) ? "keep" : "out";
  const col = { new: GRAY, keep: C.accent1, out: PALE, win: C.accent2 };
  const draw = hot => { for (let d = 1; d <= open; d++) for (const n of L[d]) {
    const st = state(n, d), strong = st === "keep" || st === "win"; if (strong !== hot) continue;
    const a = pos[key(n.path.slice(0, -1))], b = pos[key(n.path)];
    line(s, a.x, G[d - 1].y + G[d - 1].z + (d > 1 ? 0.45 : 0), b.x, G[d].y, st === "new" ? "AEB6B1" : col[st], strong ? 2.5 : 1);
  } };
  draw(false); draw(true);
  for (let d = 0; d <= open; d++) for (const n of L[d]) {
    const { x, w } = pos[key(n.path)], { y, z } = G[d], st = state(n, d), strong = st === "keep" || st === "win";
    img(s, "node_" + String(n.id).padStart(2, "0"), x - z / 2, y, z, z, "Branch " + (n.path.slice(1).join(" > ") || "root"), st === "out" ? { transparency: 72 } : {});
    if (strong) frame(s, x - z / 2, y, z, z, col[st], 3);
    const c = st === "out" ? "8A918D" : C.text1, f = d === 1 ? 12 : 10;
    if (d) text(s, [{ text: SHORT[n.path.at(-1)], options: { breakLine: true } }, { text: n.score.toFixed(d === 1 ? 0 : 1), options: { bold: true, color: strong ? col[st] : c } }], x - w / 2, y + z + 0.03, w, 0.36, { fontSize: f, align: "center", color: c });
    else text(s, [{ text: "Repaired photo", options: { bold: true, breakLine: true } }, { text: "score " + n.score.toFixed(0) }], x + 0.55, y, 2.2, z, { fontSize: 14, valign: "middle" });
    if (d && d === pruned && !final && st === "keep") {
      const rank = kept[d].findIndex(k => k.id === n.id) + 1;
      s.addText(String(rank), { shape: pres.ShapeType.ellipse, x: x - z / 2 - 0.15, y: y - 0.12, w: 0.3, h: 0.3, margin: 0, align: "center", valign: "middle", fontSize: 11, bold: true, color: C.background1, fill: { color: C.accent1 }, line: { color: C.background1, width: 1 } });
    }
  }
  const tried = L.slice(1, open + 1).reduce((a, l) => a + l.length, 0);
  text(s, [{ text: String(tried), options: { fontSize: 32, bold: true, color: C.accent1 } }, { text: "  branches tried", options: { fontSize: 14, color: GRAY } }], 9.6, 1.3, 3.23, 0.6, { align: "right", valign: "middle" });
  text(s, "Number under each photo = estimated error. Lower is better.", 0.5, 6.8, 9, 0.3, { fontSize: 12, color: GRAY });
  // Fidan ağaçla birlikte büyür, eleme adımlarında makas gelir.
  const grow = final ? "trophy" : open && pruned === open ? "shears" : ["seed", "sprout", "plant", "tree"][open];
  const z = [0, 2.5, 1.35][open], gy = [0, 4.0, 5.3][open];
  if (z) art(s, grow, 6.665 - z / 2, gy, z, "Drawing: " + grow); else corner(s, grow, "Drawing: " + grow);
  if (!open) [["Open", "Try several filters on every branch we keep"], ["Score", "Estimate the error of each result, without the original"], ["Prune", "Keep the best three, drop the rest, repeat up to three levels"]].forEach(([h, t], i) => {
    const x0 = 0.5 + i * 4.21; card(s, x0, 3.1, 3.91, 2.5);
    s.addText(String(i + 1), { shape: pres.ShapeType.ellipse, x: x0 + 0.3, y: 3.4, w: 0.55, h: 0.55, margin: 0, align: "center", valign: "middle", fontSize: 18, bold: true, color: C.background1, fill: { color: C.accent1 }, line: { color: C.accent1 } });
    text(s, h, x0 + 1.05, 3.4, 2.6, 0.55, { fontSize: 24, bold: true, color: C.text2, valign: "middle" }); text(s, t, x0 + 0.3, 4.25, 3.3, 1.1, { fontSize: 18 });
  });
  return s;
}
const k1 = kept[1].map(n => `${SHORT[n.path.at(-1)]} ${n.score.toFixed(0)}`).join(", "), k2 = kept[2].map(n => n.score.toFixed(1)).join(", ");
const faded = [];
const T = (...a) => { faded.push(pres.slides.length + 1); return treeSlide(...a); };
T("The tree starts from the repaired photo", "Press forward to grow the tree. Every photo and number here is a real output of the layer for one test photo: 30 percent salt and pepper plus sigma 25.\n\nThe root has score 516: the holes are filled but the Gaussian noise is still there.", 0, 0);
T("Level 1: try nine filters", "Nine branches open. Three of them only polish the filled pixels, and those stay above 500. The other six remove Gaussian noise.", 1, 0);
T("Keep the best three, drop the rest", `The best three stay: ${k1}. The others fade out.\n\nRemember that Bilateral is only third here.`, 1, 1);
T("Level 2: fix what the first filter broke", "Each survivor gets six follow-up filters, 18 new branches.\n\nGuide: NLM again, finding similar patches in the cleaned photo but averaging the original noisy pixels.\nWiener: a second DCT pass that uses the cleaned photo as a guide.\nDetail: adds back part of what was removed.\nFlat: smooths only flat areas.", 2, 1);
T("Keep the best three again", `The best three scores: ${k2}. The first one comes from Bilateral, which was third before.`, 2, 2);
T("Level 3: fifteen more branches", "Each survivor gets the five follow-up filters it has not used yet. Then we stop: three filters is the limit. Branches that gain less than 1 percent are cut.", 3, 2);
T("The winner grew from third place", "The winner is Bilateral, then Guided NLM, then Wiener, with score 86.2.\n\nIf we had followed only the best branch at level 1, we would never have tried this one. That is why three branches stay open.\n\nBe honest if asked: on this photo it gains about 0.1 dB, and on average less than 0.1 dB. We chose this example because it shows the idea clearly.", 3, 3, true);
{
  const s = slide("The winning chain, step by step", "The same crop along the winning path. PSNR is computed with the original, only for this presentation; the layer never sees it.\n\nMost of the gain comes from the repair and the first filter. The next two filters fix side effects and add about 0.7 dB together.");
  corner(s, "chain", "Drawing of a chain");
  const p = i => tree.find(n => key(n.path) === key(info.tree_path.slice(0, i)));
  const it = [["Noisy", "node_noisy", info.tree_noisy], ["Repair", p(1)], ["Bilateral", p(2)], ["Guided NLM", p(3)], ["Wiener", p(4)]];
  it.forEach(([t, n, v], i) => {
    const x = 0.5 + i * 2.53, im = v === undefined ? "node_" + String(n.id).padStart(2, "0") : n, val = v === undefined ? n.psnr : v;
    img(s, im, x, 2.0, 2.2, 2.2, t); if (i < 4) arrow(s, x + 2.23, 3.1, 0.27);
    text(s, t, x, 4.35, 2.2, 0.35, { fontSize: 18, bold: true, color: C.text2 });
    text(s, val.toFixed(1), x, 4.7, 2.2, 0.65, { fontSize: 36, bold: true, color: i === 4 ? C.accent1 : GRAY });
    text(s, "dB PSNR", x, 5.35, 2.2, 0.3, { fontSize: 14, color: GRAY });
  });
  text(s, "Repair and the first filter do most of the work. The next two clean up what is left.", 0.5, 6.1, 12.33, 0.4, { fontSize: 18 });
}
const ax = { catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", catAxisLabelFontSize: 14, valAxisLabelFontSize: 14, catAxisLabelColor: GRAY, valAxisLabelColor: GRAY,
  valGridLine: { color: "E3E8E5", size: 0.75 }, catGridLine: { style: "none" }, legendFontFace: "+mn-lt", legendFontSize: 14, legendColor: C.text1, valAxisTitleFontFace: "+mn-lt", valAxisTitleFontSize: 12, valAxisTitleColor: GRAY,
  dataLabelFontFace: "+mn-lt", dataLabelFontSize: 14, dataLabelColor: C.text1, valAxisLineShow: false };
{
  const s = slide("It picks a near-best branch, blind", "We checked the choice afterwards using the originals of 68 photos.\n\nThe chosen branch is on average only 0.01 to 0.04 dB behind the best branch in its tree. A random branch would lose about 1 dB.\n\nCareful with the claim: this says the choice is good, not that the score equals the true error. On Gaussian and mixed noise the score is often too low, but the ranking is good.");
  corner(s, "target", "Drawing of a target");
  s.addChart(pres.ChartType.bar, [{ name: "Random branch", labels: ["Salt & pepper", "Gaussian", "Mixed"], values: [1.26, 1.00, 0.93] }, { name: "Branch Budak picks", labels: ["Salt & pepper", "Gaussian", "Mixed"], values: [0.01, 0.04, 0.03] }],
    { x: 0.5, y: 1.4, w: 7.9, h: 5.3, barDir: "col", barGapWidthPct: 70, chartColors: ["B4BCB7", C.accent1], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.00", showLegend: true, legendPos: "t", ...ax, valAxisHidden: true, valGridLine: { style: "none" }, showValAxisTitle: false, altText: "Loss against best branch in dB" });
  card(s, 8.8, 1.6, 4.03, 4.6);
  text(s, "≤ 0.04 dB", 9.1, 1.9, 3.5, 0.75, { fontSize: 38, bold: true, color: C.accent1 });
  text(s, "average loss against the best branch in the tree", 9.1, 2.7, 3.4, 0.6);
  text(s, "about 1 dB", 9.1, 3.75, 3.5, 0.65, { fontSize: 32, bold: true, color: GRAY });
  text(s, "lost by picking a branch at random", 9.1, 4.45, 3.4, 0.6);
  text(s, "BSD68. The best branch was found afterwards, using the originals.", 9.1, 5.4, 3.4, 0.6, { fontSize: 12, color: GRAY });
}
// ---------------------------------------------------------------- 3
begin("3 Results");
const lineChart = (s, cases, labels, methods, min, max, unit) => s.addChart(pres.ChartType.line, methods.map(([m, n]) => ({ name: n, labels, values: cases.map(c => +avg[c][m].toFixed(2)) })),
  { x: 0.5, y: 1.4, w: 8.2, h: 5.3, chartColors: methods.map(m => m[2]), lineSize: 2.5, lineDataSymbol: "circle", lineDataSymbolSize: 9, showLegend: true, legendPos: "t", ...ax, valAxisMinVal: min, valAxisMaxVal: max, valAxisMajorUnit: unit, valAxisLabelFormatCode: "0", showValAxisTitle: true, valAxisTitle: "PSNR (dB), higher is better", altText: "PSNR by noise level" });
const callouts = (s, arr, foot) => { arr.forEach(([b, t, c], i) => { const y = 1.6 + i * 1.65; card(s, 9.1, y, 3.73, 1.45); text(s, b, 9.35, y + 0.15, 3.3, 0.6, { fontSize: 30, bold: true, color: c || C.accent1 }); text(s, t, 9.35, y + 0.8, 3.3, 0.55, { fontSize: 14 }); }); text(s, foot, 9.1, 6.6, 3.5, 0.4, { fontSize: 11, color: GRAY }); };
{
  const s = slide("Salt & pepper: ahead at every density", `BSD68: 68 standard photos used in denoising papers. We tuned our parameters on 13 other photos.\n\nAt 30 percent we reach ${avg["0.3|0"].ours.toFixed(2)} dB against ${avg["0.3|0"].inpaint.toFixed(2)} for inpainting, the best rival we tried.\n\nAt 90 percent the gap shrinks to ${(avg["0.9|0"].ours - avg["0.9|0"].inpaint).toFixed(1)} dB and we win on ${wins["0.9|0"].inpaint} of 68 photos. Budak also leads on average SSIM.`);
  corner(s, "shakers", "Drawing of salt and pepper shakers");
  const ps = ["0.05", "0.1", "0.3", "0.5", "0.7", "0.9"];
  lineChart(s, ps.map(p => p + "|0"), ps.map(p => Math.round(p * 100) + "%"), [["ours", "Budak", C.accent1], ["inpaint", "Inpainting", C.accent3], ["adaptive_median", "Adaptive median", C.accent2], ["median3", "Median 3x3", C.accent6]], 0, 50, 10);
  callouts(s, [["+" + (avg["0.3|0"].ours - avg["0.3|0"].inpaint).toFixed(1) + " dB", "over the best rival at 30% noise"], ["68 / 68", "photos won at every density up to 70%"], [wins["0.9|0"].inpaint + " / 68", "photos won at 90%"]], "Average of 68 photos (BSD68)");
}
{
  const s = slide("Gaussian only: close to BM3D", `BM3D is a very strong classical method, and it stays ahead at sigma 10, 15 and 25, by ${(avg["0|10"].bm3d_known - avg["0|10"].ours).toFixed(1)} to ${(avg["0|25"].bm3d_known - avg["0|25"].ours).toFixed(1)} dB.\n\nAt sigma 50 we lead on PSNR, partly because we correct the brightness shift caused by clipping; BM3D has no such step. On SSIM, BM3D stays slightly ahead at all four levels.\n\nThe rivals had help: BM3D was given the true sigma, and NLM and Butterworth were given their best setting using the original. Budak measured sigma itself.`);
  corner(s, "bell", "Drawing of a bell curve");
  const ss = ["10", "15", "25", "50"];
  lineChart(s, ss.map(p => "0|" + p), ss.map(p => "σ = " + p), [["ours", "Budak", C.accent1], ["bm3d_known", "BM3D*", C.accent5], ["nlm_best", "NLM*", C.accent6], ["butterworth_lp_best", "Butterworth*", "EC4647"]], 22, 34, 2);
  const d = (p) => { const v = avg["0|" + p].ours - avg["0|" + p].bm3d_known; return (v < 0 ? "−" : "+") + Math.abs(v).toFixed(1) + " dB"; };
  callouts(s, [[d(10), "against BM3D at σ = 10", C.accent2], [d(25), "against BM3D at σ = 25", C.accent2], [d(50), "against BM3D at σ = 50"]], "* Given the true σ or the best setting. Budak measures σ itself.");
}
{
  const w = wins["0.1|15"]["am+bm3d_known"] + wins["0.3|25"]["am+bm3d_known"];
  const s = slide(`Mixed noise: ahead on ${w} of 136 tests`, `This is the case the layer was built for: both noises at once.\n\nThe best rival is a chain we put together ourselves: adaptive median, then BM3D with the true sigma.\n\n136 tests are 68 photos at two noise levels. The photo shown is close to the median gain, not our best case.`);
  corner(s, "flask", "Drawing of a flask with mixed noise");
  [["Original", "original"], ["Noisy", "noisy", info.tree_noisy], ["Ad. median + BM3D*", "rival", info.tree_rival], ["Budak", "final", info.tree_final]].forEach(([t, k, v], i) => {
    const x = 0.5 + i * 3.16; img(s, "node_" + k, x, 1.4, 2.85, 2.85, t); if (i === 3) frame(s, x, 1.4, 2.85, 2.85, C.accent1, 4);
    text(s, [{ text: t, options: { bold: true } }, { text: v ? "   " + db(v) : "", options: { color: GRAY } }], x, 4.35, 3.0, 0.3, { fontSize: 14 });
  });
  const h = (t, a = "right") => ({ text: t, options: { bold: true, color: GRAY, align: a, fontSize: 14 } }), c = (t, o = {}) => ({ text: t, options: { align: "right", ...o } });
  const row = (n, k) => [c(n, { align: "left" }), c(avg[k].noisy.toFixed(2)), c(avg[k]["am+bm3d_known"].toFixed(2)), c(avg[k].ours.toFixed(2), { bold: true, color: C.accent1 }), c(wins[k]["am+bm3d_known"] + " / 68")];
  s.addTable([[h("Average PSNR (dB), BSD68", "left"), h("Noisy"), h("Ad. median + BM3D*"), h("Budak"), h("Photos won")], row("10% salt & pepper + σ = 15", "0.1|15"), row("30% salt & pepper + σ = 25", "0.3|25")],
    { x: 0.5, y: 4.95, w: 12.33, colW: [4.33, 1.7, 2.7, 1.7, 1.9], rowH: 0.45, fontSize: 16, color: C.text1, valign: "middle", border: { type: "none" } });
  text(s, "* BM3D was given the true σ.", 0.5, 6.6, 6, 0.3, { fontSize: 11, color: GRAY });
}
{
  const a = avg["0.3|25"];
  const s = slide("Which step brings the gain?", "Mixed noise: filling the broken pixels gives the first big jump, and the first filter the second. The second and third filters add little.\n\nOn salt and pepper alone, the 25 refill rounds are the key step.\n\nOn Gaussian noise the second filter adds about 0.5 dB, the third less than 0.1 dB.");
  corner(s, "stairs", "Drawing of steps with a flag");
  s.addChart(pres.ChartType.bar, [{ name: "PSNR", labels: ["Noisy", "Repair", "1 filter", "2 filters", "3 filters"], values: ["noisy", "depth0", "depth1", "depth2", "ours"].map(m => +a[m].toFixed(2)) }],
    { x: 0.5, y: 1.4, w: 8.2, h: 5.3, barDir: "col", barGapWidthPct: 60, chartColors: [THEME.colors.accent1], showTitle: true, title: "Salt & pepper 30% + σ = 25, PSNR (dB)", titleFontFace: "+mn-lt", titleFontSize: 14, titleColor: GRAY, showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.00", showLegend: false, ...ax, valAxisHidden: true, valAxisMinVal: 0, valGridLine: { style: "none" }, altText: "PSNR after each step" });
  const g = avg["0|25"], p = avg["0.3|0"], f = v => "+" + v.toFixed(2) + " dB";
  callouts(s, [[f(p.ours - p.depth0), "from the refill rounds, 30% salt & pepper"], [f(g.depth2 - g.depth1), "from the second filter, Gaussian σ = 25"], [f(g.ours - g.depth2), "from the third filter, Gaussian σ = 25", GRAY]], "Average of 68 photos (BSD68)");
}
{
  const s = slide("Where it falls short", "We want to be open about the limits.\n\nSpeed: for a 512 by 512 photo, about 4 seconds on Gaussian, 5 to 15 on salt and pepper, 12 on mixed. BM3D takes 2.4 seconds and a median filter far less than a millisecond. So it suits single photos, not live video.\n\nBM3D is better on light Gaussian noise.\n\nAt sigma 10, three photos were mistaken for texture and left uncleaned. The reverse also happens on old, grainy photos.\n\nWe added all noise ourselves; real camera noise is untested.");
  [["4–15 s", "per 512 × 512 photo", "Good for single photos, not for live video. BM3D takes 2.4 s."], ["0.1–0.5 dB", "behind BM3D on light Gaussian noise", "For σ between 10 and 25, when no broken pixels are present."],
   ["3 of 68", "photos left uncleaned at σ = 10", "Light noise was mistaken for texture."], ["Untested", "on real camera noise", "All noise in our tests was added by us."]].forEach(([b, h, t], i) => {
    const x = 0.5 + (i % 2) * 6.32, y = 1.5 + Math.floor(i / 2) * 2.65; card(s, x, y, 6.01, 2.35);
    art(s, ["snail", "podium", "texture", "camera"][i], x + 4.93, y + 0.1, 0.88, "Drawing: " + ["snail", "podium, second place", "texture or noise", "camera"][i]);
    text(s, b, x + 0.35, y + 0.25, 5.3, 0.7, { fontSize: 38, bold: true, color: C.accent2 }); text(s, h, x + 0.35, y + 1.02, 5.3, 0.35, { fontSize: 18, bold: true, color: C.text2 }); text(s, t, x + 0.35, y + 1.45, 5.3, 0.65);
  });
}
{
  const s = slide("What to remember", "Three points to close on.\n\nWhat is ours: the filters, SURE and NLM come from the literature. Our work is combining them into one layer that makes its own decisions, and measuring what each part brings.\n\nThank you, we are happy to take questions.", "DARK");
  [["It decides by itself", "It measures the noise, tries filter chains and picks one without the original."], ["It leads on broken pixels", "Ahead of every rival we tried on salt & pepper and mixed noise, on average."], ["Known parts, our combination", "DCT, NLM and SURE come from the literature. Joining them in one self-deciding layer is our work."]].forEach(([h, t], i) => {
    const y = 2.45 + i * 1.4;
    s.addText(String(i + 1), { shape: pres.ShapeType.ellipse, x: 0.7, y: y + 0.05, w: 0.6, h: 0.6, margin: 0, align: "center", valign: "middle", fontSize: 20, bold: true, color: C.text2, fill: { color: C.background1 }, line: { color: C.background1 } });
    text(s, h, 1.6, y, 5.7, 0.4, { fontSize: 20, bold: true, color: C.background1 }); text(s, t, 1.6, y + 0.42, 5.5, 0.6, { color: PALE });
  });
  art(s, "tree", 6.35, 0.95, 1.1, "Drawing of a tree");
  img(s, "tree_noisy", 7.9, 0.9, 4.2, 2.8, "Noisy photo"); img(s, "tree_final", 7.9, 3.85, 4.2, 2.8, "Budak result");
}
{
  const s = slide("References", "Backup slide for questions.");
  corner(s, "books", "Drawing of books");
  const r = [["BM3D", "K. Dabov et al., Image denoising by sparse 3-D transform-domain collaborative filtering, IEEE TIP, 2007"], ["NLM", "A. Buades, B. Coll, J.-M. Morel, A non-local algorithm for image denoising, CVPR, 2005"],
    ["SURE", "C. Stein, Estimation of the mean of a multivariate normal distribution, Annals of Statistics, 1981"], ["Monte Carlo SURE", "S. Ramani, T. Blu, M. Unser, Monte-Carlo SURE, IEEE TIP, 2008"],
    ["Noise level", "J. Immerkær, Fast noise variance estimation, CVIU, 1996"], ["Test photos", "D. Martin et al., A database of human segmented natural images, ICCV, 2001 (BSD68 is a 68-photo subset)"]];
  s.addTable(r.map(([a, b]) => [{ text: a, options: { bold: true, color: C.accent1 } }, { text: b }]), { x: 0.5, y: 1.5, w: 12.33, colW: [2.4, 9.93], rowH: 0.72, fontSize: 15, color: C.text1, valign: "middle", border: { type: "none" } });
}
(async () => {
  await pres.writeFile({ fileName: OUT }); await applyTheme(OUT, THEME);
  // Ağaç slaytları yumuşak geçişle büyüsün.
  const zip = await JSZip.loadAsync(fs.readFileSync(OUT));
  for (const n of faded) {
    const f = `ppt/slides/slide${n}.xml`, x = await zip.file(f).async("string");
    if (!x.includes("</p:clrMapOvr>")) throw Error(f);
    zip.file(f, x.replace("</p:clrMapOvr>", '</p:clrMapOvr><p:transition spd="med"><p:fade/></p:transition>'));
  }
  for (const f of Object.keys(zip.files)) if (zip.files[f].dir) delete zip.files[f];
  fs.writeFileSync(OUT, await zip.generateAsync({ type: "nodebuffer", compression: "DEFLATE" }));
  console.log(pres.slides.length, "slayt; geçişli:", faded.join(" "));
})();

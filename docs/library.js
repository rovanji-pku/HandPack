"use strict";
const el = (id) => document.getElementById(id),
  data = {};
const params = new URL(location.href).searchParams;
const config = {
  system: HP.systems.includes(params.get("system")) ? params.get("system") : "c05",
  side: ["arm", "tool"].includes(params.get("side")) ? params.get("side") : "",
  zh: params.get("lang") === "zh",
};
let rows = [],
  position = 0;
const tr = (a, b) => (config.zh ? b : a);
const escapeText = (a) =>
  String(a)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
function button(name, text, pressed) {
  return (
    '<button type="button" data-value="' +
    name +
    '" aria-pressed="' +
    pressed +
    '">' +
    text +
    "</button>"
  );
}
function drawHeader() {
  const { system, side } = config;
  document.documentElement.lang = config.zh ? "zh-CN" : "en";
  el("libTitle").textContent = tr("Device library", "设备目录");
  el("switch").innerHTML =
    button("c05", "<b>C05</b> " + tr("Automatic", "自动换手"), system === "c05") +
    button("e66", "<b>E66</b> " + tr("Axial", "轴向直连"), system === "e66") +
    button("r66", "<b>R66</b> " + tr("Side", "侧锁旧版"), system === "r66") +
    button("s68", "<b>S68</b> " + tr("Classic", "四角旧版"), system === "s68");
  el("sideBar").innerHTML =
    button("", tr("All", "全部"), !side) +
    button("arm", tr("Arms", "机械臂"), side === "arm") +
    button("tool", tr("Hands & grippers", "手与夹爪"), side === "tool");
  el("find").placeholder = tr("Search by brand, device or plate ID", "输入品牌、型号或板号");
  el("bodyLabel").textContent = tr("With device model", "有设备外形");
  el("hint").textContent = tr(
    "Select a card to rotate the device or inspect its mounting plate. Series references and measurements are labelled separately.",
    "点击卡片查看设备外形或安装面。系列参考、量规和待补资料单独标注。",
  );
  el("lang").textContent = tr("中文", "EN");
  el("explore").textContent = tr("Pair devices ↗", "选型配对 ↗");
  el("explore").href = "./?system=" + system + (config.zh ? "&lang=zh" : "");
  el("references").textContent = tr("Sources & licenses", "模型来源与许可");
  const prev = el("filter").value;
  const brands = [
    ...new Set(data[system].models.filter((m) => !side || m.side === side).map((m) => m.brand)),
  ].sort();
  el("filter").innerHTML =
    '<option value="">' +
    tr("All brands", "全部品牌") +
    "</option>" +
    brands.map((b) => "<option>" + escapeText(b) + "</option>").join("");
  if (brands.includes(prev)) el("filter").value = prev;
  drawCards();
}
function drawCards() {
  const { system, side, zh } = config;
  const q = el("find").value,
    b = el("filter").value;
  rows = [];
  for (const m of data[system].models) {
    if ((side && m.side !== side) || (b && m.brand !== b) || !HP.search(m, q)) continue;
    const url = new URL("./", location.href);
    url.searchParams.set("system", system);
    if (zh) url.searchParams.set("lang", "zh");
    url.searchParams.set(m.side === "arm" ? "arm" : "hand", m.slug);
    url.searchParams.set("view", "device");
    const state = HP.initial(data, url.search);
    const f = HP.plate(state),
      d = HP.device(state),
      c = HP.contact(state, m.side);
    if (el("bodies").checked && !d) continue;
    if (!d && c) {
      state.overlays = true;
      state.gap = 48;
    }
    const file = d ? "device-" + d.id : f ? system + "-" + f.key : "";
    const status = d
      ? d.sketch
        ? tr("Sketch", "据图绘制")
        : d.series
          ? tr("Family 3D", "系列参考")
          : tr("Device 3D", "设备模型")
      : c
        ? tr("Mating part", "配合件")
        : !f
          ? tr("Details pending", "待补资料")
          : HP.route(state).level === "GAUGE"
            ? tr("Gauge", "量规")
            : tr("Plate 3D", "法兰模型");
    const url0 = HP.url(state, url.href, true);
    rows.push({ m, status, file, url: url0 });
  }
  el("counter").textContent =
    system.toUpperCase() + "    /    " + rows.length + tr(" entries", " 条记录");
  el("cards").innerHTML =
    rows
      .map(({ m, file, status }, i) => {
        const codes =
          Array.from(new Set(m.routes.map((r) => r.family).filter(Boolean))).join(" / ") || "—";
        return (
          '<button class="tile" data-pos="' +
          i +
          '"><div class="tileImage">' +
          (file
            ? '<img src="thumbs/' + file + '.webp" loading="lazy" alt="">'
            : '<img src="mark.svg" alt="" width="42">') +
          "<small>" +
          status +
          '</small></div><div class="tileBody"><div class="tileBrand">' +
          escapeText(m.brand) +
          "</div><b>" +
          escapeText(m.model) +
          '</b></div><div class="tileEnd"><span class="mono">' +
          escapeText(codes) +
          '</span><span class="arrow">↗</span></div></button>'
        );
      })
      .join("") ||
    '<div class="empty">' + tr("Nothing matches these filters.", "没有匹配的型号。") + "</div>";
  const u = new URL(location.href);
  u.search = "";
  if (system !== "c05") u.searchParams.set("system", system);
  if (side) u.searchParams.set("side", side);
  if (zh) u.searchParams.set("lang", "zh");
  if (b) u.searchParams.set("brand", b);
  if (q) u.searchParams.set("q", q);
  if (el("bodies").checked) u.searchParams.set("bodies", "1");
  history.replaceState(null, "", u);
}
function show(index) {
  position = (index + rows.length) % rows.length;
  const { m, status, url } = rows[position];
  el("idText").textContent = m.brand + " / " + status;
  el("name").textContent = m.model;
  el("prev").textContent = tr("← Previous", "← 上一件");
  el("next").textContent = tr("Next →", "下一件 →");
  el("position").textContent = position + 1 + " / " + rows.length;
  const f = document.createElement("iframe");
  f.title = "HandPack 3D · " + m.model;
  f.src = url;
  el("slot").replaceChildren(f);
  if (!el("popup").open) el("popup").showModal();
}
document.addEventListener("click", (e) => {
  const b = e.target.closest("button");
  if (!b) return;
  if (b.dataset.pos != null) {
    show(+b.dataset.pos);
    return;
  }
  if (b.dataset.value != null) {
    if (b.closest("#switch")) config.system = b.dataset.value;
    else config.side = b.dataset.value;
    el("filter").value = "";
    drawHeader();
    return;
  }
  if (b.id === "lang") {
    config.zh = !config.zh;
    drawHeader();
  }
  if (b.id === "prev") show(position - 1);
  if (b.id === "next") show(position + 1);
  if (b.id === "dismiss") el("popup").close();
});
el("popup").addEventListener("close", () => el("slot").replaceChildren());
el("find").oninput = el("filter").onchange = el("bodies").onchange = drawCards;
async function main() {
  await Promise.all(
    [
      ["c05", "c05"],
      ["e66", "e66"],
      ["r66", "r66"],
      ["s68", "s68"],
      ["devices", "devices"],
      ["fit", "mating"],
    ].map(async ([k, file]) => (data[k] = await (await fetch(file + ".json")).json())),
  );
  el("find").value = params.get("q") || "";
  el("bodies").checked = params.get("bodies") === "1";
  drawHeader();
  if (
    params.has("brand") &&
    Array.from(el("filter").options).some((o) => o.value === params.get("brand"))
  ) {
    el("filter").value = params.get("brand");
    drawCards();
  }
}
main().catch((err) => {
  el("hint").textContent = err.message;
});

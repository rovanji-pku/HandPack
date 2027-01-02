"use strict";
const $ = (k) => document.getElementById(k);
const repo = "https://github.com/rovanji-pku/HandPack";
const raw = "https://raw.githubusercontent.com/rovanji-pku/HandPack/main/";
const esc = (v) =>
  String(v ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
const fmt = (v) => Number(v.toFixed(3)).toString();
const svgPaths = {
  share: "M11 4H6a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-5 M13 3h8v8 M21 3 10 14",
  reset: "M3 11a9 9 0 1 1 2 7 M3 5v6h6",
  fit: "M3 9V4h5M16 4h5v5M21 15v5h-5M8 20H3v-5",
  go: "m9 5 7 7-7 7",
  swap: "m5 8 4-4m-4 4 4 4M5 8h14M19 16H5m14 0-4-4m4 4-4 4",
  download: "M12 3v12 M7 10l5 5 5-5 M4 16v4h16v-4",
  search: "M18 10a7.5 7.5 0 1 1-15 0 7.5 7.5 0 0 1 15 0 M16 16l6 6",
  link: "M9 15l6-6M13 5l2-2a4.25 4.25 0 0 1 6 6l-4 4a4.2 4.2 0 0 1-5 1 M11 19l-2 2a4.25 4.25 0 0 1-6-6l4-4a4.2 4.2 0 0 1 5-1",
  cube: "m12 2 9 5v10l-9 5-9-5V7z M3 7l9 5 9-5M12 12v10",
  stack: "M2 7l10-5 10 5-10 5z M2 12l10 5 10-5M2 17l10 5 10-5",
  plate:
    "M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0 M16 12a4 4 0 1 1-8 0 4 4 0 0 1 8 0 M12 5v.2M12 18.8v.2M5 12h.2M18.8 12h.2",
  section: "M12 2v20M8 4H4v16h4M16 4h4v16h-4M16 9l4-4M16 15l4-4",
  list: "M8 5h13M8 12h13M8 19h13M3 5h.3M3 12h.3M3 19h.3",
  play: "M7 4v16l12-8z",
  pause: "M8 5v14M16 5v14",
  arm: "M3 21h9M5 21v-4l8-8m3 2-7 7v3M16 11l4-2V5L9 3 6 6l1 3 5 1 M6 6H3v5",
  tool: "M6 13V6a1.5 1.5 0 0 1 3 0v5-7a1.5 1.5 0 0 1 3 0v7-6a1.5 1.5 0 0 1 3 0v6-4a1.5 1.5 0 0 1 3 0v8c0 9-9 9-12 4l-3-5c-1-2 1-3 3-1z",
};
const ico = (k, n = 17) =>
  '<svg aria-hidden="true" width="' +
  n +
  '" height="' +
  n +
  '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="' +
  svgPaths[k] +
  '"/></svg>';
const workshop = globalThis.HPBundle;
const publicBase = workshop?.site || location.href;
const data = {},
  sides = HP.roles,
  kinds = workshop ? [workshop.catalog.system || "r66"] : HP.systems;
let S68,
  st,
  viz,
  querySide,
  bodyFilter = false,
  filterBrand = "",
  playing = 0,
  toastID,
  drawURL,
  showing = "loading";
const tr = (a, b) => (st.zh ? b : a);
const userSide = (k) => (k === "arm" ? tr("Arm", "机械臂") : tr("Hand", "手或夹爪"));
const ref = (k = st.side) => HP.route(st, k);
const part = (k = st.side) => HP.plate(st, k);
const device = (k = st.side) => HP.device(st, k);
const isC = () => st.system === "c05";
const isR = () => st.system === "r66";
const isE = () => st.system === "e66";
const orderText = (k) =>
  ({
    "nut-first": tr(
      "Place four M3 hex nuts in the pockets before mounting the arm plate.",
      "先从臂侧放入四个 M3 六角螺母，再安装臂端板。",
    ),
    "plate-first": tr(
      "Load the native nuts if needed. Join the two plates before attaching the hand or its original flange.",
      "需要原厂安装螺母时先放入，锁好两片法兰后再装手或原配转接环。",
    ),
    "device-first": tr(
      "Mount the hand first. Check the axial driver path before joining the plates.",
      "先装手，再合拢两片法兰。确认内六角扳手能从端面进入。",
    ),
    "short-key": tr(
      "Insert the four screws before fitting the palm. Use a 2.5 mm hex key with an outside leg up to 8.8 mm.",
      "装上掌根前先穿入四颗螺钉。使用 2.5 mm 内六角短扳手，短边外廓不超过 8.8 mm。",
    ),
    gauge: tr(
      "Check the native dimensions only. No load retention is established.",
      "此安装面只用于尺寸比对。",
    ),
  })[k];
const isGauge = (r) => r?.level === "GAUGE";
const evidence = (r) =>
  ({
    STEP: tr("STEP fit checked", "实体对位"),
    MESH: tr("Mesh fit checked", "网格对位"),
    SURFACE: tr("Surface measurements", "曲面测量"),
    PROFILE: tr("Profile comparison", "轮廓比对"),
    DRAWING: tr("Drawing only", "图纸依据"),
    PATTERN: tr("Pattern candidate", "候选孔型"),
    GAUGE: tr("Gauge only", "仅供比对"),
    HOLD: tr("Missing dimensions", "待补尺寸"),
    MANUAL: st.zh
      ? {
          "Device STEP": "设备实体对位",
          "Wrist STEP": "腕部实体对位",
          "Wrist mesh": "腕部网格对位",
          "Flange mesh": "法兰网格对位",
          "Inner face STEP": "内安装面实体对位",
          "Bare wrist STEP": "裸腕实体对位",
          "Hole centers": "孔心测量",
          "Drawing gauge": "图纸比对",
          "Base only": "底座比对",
        }[r?.basis] ||
        r?.basis ||
        "手动版"
      : r?.basis || "Manual",
  })[r?.level];
const typeName = (k) => (k === "arm" ? tr("Arm plate", "臂端板") : tr("Tool plate", "手端板"));
const routeLabel = (r) =>
  r.slug === "nested"
    ? tr("One piece", "一体座")
    : r.option === "S63"
      ? tr("S63 shim", "S63 垫片")
      : r.slug === "breakaway"
        ? tr("Breakaway", "防撞座")
        : r.ring === "OEM rigid"
          ? tr("Rigid", "刚性座")
          : {
              keep: tr("Keep adapter", "保留原配"),
              direct: tr("Direct", "拆环直装"),
              native: tr("Native interface", "原生接口"),
              hold: tr("Awaiting data", "待补资料"),
            }[r.mode];
const external = (href, text, cl = "") =>
  '<a href="' +
  esc(href) +
  '" class="' +
  cl +
  '" target="_blank" rel="noopener noreferrer">' +
  esc(text) +
  " ↗</a>";
const btn = (attr, title, icon, cl = "") =>
  '<button type="button" ' +
  attr +
  ' class="' +
  cl +
  '">' +
  (icon ? ico(icon) : "") +
  esc(title) +
  "</button>";
const attr = (x, v) => "data-" + x + '="' + esc(v) + '"';
const action = (k, text, icon, cl) => btn(attr("do", k), text, icon, cl);
const chip = (label, role = "") => '<span class="tag ' + role + '">' + esc(label) + "</span>";
const toggle = (title, on, k, value, other = "", inside = "") =>
  '<button type="button" aria-pressed="' +
  on +
  '" ' +
  attr(k, value) +
  " " +
  other +
  ">" +
  inside +
  esc(title) +
  "</button>";
const dot = (c) => '<i class="dot ' + c + '"></i>';
const labelName = (m) => esc(m.brand + " " + m.model);
const num = (f) => fmt(f) + " mm";
const activeGap = () =>
  st.view === "pair" ||
  (st.view === "plate" && st.overlays && HP.contact(st, st.side) && HP.option(st, st.side) !== "S63");
function notice(msg) {
  $("toast").textContent = msg;
  $("toast").hidden = false;
  clearTimeout(toastID);
  toastID = setTimeout(() => ($("toast").hidden = true), 3800);
}
function thumb(s, k, kind = "either", lazy = false) {
  const m = HP.device(s, k),
    f = HP.plate(s, k);
  const key = kind !== "plate" && m ? "device-" + m.id : f ? s.system + "-" + f.key : "";
  return key
    ? "<img " +
        (lazy ? 'loading="lazy"' : "") +
        ' decoding="async" alt="" src="' +
        (workshop ? workshop.thumb(key) : "thumbs/" + key + ".webp") +
        '">'
    : ico(k, 41);
}
function selectCards() {
  $("choices").innerHTML = sides
    .map((k, index) => {
      const m = st[k],
        f = part(k),
        has = !!device(k),
        d = HP.delta(st, k),
        active = k === st.side;
      const variant =
        m.routes.length > 1
          ? '<div class="seg routeTabs">' +
            m.routes
              .map((r, i) => toggle(routeLabel(r), st.pick[k] === i, "route", k + "-" + i))
              .join("") +
            "</div>"
          : "";
      return (
        '<article class="choice ' +
        (active ? "current" : "") +
        '"><div class="between"><span class="kicker">' +
        (index ? "02" : "01") +
        " &nbsp; " +
        userSide(k) +
        "</span>" +
        chip(f?.key || "—", k) +
        "</div>" +
        '<button class="product" ' +
        attr("select", k) +
        '><div class="picture">' +
        thumb(st, k) +
        "</div><span><small>" +
        esc(m.brand) +
        "</small><strong>" +
        esc(m.model) +
        "</strong></span>" +
        ico("go", 16) +
        "</button>" +
        variant +
        '<div class="links">' +
        (has ? btn(attr("view", k + "-device"), tr("Device", "整机"), "cube") : "") +
        (f
          ? btn(attr("view", k + "-plate"), tr("Plate", "法兰"), "plate")
          : btn(attr("focus", k), tr("Evidence", "资料"), "list")) +
        "</div>" +
        (d > 0
          ? '<div class="delta">' + tr("Direct saves " + num(d), "直装缩短 " + num(d)) + "</div>"
          : "") +
        "</article>"
      );
    })
    .join("");
}
function dimensions() {
  if (!part("arm") || !part("tool")) {
    $("dimensions").innerHTML =
      '<div class="warn">' +
      tr(
        "A mounting face is still unresolved. Select another device to preview the pair.",
        "所选设备缺少安装尺寸。请更换设备后查看配对。",
      ) +
      "</div>";
    return;
  }
  const a = HP.span(st, "arm"),
    b = HP.span(st, "tool"),
    total = a + b;
  const sections = isC()
    ? [
        [typeName("arm"), a - 9, "arm"],
        [tr("Lock", "快换锁"), 18, "lock"],
        [tr("Tool side", "手端组件"), b - 9, "tool"],
      ]
    : [
        [typeName("arm"), a, "arm"],
        [typeName("tool"), b, "tool"],
      ];
  const gauge = sides.some((k) => isGauge(ref(k)));
  const opts = sides.map((k) => HP.option(st, k)).filter(Boolean);
  let h =
    '<div class="between"><span class="kicker">' +
    tr("Seat spacing", "安装面间距") +
    '</span><strong class="number">' +
    fmt(total) +
    ' <small>mm</small></strong></div><div class="meter">' +
    sections.map(([n, v, c]) => '<i class="' + c + '" style="flex:' + v + '"></i>').join("") +
    "</div>" +
    '<div class="lengthKeys">' +
    sections.map(([n, v, c]) => "<span>" + dot(c) + n + " " + fmt(v) + "</span>").join("") +
    "</div>";
  if (isR() || isE()) {
    const od = Math.max(part("arm").od, part("tool").od);
    h +=
      '<div class="between roundSize"><span>' +
      tr("Outer diameter", "组合外径") +
      "</span><strong>Ø" +
      num(od) +
      '</strong></div><p class="dim">' +
      (isE()
        ? tr(
            "Four axial M3 × 16 screws on Ø65. Line up the two dimples before closing.",
            "四颗 M3 × 16 轴向螺钉，孔距圆 Ø65。合拢前对齐两侧的小圆点。",
          )
        : tr(
            "Four side screws · M3 × 8. Remove the screws before separating the halves.",
            "四颗侧向 M3 × 8 螺钉。拆开两片法兰前，先退出全部螺钉。",
          )) +
      "</p>" +
      '<a class="jointDemo" href="' +
      (workshop
        ? workshop.cutaway(st.zh)
        : "joint.html?t=36" + (isE() ? "&amp;system=e66" : "") + (st.zh ? "&amp;lang=zh" : "")) +
      '" target="_blank" rel="noopener">' +
      ico("play", 15) +
      (isE()
        ? tr("See the axial joint", "查看轴向装配剖面")
        : tr("See inside one screw", "查看侧锁装配剖面")) +
      " ↗</a>";
  }
  if (isC() && part("arm").key === "A50")
    h +=
      '<label class="rise"><input type="checkbox" id="rise" ' +
      (HP.option(st, "arm") ? "checked " : "") +
      (ref("arm").option ? "disabled" : "") +
      ">" +
      tr("R50 riser · +52 mm", "R50 加高座 · +52 mm") +
      "</label>";
  if (sides.some((k) => ref(k).mode === "keep"))
    h +=
      '<p class="dim">' +
      tr("Excludes the original hardware beyond these seats.", "不含贴合面之外的原厂件长度。") +
      "</p>";
  if (opts.includes("S63"))
    h += '<p class="extra">' + tr("Includes the 7 mm S63 spacer.", "含 S63 垫圈 7 mm。") + "</p>";
  if (gauge)
    h +=
      '<div class="warn">' +
      tr("Fit check only. This combination contains a gauge.", "含量规，仅供试配。") +
      "</div>";
  if (part("arm").key === "A40G" && part("tool").key === "T27")
    h +=
      '<div class="warn">' +
      tr("This pairing needs two original converters.", "这一组合需要两件原厂转换法兰。") +
      "</div>";
  $("dimensions").innerHTML = h;
}
function files(f, k) {
  const keys = {
    plate: tr("Plate STEP", "板体 STEP"),
    stl: "STL",
    module: tr("Module", "模块 STEP"),
    drawing: tr("1:1 sheet", "1:1 图纸"),
    dxf: "DXF",
    bom: "BOM",
    driver: tr("Driver gauge STEP", "工具空间量规 STEP"),
  };
  const order = ["plate", "stl", "module", "drawing", "dxf", "bom", "driver"];
  const buttons = order
    .filter((n) => f.files[n] || n === "drawing")
    .map(
      (n) =>
        "<button " +
        attr("file", n) +
        ' class="' +
        (n === "plate" ? "primary" : "") +
        '"><span>' +
        keys[n] +
        "</span>" +
        ico("download", 15) +
        "</button>",
    );
  const op = HP.option(st, k);
  if (op)
    buttons.push(
      "<button " +
        attr("file", "option") +
        "><span>" +
        op +
        " STEP</span>" +
        ico("download", 15) +
        "</button>",
    );
  return buttons.join("");
}
function readout() {
  const k = st.side,
    m = st[k],
    r = ref(),
    f = part(),
    physical = device(),
    body = st.view === "device" && physical;
  const h = [
    '<div class="seg tabs">' +
      sides.map((role) => toggle(userSide(role), k === role, "focus", role)).join("") +
      "</div>",
  ];
  h.push(
    '<div class="infoTitle"><span class="kicker">' +
      (body ? tr("Device reference", "设备参考") : typeName(k)) +
      "</span><h2>" +
      esc(body ? physical.label : f ? (isC() ? (st.zh ? f.zh : f.name) : m.model) : m.model) +
      "</h2></div>",
  );
  if (body) {
    h.push(
      chip(
        physical.sketch
          ? tr("Dimension sketch", "据图绘制")
          : physical.series
            ? tr("Family reference", "系列参考")
            : tr("Visual model", "外观参考"),
        "tool",
      ),
    );
    h.push(
      '<p class="note">' +
        (physical.sketch
          ? tr(
              "Open envelope 118 × 83 × 162.5 mm. The single pivot and jaw profiles illustrate the manufacturer drawing. Mount dimensions remain open.",
              "张开状态外廓 118 × 83 × 162.5 mm。单轴动作与爪形据官方外观图简化，安装尺寸未确认。",
            )
          : tr(
              "This model is shown in its own frame. The pose slider illustrates joint motion. Fit evidence applies to the chosen interface.",
              "这里独立展示设备外形，姿态滑块用于示意关节运动。装配依据只针对所选接口。",
            )) +
        "</p>",
    );
    h.push(
      '<p class="sources">' +
        external(physical.source, tr("Model source", "模型来源")) +
        '<a href="models.html" target="_blank" rel="noopener">' +
        tr("Credits", "许可") +
        " ↗</a></p>",
    );
    const hands = HP.deviceList(st, k);
    if (hands.length > 1)
      h.push(
        '<div class="seg hands">' +
          hands
            .map((x) =>
              toggle(
                x.hand === "L" ? tr("Left hand", "左手") : tr("Right hand", "右手"),
                st.hand === x.hand,
                "lr",
                x.hand,
              ),
            )
            .join("") +
          "</div>",
      );
    h.push("<hr>");
  }
  const profile = body
    ? '<div class="between"><b>' + typeName(k) + "</b>" + chip(f?.key || "—", k) + "</div>"
    : "";
  const tests =
    !isGauge(r) &&
    (["STEP", "MESH"].includes(r.level) ||
      ["Device STEP", "Bare wrist STEP", "Inner face STEP", "Wrist STEP", "Flange mesh"].includes(
        r.basis,
      ));
  h.push(
    profile +
      '<div class="basis">' +
      dot(tests ? "tool" : "lock") +
      esc(evidence(r)) +
      (f && !body ? "<span>" + f.key + "</span>" : "") +
      "</div>",
  );
  if (f) {
    const stats = isC()
      ? [
          [
            tr("Interface", "接口"),
            st.zh
              ? f.key === "T23W"
                ? "四孔选三"
                : f.layout === "radial"
                  ? f.n + " 个径向孔"
                  : f.points
                    ? f.n + " 孔定位"
                    : f.n && f.pcd
                      ? f.n + " 孔 / Ø" + f.pcd
                      : f.summary
              : f.summary,
          ],
          [tr("Plate height", "板体高度"), num(f.plate)],
          [tr("Plate in 7075", "7075 估重"), fmt(+f.check.plate_g_7075.toFixed(1)) + " g"],
        ]
      : [
          [
            tr("Pattern", "孔型"),
            st.zh
              ? f.layout
                  .replace("PCD", "孔距圆")
                  .replace("radial", "径向")
                  .replace("rectangle", "矩形")
                  .replace("asymmetric", "非对称")
                  .replace("irregular", "不等分")
                  .replace("housing", "外壳")
                  .replace("4 on Ø50 + 2 on Ø63", "Ø50 四孔 + Ø63 两孔")
              : f.layout,
          ],
          ...(isR() || isE()
            ? [
                ...(isE()
                  ? [
                      [tr("Main circle", "盘体直径"), "Ø" + num(f.base)],
                      [tr("Ear extension", "圆耳外伸"), num(f.rise)],
                    ]
                  : []),
                [
                  isE() ? tr("Maximum envelope", "最大包络") : tr("Outer diameter", "外径"),
                  "Ø" + num(f.od),
                ],
                [tr("Rotation vs. S68", "相对 S68 转角"), fmt(f.clock) + "°"],
              ]
            : []),
          [tr("Base thickness", "底板厚度"), num(f.height)],
          [tr("CAD volume", "模型体积"), f.cc + " cm³"],
        ];
    h.push(
      "<dl>" +
        stats
          .map(([key, val]) => "<div><dt>" + key + "</dt><dd>" + esc(val) + "</dd></div>")
          .join("") +
        "</dl>",
    );
  }
  if (!physical && f && !workshop)
    h.push(
      '<p class="dim">' +
        tr(
          "Plate preview. A full device model is unavailable for this revision.",
          "此版本可查看接口板，暂未收录整机外观。",
        ) +
        "</p>",
    );
  if (isE() && f)
    h.push(
      '<div class="earOrder"><strong>' +
        tr("Assembly order", "安装顺序") +
        "</strong> " +
        esc(orderText(f.order)) +
        (f.order === "short-key" && !workshop
          ? '<br><a class="jointDemo" href="joint.html?system=e66&amp;demo=key' +
            (st.zh ? "&amp;lang=zh" : "") +
            '" target="_blank" rel="noopener">' +
            tr("Try the short hex key", "演示短扳手换位") +
            " ↗</a>"
          : "") +
        "</div>",
    );
  const note = isC()
    ? st.zh
      ? r.note_zh
      : r.note
    : st.zh && f?.zhManual
      ? f.zhManual.fix + "。" + f.zhManual.note
      : [f?.scope, f?.fix, f?.note].filter(Boolean).join(" ");
  h.push('<p class="note">' + esc(note) + "</p>");
  if (
    isE() &&
    f?.key === "T02" &&
    st.overlays &&
    st.view !== "device" &&
    HP.contact(st, "tool")?.surface
  )
    h.push(
      '<p class="dim">' +
        tr(
          "The bronze palm illustrates tool clearance. Mounting bores come from the separate STEP reference.",
          "铜色掌根显示扳手可用空间，外观模型省略了孔位。安装孔按原厂 STEP 核对。",
        ) +
        "</p>",
    );
  if (!isC() && st.zh && isGauge(r)) h.push('<p class="warn">仅供尺寸比对，不能作为承载依据。</p>');
  if (isE() && f?.clock)
    h.push(
      '<p class="note">' +
        tr(
          "Device features are rotated " +
            fmt(f.clock) +
            "° about +Z. Recheck the tool frame and cable exit.",
          "设备侧绕 +Z 方向转过 " + fmt(f.clock) + "°，请复核工具坐标系和线束方向。",
        ) +
        "</p>",
    );
  if (isR() && f?.clock)
    h.push(
      '<p class="note">' +
        tr(
          "The native mounting features rotate by " +
            fmt(f.clock) +
            "° about +Z to clear the cross bolts. Check connector orientation and the tool frame.",
          "为避开侧向螺钉，设备孔位已绕 +Z 旋转 " + fmt(f.clock) + "°。请核对出线方向和工具坐标系。",
        ) +
        "</p>",
    );
  const urls = [m.source, r.source, ...(r.evidence || [])].filter(Boolean);
  const sources = [...new Set(urls)];
  h.push(
    '<div class="sources">' +
      sources
        .map((u, i) => external(u, i === 0 ? tr("Source", "原始资料") : tr("Ref ", "参考 ") + i))
        .join("") +
      external(
        repo + "/blob/main/" + (isC() ? "adapters/CHECKS.md" : r.report || "manual/README.md"),
        tr("Checks", "验证范围"),
      ) +
      "</div>",
  );
  if (f)
    h.push(
      '<hr><div class="between"><span class="kicker">' +
        tr(isGauge(r) ? "Gauge files" : "Adapter files", isGauge(r) ? "量规文件" : "法兰文件") +
        "</span>" +
        action("drawing", tr("Face view", "查看孔位"), "plate", "textAction") +
        '</div><div class="downloads">' +
        files(f, k) +
        "</div>" +
        '<p class="dim">' +
        tr("Downloads contain HandPack parts only.", "下载内容仅包含 HandPack 自制件。") +
        "</p>",
    );
  return h.join("");
}
function stageUI() {
  const f = part(),
    body = device(),
    k = st.side;
  const tabs = [
    ["pair", tr("Assembly", "装配"), "stack"],
    ["plate", tr("Plate", "法兰"), "plate"],
    ["device", tr("Device", "设备"), "cube"],
  ];
  if (workshop) tabs.pop();
  $("viewBar").innerHTML =
    '<div class="seg">' +
    tabs
      .map(([mode, label, icon]) =>
        toggle(
          label,
          mode === st.view,
          "view",
          k + "-" + mode,
          (mode === "device" && !body) ||
            (mode === "plate" && !f) ||
            (mode === "pair" && (!part("arm") || !part("tool")))
            ? "disabled"
            : "",
          ico(icon, 16),
        ),
      )
      .join("") +
    "</div>";
  let heading = "";
  if (st.view === "pair") {
    const ids = isC()
      ? [HP.option(st, "arm"), part("arm")?.key, "C04", part("tool")?.key, HP.option(st, "tool")]
      : [part("arm")?.key, st.system.toUpperCase(), part("tool")?.key];
    heading = ids.filter(Boolean).join("  /  ");
  } else heading = st.view === "plate" ? (f?.key || "—") + "  /  " + typeName(k) : body?.label;
  $("topTitle").innerHTML =
    '<span class="kicker">' +
    esc(heading) +
    '</span><span id="miniNames">' +
    (st.view === "pair" ? esc(st.arm.model + " + " + st.tool.model) : esc(st[k].model)) +
    "</span>";
  const p = st.view === "device";
  const opts = [];
  const possible =
    !p &&
    (st.view === "pair"
      ? sides.some((s) => HP.contact(st, s))
      : HP.contact(st, k) && HP.option(st, k) !== "S63");
  if (!p && f) {
    if (possible)
      opts.push(
        toggle(tr("Mating part", "原厂接口"), st.overlays, "toggle", "overlays", "", ico("link", 15)),
      );
    if (st.view === "pair" && isC())
      opts.push(toggle(tr("Signals", "占位"), st.signal, "toggle", "signal", "", dot("signal")));
    opts.push(toggle(tr("Section", "剖切"), st.cut, "toggle", "cut", "", ico("section", 15)));
  }
  const slider = (p && body?.moving) || (f && activeGap());
  const v = p ? st.pose : st.gap;
  $("actions").innerHTML =
    (slider
      ? '<div class="slide"><label for="amount">' +
        (p ? tr("Pose", "姿态") : tr("Explode", "分解")) +
        '</label><input id="amount" type="range" min="0" max="100" value="' +
        v +
        '"><output for="amount" class="mono" id="value">' +
        v +
        "%</output>" +
        (p ? btn(attr("do", "play"), "", "play", "play") : "") +
        "</div>"
      : "") + (opts.length ? '<div class="viewOptions">' + opts.join("") + "</div>" : "");
  const pb = $("actions").querySelector(".play");
  if (pb) pb.setAttribute("aria-label", tr("Play pose", "演示姿态"));
  if (st.view === "pair")
    $("legend").innerHTML =
      [
        ["arm", tr("Arm", "臂端")],
        ["tool", tr("Tool", "手端")],
        ["lock", isC() ? tr("Collar", "锁环") : tr("Hardware", "紧固件")],
      ]
        .map(([c, q]) => "<span>" + dot(c) + q + "</span>")
        .join("") +
      (st.overlays && possible
        ? "<span>" + dot("copper") + tr("Reference", "原厂件") + "</span>"
        : "");
  else
    $("legend").textContent = p
      ? tr("Independent model · illustrative pose", "设备独立展示 · 姿态示意")
      : tr("Plate in assembly coordinates", "法兰装配坐标");
  $("tips").textContent = tr("Drag to rotate · Scroll to zoom", "拖动旋转 · 滚轮缩放");
  $("presets").innerHTML =
    (!p && f ? btn(attr("do", "face"), tr("Face", "正视")) : "") +
    btn(attr("do", p ? "face" : "iso"), p ? tr("Side", "侧视") : tr("Isometric", "等轴"));
  $("home").innerHTML = ico("reset");
  $("home").title = tr("Reset view", "重置视角");
  $("expand").innerHTML = ico("fit");
  $("expand").title = tr("Toggle full view", "展开视图");
  if (st.view === "device" && body?.sketch)
    $("legend").textContent = tr("Dimension sketch · no mounting data", "据图绘制 · 无安装数据");
  if (st.view === "device" && body?.series)
    $("legend").textContent = tr("Series reference · illustrative pose", "系列参考 · 姿态示意");
}
function textUI() {
  document.documentElement.lang = st.zh ? "zh-CN" : "en";
  document.body.classList.toggle("embed", st.embed);
  document.title =
    "HandPack · " + st.arm.model + " × " + st.tool.model + " · " + st.system.toUpperCase();
  $("switch").innerHTML = kinds
    .map((x) =>
      toggle(
        x === "c05"
          ? tr("Automatic", "自动换手")
          : x === "e66"
            ? tr("Axial", "轴向直连")
            : x === "r66"
              ? tr("Side", "侧锁旧版")
              : tr("Classic", "四角旧版"),
        x === st.system,
        "system",
        x,
        "",
        "<b>" + x.toUpperCase() + "</b>",
      ),
    )
    .join("");
  $("movie").textContent = isE() ? tr("E66 film", "装配视频") : tr("Watch film", "看视频");
  $("movie").href =
    (workshop ? workshop.site : "") +
    (isE() ? "axial.html" + (st.zh ? "?lang=zh" : "") : "film.html");
  $("lang").textContent = tr("中文", "EN");
  $("share").innerHTML = ico("share") + "<span>" + tr("Share", "分享") + "</span>";
  $("title").textContent = tr("Select a pair", "选择组合");
  $("help").title = tr("Using the selector", "使用说明");
  $("limit").textContent = isC()
    ? tr(
        "Mechanical preview · Signal components reserve space only",
        "机械设计预览 · 信号模块仅用于空间占位",
      )
    : isE()
      ? tr(
          "Fit study · Use E66 on both sides. Check screw access on the actual wrist.",
          "试配设计 · 两侧均使用 E66。请实测腕部螺钉和工具空间。",
        )
      : isR()
        ? tr("Fit study · Use a matching pair of R66 plates", "试配设计 · 两侧均使用 R66 圆盘法兰")
        : tr(
            "Printable fit study · S68 has a separate four-screw interface",
            "打印试配 · S68 为独立四螺钉接口",
          );
  $("credits").textContent = tr("Model credits", "模型与许可");
  $("guide").textContent = tr("Documentation", "工程文档") + " ↗";
  $("guide").href =
    repo + "/tree/main/" + (isC() ? "adapters" : isE() ? "axial" : isR() ? "direct" : "manual");
  $("gallery").textContent = tr("Browse", "目录");
  $("gallery").href = "library.html?system=" + st.system + (st.zh ? "&lang=zh" : "");
  if (workshop) {
    $("switch").innerHTML =
      '<span class="offTag">' +
      st.system.toUpperCase() +
      " &nbsp; / &nbsp; " +
      tr(
        "Offline · " + Object.keys(st.db.families).length + " plates",
        "离线版 · " + Object.keys(st.db.families).length + " 种板型",
      ) +
      "</span>";
    $("limit").textContent = tr(
      "Plate data and CAD downloads work offline. Equipment previews are available online.",
      "法兰、装配和文件下载可离线使用。整机与原厂接口请在线查看。",
    );
    $("credits").textContent = tr("Online models ↗", "在线模型 ↗");
    $("credits").href = workshop.site + "models.html";
    $("gallery").textContent = tr("Online library ↗", "在线目录 ↗");
    $("gallery").href =
      workshop.site + "library.html?system=" + st.system + (st.zh ? "&lang=zh" : "");
  }
  $("embedSelect").innerHTML = sides.map((k) => btn(attr("select", k), userSide(k), k)).join("");
  $("open").textContent = tr("Open full view", "完整视图") + " ↗";
}
function sync() {
  if (workshop) {
    $("open").href = HP.url(st, publicBase, false);
    return;
  }
  const current = HP.url(st, location.href);
  if (current !== location.href) history.replaceState(null, "", current);
  $("open").href = HP.url(st, location.href, false);
}
function notify(kind) {
  showing = kind;
  $("waiting").hidden = kind !== "loading";
  $("waiting").textContent = tr("Loading geometry…", "正在加载三维模型…");
  $("status").hidden = kind === "ok" || kind === "loading";
  if (kind === "unresolved")
    $("status").innerHTML =
      "<b>" +
      tr("Interface not released", "接口尚未发布") +
      "</b><p>" +
      esc(st.zh ? ref().note_zh : ref().note) +
      "</p>" +
      btn(attr("select", st.side), tr("Choose another model", "更换型号"), "swap");
  if (kind === "error" || kind === "flat") {
    const face = st.view === "device" ? "either" : "plate";
    $("status").innerHTML =
      '<div class="fallback">' +
      thumb(st, st.side, face) +
      "</div><p>" +
      tr("Static preview · 3D could not load.", "静态预览 · 三维模型暂未加载。") +
      "</p>" +
      action("retry", tr("Retry", "重试"), "reset");
  }
}
function update(reset = true, load = true) {
  HP.normalize(st);
  textUI();
  selectCards();
  dimensions();
  stageUI();
  $("details").innerHTML = readout();
  $("details").scrollTop = 0;
  sync();
  if (viz && load) viz.load(st, reset);
  else if (!viz) notify(!part() ? "unresolved" : "flat");
}
function searchHits() {
  const rows = st.db.models.filter(
    (m) =>
      m.side === querySide &&
      (!filterBrand || m.brand === filterBrand) &&
      HP.search(m, $("search").value),
  );
  let n = 0;
  const html = rows
    .map((m) => {
      const candidate = { ...st, [querySide]: m, pick: { ...st.pick, [querySide]: 0 } };
      const has = !!HP.device(candidate, querySide);
      if (bodyFilter && !has) return "";
      n++;
      const chips = [...new Set(m.routes.map((q) => q.family || "—"))];
      return (
        '<button class="hit ' +
        (st[querySide].id === m.id ? "active" : "") +
        '" ' +
        attr("id", m.id) +
        '><div class="hitImage">' +
        thumb(candidate, querySide, "either", true) +
        "</div><span><small>" +
        esc(m.brand) +
        "</small><strong>" +
        esc(m.model) +
        '</strong><small class="resultInfo">' +
        esc(chips.join(" / ")) +
        " " +
        (has
          ? " · " +
            (HP.device(candidate, querySide).sketch
              ? tr("Sketch", "示意图")
              : HP.device(candidate, querySide).series
                ? tr("Series", "系列")
                : tr("Device 3D", "整机 3D"))
          : chips[0] === "—"
            ? " · " + tr("No CAD", "待补")
            : " · " + tr("Interface", "接口")) +
        "</small></span>" +
        ico("go", 15) +
        "</button>"
      );
    })
    .join("");
  $("hits").innerHTML =
    html ||
    '<div class="empty">' +
      tr("No model matches these filters.", "没有匹配的型号。") +
      action("clear", tr("Clear filters", "清空筛选")) +
      "</div>";
  $("hits").scrollTop = 0;
  $("chooseMeta").textContent = st.system.toUpperCase() + "   /   " + n + " " + tr("results", "项");
}
function filters() {
  const brands = [...new Set(st.db.models.filter((m) => m.side === querySide).map((m) => m.brand))];
  $("filters").innerHTML =
    '<select id="brandFilter" aria-label="' +
    tr("Manufacturer", "品牌") +
    '"><option value="">' +
    tr("All manufacturers", "全部品牌") +
    "</option>" +
    brands
      .map(
        (m) =>
          "<option " +
          (filterBrand === m ? "selected" : "") +
          ' value="' +
          esc(m) +
          '">' +
          esc(m) +
          "</option>",
      )
      .join("") +
    '</select><label><input type="checkbox" id="bodyFilter" ' +
    (bodyFilter ? "checked" : "") +
    ">" +
    tr("With device model", "有整机模型") +
    "</label>";
}
function choose(k) {
  querySide = k;
  bodyFilter = false;
  filterBrand = "";
  $("chooseTitle").textContent =
    k === "arm" ? tr("Robot arms", "机械臂") : tr("Hands & grippers", "灵巧手与夹爪");
  $("search").placeholder = tr("Search by model, manufacturer or plate ID", "搜索品牌、型号或板号");
  $("search").value = "";
  $("searchLabel").querySelector("span").innerHTML = ico("search", 19);
  filters();
  searchHits();
  $("chooser").showModal();
  if (innerWidth > 700) $("search").focus();
}
function applyModel(m) {
  const k = m.side,
    body = st.view === "device" && st.side === k;
  if (st[k] !== m) {
    st[k] = m;
    st.pick[k] = 0;
    if (k === "arm") st.riser = false;
  }
  st.side = k;
  if (bodyFilter || (body && device(k)) || (st.embed && device(k))) st.view = "device";
  else if (st.view === "device" || !part(k)) st.view = part(k) ? "pair" : "plate";
  st.gap = 0;
  st.pose = 16;
  st.cut = false;
  st.overlays = false;
  st.unknown = [];
  if ($("chooser").open) $("chooser").close();
  update();
}
function changeSystem(system) {
  if (st.system === system) return;
  const prev = st;
  const next = HP.initial(data, "system=" + system);
  next.zh = prev.zh;
  next.embed = prev.embed;
  next.side = prev.side;
  next.hand = prev.hand;
  next.view = prev.view;
  next.pose = prev.pose;
  next.cut = prev.cut;
  next.gap = prev.gap;
  next.signal = prev.signal;
  next.overlays = prev.overlays;
  const miss = [];
  for (const k of sides) {
    const eq = HP.equivalent(prev, next.db, k);
    if (!eq) {
      miss.push(k);
      continue;
    }
    next[k] = eq;
    const old = HP.route(prev, k),
      match = eq.routes.findIndex(
        (r) =>
          r.slug ===
          (old.mode === "keep" && prev.system !== "c05" && eq.routes.some((v) => v.slug === "nested")
            ? "nested"
            : old.slug),
      );
    next.pick[k] = Math.max(0, match);
    if (
      (match < 0 && eq.routes.length > 1) ||
      old.slug === "breakaway" ||
      (old.mode === "keep" && eq.routes[next.pick[k]].mode === "direct")
    )
      miss.push(k);
  }
  if (!sides.some((k) => HP.contact(next, k))) next.overlays = false;
  if (miss.length) {
    const before = miss
      .map(
        (k) =>
          "<p>" +
          labelName(prev[k]) +
          " → <strong>" +
          labelName(next[k]) +
          " / " +
          routeLabel(HP.route(next, k)) +
          "</strong></p>",
      )
      .join("");
    showInfo(
      tr("Review the new selection", "确认另一系统的选型"),
      "<p>" +
        tr(
          "This system has a different set of devices and mounts. Suggested replacement selection",
          "目标系统收录的设备或安装面有差异。切换后建议使用以下配置。",
        ) +
        "</p>" +
        before +
        action(
          "confirmSystem",
          tr("Switch to ", "切换到 ") + system.toUpperCase(),
          "swap",
          "primary",
        ),
    );
    $("info")._next = next;
    return;
  }
  st = next;
  update();
}
function showInfo(title, body) {
  $("modalTitle").textContent = title;
  $("modalBody").innerHTML = body;
  if (!$("info").open) $("info").showModal();
}
function help() {
  const guide = tr(
    [
      [
        "Select the exact hardware",
        "Pick an arm and a hand. Direct replaces the specified outer part. Keep adapter retains the named ring. Check the original hardware revision.",
      ],
      [
        "Inspect the interface",
        "Drag to orbit, pinch or scroll to zoom, and double-click a plate to isolate it. Explode shows part order. Section clips at the centre plane. Mating part adds an available registered reference surface in bronze.",
      ],
      [
        "Explore R66",
        "The first 45% of the slider retracts the four side screws along the 10° axes. The rest separates the plates. The square nuts travel with the arm. R66 and S68 share device families, each uses its own joint.",
      ],
      [
        "View the device",
        "Device shows an independent manufacturer visual or series reference. Poses are illustrative and are not robot commands. The adapter preview and the device model use separate coordinate frames.",
      ],
      [
        "Use the evidence",
        "The fit status tracks individual mounting faces. A gauge does not retain a load. Inspect stops, screw access, thread depth and cable clearance before any bench work. The electronics are space reservations.",
      ],
    ],
    [
      [
        "选准硬件",
        "选择具体臂和手。直装仅替换指定的外转接件，保留原配时按型号匹配薄圈、腕型和止口。",
      ],
      [
        "看清配合面",
        "拖动旋转，滚动或双指缩放，双击装配中的法兰可单独查看。分解展示层次，剖切展示中心截面。“原厂接口”用铜色表示有对位数据的参考件。",
      ],
      [
        "圆盘直连",
        "分解滑块的前 45% 展示四颗侧螺钉沿 10° 斜孔退出，随后两端分开，方螺母保留在臂端。R66 与 S68 的公共端不互配。",
      ],
      [
        "查看独立设备",
        "“设备”模式展示原厂外观或明确标注的系列参考模型。姿态变化仅为运动示意，与快换装配采用独立坐标系，不产生机器人控制指令。",
      ],
      [
        "阅读验证范围",
        "状态对应具体的接口。量规无固定功能，额定承载仍需验证。实测螺纹进深、止口、工具和线束余量后再试配。电路只预留体积。",
      ],
    ],
  );
  if (isE())
    guide[2] = tr(
      [
        "E66 axial screws",
        "The four M3 screws retract along the wrist axis. A marked pilot controls orientation. A flange that covers the heads comes off first. Follow the tool-specific order and support the hardware throughout.",
      ],
      [
        "E66 轴向直连",
        "四颗 M3 螺钉沿腕轴退出。长定位台旁的小圆点标记装配方向。若手端原件遮挡螺钉，应先拆除该原件。按所选板型的装配顺序操作并托住零件。",
      ],
    );
  showInfo(
    tr("Using HandPack", "选型说明"),
    (workshop ? guide.filter((_, i) => i !== 3) : guide)
      .map(([t, b]) => "<h3>" + t + "</h3><p>" + b + "</p>")
      .join("") +
      '<a href="' +
      (workshop ? workshop.site : "") +
      'models.html" target="_blank" rel="noopener">' +
      tr("Model sources and licenses", "模型来源与许可") +
      " ↗</a>",
  );
}
function share() {
  const url = HP.url(st, publicBase, false),
    embedded = HP.url(st, publicBase, true);
  const snippet =
    '<iframe title="HandPack 3D" src="' +
    embedded.replaceAll("&", "&amp;") +
    '" width="100%" height="540" style="border:0" loading="lazy" allowfullscreen></iframe>';
  showInfo(
    tr("Share this selection", "分享当前选型"),
    "<p>" +
      labelName(st.arm) +
      " × " +
      labelName(st.tool) +
      '</p><label class="shareLabel">' +
      tr("Direct link", "直达链接") +
      '<input readonly id="permalink" value="' +
      esc(url) +
      '"></label>' +
      btn(attr("copy", "permalink"), tr("Copy link", "复制链接"), "link", "primary") +
      '<label class="shareLabel">' +
      tr("Embed on a website", "嵌入网页") +
      '<textarea id="snippet" rows="4" readonly>' +
      esc(snippet) +
      "</textarea></label>" +
      btn(attr("copy", "snippet"), tr("Copy embed code", "复制嵌入代码"), "cube", "primary") +
      '<p class="dim">' +
      tr(
        "Use the link in a GitHub README. The iframe works on sites that allow embedding.",
        "在 GitHub README 中使用链接，支持 iframe 的网站可以直接嵌入。",
      ) +
      "</p>",
  );
}
async function copy(k) {
  const input = $(k);
  input.select();
  try {
    await navigator.clipboard.writeText(input.value);
    notice(tr("Copied", "已复制"));
  } catch {
    notice(tr("Select and copy the text above.", "请复制已选中的文本。"));
  }
}
function manualSheet() {
  const names = Object.fromEntries(sides.map((k) => [k, ref(k).label || st[k].model]));
  if (isR() || isE()) return roundSheet(part("arm"), part("tool"), names, st.db);
  return gaugeSVG(part("arm"), part("tool"), names);
}
function drawing() {
  if (drawURL) URL.revokeObjectURL(drawURL);
  const f = part();
  if (!f) return;
  drawURL = isC()
    ? "faces/" + f.key + ".svg"
    : URL.createObjectURL(new Blob([manualSheet()], { type: "image/svg+xml;charset=utf-8" }));
  $("drawTitle").textContent =
    (isC() ? f.key : st.system.toUpperCase()) + " · " + tr("1:1 face sheet", "原尺寸孔位图");
  $("sheet").innerHTML =
    '<img alt="A4" src="' +
    drawURL +
    '"><div class="between"><span class="dim">' +
    tr("Print at actual size. Verify the 100 mm bar.", "原尺寸打印，先量取 100 mm 校准线。") +
    "</span>" +
    btn(attr("file", "drawing"), "SVG", "download", "primary") +
    "</div>";
  $("drawing").showModal();
}
function saveFile(blob, name) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = name;
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 60000);
}
async function download(button) {
  const which = button.dataset.file,
    k = st.side,
    f = part(),
    op = HP.option(st, k);
  if (!f) return;
  let file = f.files[which];
  if (which === "option")
    file =
      op === "S63"
        ? "adapters/library/options/S63_O12.step"
        : "adapters/library/options/R50_shoulder.step";
  if (which === "drawing" && !isC()) {
    saveFile(
      new Blob([manualSheet()], { type: "image/svg+xml;charset=utf-8" }),
      st.system.toUpperCase() + "-" + part("arm").key + "-" + part("tool").key + ".svg",
    );
    return;
  }
  if (!file) return;
  const name =
    st.system.toUpperCase() +
    "-" +
    st[k].slug +
    "-" +
    f.key +
    "-" +
    (which === "option" ? op : which) +
    "." +
    file.split(".").pop();
  const url = which === "drawing" ? "faces/" + f.key + ".svg" : raw + file;
  const original = button.innerHTML;
  button.disabled = true;
  button.textContent = tr("Fetching…", "加载中…");
  try {
    if (workshop) {
      saveFile(await workshop.file(file), name);
      return;
    }
    const abort = new AbortController();
    const timer = setTimeout(() => abort.abort(), 45000);
    const res = await fetch(url, { signal: abort.signal, credentials: "omit" });
    if (!res.ok || /html/.test(res.headers.get("content-type") || "")) throw Error("file");
    const fileData = await res.blob();
    clearTimeout(timer);
    if (!fileData.size) throw Error("empty");
    saveFile(fileData, name);
  } catch {
    if ($("drawing").open) $("drawing").close();
    showInfo(
      tr("Download from GitHub", "从 GitHub 获取"),
      "<p>" +
        tr(
          "The direct download was interrupted. Open the original repository file and choose Download raw file.",
          "直连下载中断，请打开对应文件并选择下载原始文件。",
        ) +
        "</p>" +
        external(repo + "/blob/main/" + file, name),
    );
  } finally {
    button.disabled = false;
    button.innerHTML = original;
  }
}
function stop() {
  if (playing) cancelAnimationFrame(playing);
  playing = 0;
  const b = document.querySelector(".play");
  if (b) {
    b.innerHTML = ico("play");
    b.setAttribute("aria-label", tr("Play pose", "演示姿态"));
  }
}
function slide(v) {
  if (st.view === "device") st.pose = v;
  else st.gap = v;
  if ($("value")) $("value").textContent = v + "%";
  viz?.adjust(st, st.view !== "device");
}
function play() {
  if (playing) {
    stop();
    sync();
    return;
  }
  const b = document.querySelector(".play");
  b.innerHTML = ico("pause");
  b.setAttribute("aria-label", tr("Pause pose", "暂停"));
  const begin = performance.now(),
    phase = Math.acos(1 - (2 * st.pose) / 100);
  const run = (now) => {
    if (!$("amount") || st.view !== "device") {
      stop();
      return;
    }
    const v = Math.round(50 * (1 - Math.cos((now - begin) * 0.00155 + phase)));
    $("amount").value = v;
    slide(v);
    playing = requestAnimationFrame(run);
  };
  playing = requestAnimationFrame(run);
}
function isolate(side) {
  st.side = side;
  st.view = "plate";
  st.cut = false;
  update();
}
document.addEventListener("click", (e) => {
  const b = e.target.closest("button");
  if (!b || !st) return;
  const d = b.dataset;
  if (d.do === "play") {
    play();
    return;
  }
  stop();
  if (b.classList.contains("close")) {
    b.closest("dialog").close();
    return;
  }
  if (d.copy) {
    copy(d.copy);
    return;
  }
  if (d.file) {
    download(b);
    return;
  }
  if (d.system) {
    changeSystem(d.system);
    return;
  }
  if (d.select) {
    choose(d.select);
    return;
  }
  if (d.id) {
    applyModel(st.db.models.find((m) => m.id === d.id));
    return;
  }
  if (d.view) {
    const [k, v] = d.view.split("-");
    st.view = v;
    st.side = k;
    st.cut = false;
    update();
    return;
  }
  if (d.lr) {
    st.hand = d.lr;
    update();
    return;
  }
  if (d.focus) {
    st.side = d.focus;
    update(st.view !== "pair");
    return;
  }
  if (d.route) {
    const [k, i] = d.route.split("-");
    st.pick[k] = +i;
    st.side = k;
    if (k === "arm") st.riser = false;
    if (st.view === "device") st.view = "pair";
    update();
    return;
  }
  if (d.toggle) {
    const k = d.toggle;
    st[k] = !st[k];
    if (k === "cut") {
      viz?.section(st.cut);
      stageUI();
      sync();
    } else if (k === "signal") {
      viz?.adjust(st);
      stageUI();
      sync();
    } else update();
    return;
  }
  switch (b.id || d.do) {
    case "drawing":
      drawing();
      break;
    case "clear":
      $("search").value = "";
      filterBrand = "";
      bodyFilter = false;
      filters();
      searchHits();
      break;
    case "retry":
      if (viz) update();
      else location.reload();
      break;
    case "iso":
    case "home":
      viz?.preset();
      break;
    case "face":
      viz?.preset("face");
      break;
    case "expand":
      document.body.classList.toggle("wide");
      viz?.resize();
      break;
    case "lang":
      st.zh = !st.zh;
      update(false, false);
      if (showing !== "ok") notify(showing);
      break;
    case "help":
      help();
      break;
    case "share":
      sync();
      share();
      break;
    case "confirmSystem":
      st = $("info")._next;
      $("info").close();
      update();
      break;
  }
});
$("search").addEventListener("input", searchHits);
$("search").addEventListener("keydown", (e) => {
  if (e.key === "Enter") $("hits").querySelector("button[data-id]")?.click();
});
document.addEventListener("input", (e) => {
  if (e.target.id === "amount") {
    stop();
    slide(+e.target.value);
  }
});
document.addEventListener("change", (e) => {
  const t = e.target;
  if (t.id === "amount") sync();
  if (t.id === "rise") {
    st.riser = t.checked;
    st.side = "arm";
    update();
  }
  if (t.id === "brandFilter") {
    filterBrand = t.value;
    searchHits();
  }
  if (t.id === "bodyFilter") {
    bodyFilter = t.checked;
    searchHits();
  }
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && !document.querySelector("dialog[open]"))
    document.body.classList.remove("wide");
});
document.addEventListener("visibilitychange", () => {
  if (document.hidden && playing) {
    stop();
    sync();
  }
});
function initialSelection() {
  const q = new URLSearchParams(location.search);
  if (workshop) {
    q.set("system", workshop.catalog.system || "r66");
    q.delete("embed");
    q.delete("mate");
  }
  return HP.initial(data, q);
}
window.addEventListener("popstate", () => {
  stop();
  st = initialSelection();
  update();
});
async function boot() {
  try {
    if (workshop)
      Object.assign(data, {
        [workshop.catalog.system || "r66"]: workshop.catalog,
        devices: [],
        fit: {},
      });
    else
      await Promise.all(
        [
          ["c05", "c05"],
          ["e66", "e66"],
          ["r66", "r66"],
          ["s68", "s68"],
          ["devices", "devices"],
          ["fit", "mating"],
        ].map(async ([key, file]) => {
          const req = await fetch(file + ".json");
          if (!req.ok) throw Error(file);
          data[key] = await req.json();
        }),
      );
    S68 = data.s68;
    st = initialSelection();
    try {
      viz = makeViewport($("viewport"), notify, isolate);
    } catch (err) {
      console.warn("3D unavailable", err.message);
    }
    update();
    if (st.unknown.length)
      showInfo(
        tr("Check this link", "请检查链接"),
        "<p>" +
          tr(
            "A device or route was not found. Review the default selections before downloading.",
            "型号或路线不存在，下载前请确认当前默认选型。",
          ) +
          "</p><p>" +
          esc(st.unknown.join(" · ")) +
          "</p>",
      );
  } catch (error) {
    $("waiting").textContent =
      "Unable to load HandPack. Refresh this page or open the offline selector.";
    $("details").innerHTML = external(repo + "/tree/main/adapters", "GitHub · Offline selector");
    console.error(error);
  }
}
boot();

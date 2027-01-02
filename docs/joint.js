/* Single-station bench sequence, radial X axis points to the screw head. */
"use strict";
const $ = (id) => document.getElementById(id);
const workshop = globalThis.HPBundle;
const params = new URLSearchParams(workshop ? location.hash.slice(1) : location.search);
let zh = params.get("lang") === "zh",
  playing = 0,
  renderer = null,
  active = -1;
const axial = (workshop?.catalog.system || params.get("system")) === "e66";
const state = {
  view: "station",
  system: axial ? "e66" : "r66",
  open: params.get("cut") !== "0",
  amount: HP.clamp(Number.parseFloat(params.get("t") || "30") / 100, 0, 1),
};
if (!Number.isFinite(state.amount)) state.amount = 0.3;
const say = (en, cn) => (zh ? cn : en);
const stops = [0.16, 0.32, 0.57, 0.76, 1];
const chapters = () =>
  axial
    ? [
        [
          say("Seat nut", "装螺母"),
          "M3",
          say(
            "Press a full hex nut flat against the bottom of the arm pocket. Support it while starting the thread.",
            "从臂端放入 M3 六角螺母，使其贴住沉孔底面。起扣前托住螺母。",
          ),
        ],
        [
          say("Stage", "预穿"),
          "2.70 mm",
          say(
            "Insert the screw from the tool face. For the Dex3 palm, park the tip 2.70 mm below the joint plane before bringing the halves together.",
            "从手端预穿螺钉。以 Dex3 为例，先使螺钉尖端退到接合面下方 2.70 mm，留出定位台的空间。",
          ),
        ],
        [
          say("Align", "合拢"),
          "0.25 mm",
          say(
            "Match the two dimples. The long pilot enters the deep seat. The flat faces touch with 0.25 mm of clearance at the tip.",
            "对齐两片圆耳外缘的小圆点。长定位台进入深孔，端面贴合时，定位台底部保留 0.25 mm 间隙。",
          ),
        ],
        [
          say("Start", "起扣"),
          "2.5 AF",
          say(
            "Advance the screw to the nut. Start the M3 thread with a 2.5 mm hex key. If the faces do not meet, check the locating marks first.",
            "让螺钉尖端靠近螺母，用 2.5 mm 内六角起扣。若端面没有贴合，先核对定位标记。",
          ),
        ],
        [
          say("Thread", "旋合"),
          "M3 × 16",
          say(
            "The screw advances 0.5 mm per turn. After 6.2 nominal turns its head is recessed 0.35 mm. On a full joint, tighten in opposite pairs.",
            "每转一圈推进 0.5 mm。名义旋合 6.2 圈后，螺钉头低于端面 0.35 mm。完整法兰应依次对角紧固。",
          ),
        ],
      ]
    : [
        [
          say("Lift", "送入"),
          "10 mm",
          say(
            "Hold the nut at the screw angle. Lift it from the free end into the space beside the tongue. A straight push from the centre hits the plate.",
            "将方螺母按螺钉角度倾斜，从键的自由端向上送到侧窗旁。由中心沿斜线直接推入会碰到底板。",
          ),
        ],
        [
          say("Slide", "入槽"),
          "3.75 mm",
          say(
            "Slide the square nut toward the rim. Its flats keep it from spinning. Hold the nut in place until the socket covers the opening.",
            "沿斜槽向外缘推入方螺母。槽壁限制螺母旋转。保持螺母贴住止挡，直到另一片法兰盖住窗口。",
          ),
        ],
        [
          say("Join", "合拢"),
          "0.25 mm",
          say(
            "Lower the matching pocket over the key. The flat faces should touch while the long key still has 0.25 mm of clearance at its tip.",
            "将配套深槽套到长键上。两片端面先贴合，长键端部仍保留 0.25 mm 间隙。",
          ),
        ],
        [
          say("Insert", "穿入"),
          "10°",
          say(
            "Follow the bore from the rim, pointing the 2 mm hex bit toward the arm by 10°. Keep the joint supported and the two faces together.",
            "用 2 mm 内六角扳手从外缘送入螺钉，朝臂端倾斜 10°。保持两面贴合，托住整个组件。",
          ),
        ],
        [
          say("Thread", "旋合"),
          "M3 × 8",
          say(
            "Turn the screw until the head meets its seat. The model shows the 0.5 mm pitch and a recessed head. Back the screw out fully before separating the parts.",
            "转动螺钉直至螺钉头贴座。示意按 0.5 mm 螺距推进，螺钉头收进外圆。拆开前先完全退出螺钉。",
          ),
        ],
      ];
function sync() {
  if (workshop) return;
  const u = new URL(location.href);
  u.search = "";
  if (axial) u.searchParams.set("system", "e66");
  if (zh) u.searchParams.set("lang", "zh");
  if (!state.open) u.searchParams.set("cut", "0");
  u.searchParams.set("t", +(state.amount * 100).toFixed(1));
  history.replaceState(null, "", u);
}
function button() {
  $("play").textContent = playing ? "Ⅱ" : state.amount === 1 ? "↺" : "▶";
  const name = playing
    ? say("Pause", "暂停")
    : state.amount === 1
      ? say("Replay", "重播")
      : say("Play", "播放");
  $("play").setAttribute("aria-label", name);
  $("play").title = name;
}
function stop() {
  cancelAnimationFrame(playing);
  playing = 0;
  button();
  sync();
}
function update(value) {
  state.amount = HP.clamp(value, 0, 1);
  $("time").value = Math.round(state.amount * 1000);
  $("readout").value = Math.round(state.amount * 100) + "%";
  const ix = stops.findIndex((n) => state.amount <= n);
  if (ix !== active) {
    active = ix;
    for (const [i, el] of Array.from($("steps").children).entries()) {
      el.setAttribute("aria-current", String(i === active));
      el.querySelector("span").hidden = i !== active;
    }
  }
  renderer?.adjust(state, true);
  if (!playing) button();
}
function setText() {
  document.documentElement.lang = zh ? "zh-CN" : "en";
  document.title = say("R66 · Side screw assembly", "R66 · 侧向紧固件装配") + " · HandPack";
  $("title").textContent = say("Inside the R66 joint", "R66 侧向锁紧结构");
  $("intro").textContent = say(
    "A cut through one of four screws. Drag to rotate, play the sequence or select a step.",
    "从四个锁紧点中剖开一个。拖动旋转，播放装配过程，或点选步骤。",
  );
  $("foot").textContent = say(
    "One bench sample in assembly coordinates. Each full pair uses four screws and four nuts.",
    "单个装配试样。完整的一对法兰使用四颗螺钉和四颗方螺母。",
  );
  $("note").textContent = say(
    "Smooth cylinders represent threads. Travel follows the screw pitch. Clamp force and deformation are outside this animation.",
    "螺纹简化为光滑圆柱，旋转与推进按螺距联动。这里展示装配路径，夹紧力和变形另行计算。",
  );
  $("lang").textContent = say("中文", "EN");
  $("cut").textContent = say("Cutaway", "剖开");
  $("cut").setAttribute("aria-pressed", String(state.open));
  $("front").textContent = say("Front", "正视");
  $("iso").textContent = say("Reset", "复位");
  $("sample").textContent = say("Print this sample ↗", "打印试样 ↗");
  $("report").textContent = say("Load study ↗", "受力估算 ↗");
  $("pair").textContent = say("Pair devices ↗", "返回选型 ↗");
  $("pair").href = "./?system=r66" + (zh ? "&lang=zh" : "");
  if (workshop) {
    $("pair").href = workshop.site + "?system=r66" + (zh ? "&lang=zh" : "");
    $("pair").textContent = say("Online selector ↗", "在线选型 ↗");
    $("sample").href = workshop.sample;
    $("sample").textContent = say("Sample ZIP ↓", "下载试样 ZIP ↓");
    $("sample").download = "HandPack-R66-fit.zip";
  }
  if (axial) {
    $("title").textContent = say("Inside an E66 ear", "E66 圆耳装配");
    document.title = $("title").textContent + " · HandPack";
    document.querySelector(".tag").textContent = "E66   /   M3 × 16   /   Ø65";
    $("foot").textContent = say(
      "One of four matching lugs. All four screws tighten along the wrist axis.",
      "展示一组圆耳。完整法兰的四颗螺钉都沿腕轴紧固。",
    );
    $("pair").href = (workshop ? workshop.site : "./") + "?system=e66" + (zh ? "&lang=zh" : "");
    $("home").href = "https://github.com/rovanji-pku/HandPack/tree/main/axial";
    $("home").textContent = "GitHub · E66 ↗";
    $("report").href = "https://github.com/rovanji-pku/HandPack/blob/main/axial/LOADS.md";
    if (workshop) $("sample").download = "HandPack-E66-fit.zip";
    else $("sample").href = $("home").href + "/fit";
  }
  $("time").setAttribute("aria-label", say("Assembly progress", "装配进度"));
  const labels = axial
    ? say(["Pilot", "Receiver", "Hex nut", "Screw"], ["定位台", "配合孔", "六角螺母", "轴向螺钉"])
    : say(["Key", "Socket", "Square nut", "Screw"], ["长键", "深槽", "方螺母", "侧螺钉"]);
  $("legend").innerHTML = labels
    .map(
      (name, i) =>
        '<span><i style="background:' +
        ["#346887", "#eadbc1", "#e3a451", "#263744"][i] +
        '"></i>' +
        name +
        "</span>",
    )
    .join("");
  $("steps").innerHTML = chapters()
    .map(
      ([step, unit, body], i) =>
        '<button type="button" class="step" data-step="' +
        i +
        '"><b>0' +
        (i + 1) +
        "</b><strong>" +
        step +
        "</strong><em>" +
        unit +
        "</em><span>" +
        body +
        "</span></button>",
    )
    .join("");
  active = -1;
  update(state.amount);
  button();
}
function play() {
  if (playing) {
    stop();
    return;
  }
  const begin = performance.now(),
    pos = state.amount >= 0.999 ? 0 : state.amount;
  function frame(ts) {
    update(pos + (ts - begin) / 13500);
    if (state.amount >= 1) {
      stop();
      return;
    }
    playing = requestAnimationFrame(frame);
  }
  playing = requestAnimationFrame(frame);
  button();
}
function status(what) {
  $("waiting").hidden = what === "ok";
  $("play").disabled = what !== "ok";
  $("waiting").textContent =
    what === "loading"
      ? say("Loading the sample…", "正在载入试样…")
      : say(
          "3D unavailable. Open the sample files below.",
          "三维预览暂不可用，可从下方打开试样文件。",
        );
}
$("play").onclick = play;
$("time").oninput = (e) => {
  if (playing) stop();
  update(Number(e.target.value) / 1000);
};
$("time").onchange = sync;
$("steps").onclick = (e) => {
  const b = e.target.closest("[data-step]");
  if (!b) return;
  stop();
  update(stops[+b.dataset.step]);
  sync();
};
$("lang").onclick = () => {
  zh = !zh;
  setText();
  sync();
};
$("cut").onclick = () => {
  stop();
  state.open = !state.open;
  $("cut").setAttribute("aria-pressed", String(state.open));
  renderer?.load(state, false);
  sync();
};
$("front").onclick = () => renderer?.preset("face");
$("iso").onclick = () => renderer?.preset();
document.addEventListener("visibilitychange", () => {
  if (document.hidden && playing) stop();
});
async function boot() {
  setText();
  status("loading");
  try {
    if (workshop) state.db = workshop.catalog;
    else {
      const r = await fetch(state.system + ".json");
      if (!r.ok) throw Error(state.system + " data");
      state.db = await r.json();
    }
    renderer = makeViewport($("viewport"), status, () => {});
    await renderer.load(state);
  } catch (err) {
    status("error");
    console.warn(err.message);
  }
}
boot();

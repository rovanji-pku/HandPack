/* File reader for the self-contained E66 and R66 pages. No network activity at startup. */
"use strict";
globalThis.HPBundle = (() => {
  const pack = JSON.parse(document.querySelector("#e66-files,#r66-files").textContent);
  const raw = (text) => {
    if (!text) throw Error("Missing local file");
    const s = atob(text);
    const a = new Uint8Array(s.length);
    for (let i = 0; i < a.length; i++) a[i] = s.charCodeAt(i);
    return a;
  };
  const url = (b64, type) => URL.createObjectURL(new Blob([raw(b64)], { type }));
  let scene;
  return Object.freeze({
    catalog: pack.catalog,
    site: "https://rovanji-pku.github.io/HandPack/",
    mesh: (filename) => raw(pack.meshes[filename]).buffer,
    thumb: (key) => "data:image/webp;base64," + pack.thumbs[key],
    file: async (filename) => {
      const bytes = raw(pack.files[filename]);
      const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"));
      return new Response(stream).blob();
    },
    sample: pack.sample ? url(pack.sample, "application/zip") : null,
    cutaway: (zh) => {
      if (!scene) scene = url(pack.cutaway, "text/html;charset=utf-8");
      return scene + (zh ? "#lang=zh" : "#lang=en");
    },
  });
})();

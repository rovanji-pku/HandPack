"use strict";
const S68=JSON.parse(document.getElementById("geometry").textContent);
const s68Files=JSON.parse(document.getElementById("files").textContent);
async function getPart(path) {
  const compressed=Uint8Array.from(atob(s68Files[path]),c=>c.charCodeAt(0));
  const bytes=new Blob([compressed]).stream().pipeThrough(new DecompressionStream("gzip"));
  return new Response(bytes).blob();
}

// Chromium ignores download names on direct file:// links. Use the original
// CAD bytes, even when several models share one printable adapter.
document.addEventListener("click",async event=>{
  const a=event.target.closest("a[download]");
  if(!a || !("DecompressionStream" in window))return;
  const path=a.getAttribute("href");
  if(!Object.prototype.hasOwnProperty.call(s68Files,path))return;
  event.preventDefault();
  const link=document.createElement("a");
  link.download=a.download;
  try {
    link.href=URL.createObjectURL(await getPart(path));
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(()=>URL.revokeObjectURL(link.href),30000);
  } catch(error) {
    console.error("Cannot unpack "+path,error);
    alert("Could not unpack this file. Download the matching plate from the device index.");
  }
});

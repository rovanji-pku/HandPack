"use strict";
const $ = id => document.getElementById(id);
const {profiles, ears, parts} = S68;
const sides = ["arm","tool"];
const labels = {geometry:"Model geometry", drawing:"Drawing", family:"Family gauge"};
let view="pair", renderPreview=()=>{}, home=()=>{};
const selected = side => profiles.find(p=>p.models.includes($(side).value));
const modelSlug = side => $(side).value.normalize("NFKC").replace(/Ø/g,"D").replace(/[^a-zA-Z0-9.-]+/g,"_").replace(/_$/,"");

function describe(p){
  const [diam,n,angle]=p.pattern;
  const layout = p.id==="A08" ? "4 on Ø50 + 2 on Ø63" : p.drive ? "Ø"+diam+" radial" : p.mode==="radial" ? "Ø38 sleeve" :
    p.coords ? p.id==="T15" ? "Ø41 irregular" : p.id==="T02" ? "30 × 10" : "20 × 38" :
    "Ø"+diam+" PCD";
  const id=p.id;
  const reg=p.register;
  const feature = p.hold ? "Gauge only · check the exposed mounting face" :
    p.drive ? (p.id==="T23"?"Bare wrist · D-shaped post":"Bare wrist · inner pilot + outer cuff") :
    reg?.outside ? ((reg.inside||p.spigot)?"Inner pilot + outer cup":"Outer support cup")+" · Ø"+reg.outside[0]+" mm rim" :
    reg?.inside ? "Pilot for Ø"+reg.inside[0]+" recess · "+reg.inside[1]+" mm reach" :
    p.spigot ? "Raised seat · Ø"+p.spigot[0]+" mm" : "";
  const sources=p.sources.map((url,i)=>'<a href="'+url+'" target="_blank" rel="noopener">['+(i+1)+']</a>').join(" ");
  $(p.side+"Code").textContent=id;
  $(p.side+"Info").innerHTML=`
    ${feature?'<strong>'+feature+'</strong>':""}
    <div>${layout} · Ø${p.bore} bore · ${p.cc} cm³</div>
    <div>${p.fix}</div>
    <details><summary>${labels[p.basis]} · fit notes &amp; sources</summary>
    <p>${p.note}</p><p>Print ${p.bed} face down. Sources ${sources}</p></details>
    <div class="links"><a href="print/${p.file}.stl" download="${modelSlug(p.side)}_${id}.stl">↓ STL</a>
    <a href="cad/${p.file}.step" download="${modelSlug(p.side)}_${id}.step">↓ STEP</a>
    <button type="button" class="inspect">View face</button></div>`;
  const info=$(p.side+"Info");
  info.querySelector(".inspect").onclick=()=>{
    document.querySelector('[data-mode="'+p.side+'"]').click();
    $("stage").scrollIntoView({block:"nearest"});
  };
  const current=$(p.side).value;
  const alternatives=profiles.flatMap(row=>row.models).filter(name=>name!==current&&name.split(" · ")[0]===current.split(" · ")[0]);
  for(const name of alternatives){
    const link=document.createElement("button");
    link.className="switchMount";
    link.textContent="Switch to "+name.split(" · ")[1]+" →";
    link.onclick=()=>{$(p.side).value=name;refresh()};
    info.appendChild(link);
  }
}

function refresh(){
  const a=selected("arm"),t=selected("tool");
  describe(a);describe(t);
  $("sheet").href="data:image/svg+xml;charset=utf-8,"+encodeURIComponent(gaugeSVG(a,t));
  $("sheet").download=modelSlug("arm")+"__"+modelSlug("tool")+"__S68.svg";
  $("pair").textContent=$("arm").value+" + "+$("tool").value;
  document.title=$("pair").textContent+" | HandPack S68";
  const extra=t.sleeve || (t.spigot && t.spigot[1]) || 0;
  $("status").textContent=+(a.height+(a.spigot?.[1]||0)+t.height+extra).toFixed(2)+" mm between seats · Ø"+Math.min(a.bore,t.bore)+" mm shared bore";
  renderPreview();
}

for(const side of sides){
  const menu=$(side);
  const names=profiles.filter(p=>p.side===side).flatMap(p=>p.models);
  for(const name of names.sort((a,b)=>a.localeCompare(b,"en",{numeric:true}))) menu.add(new Option(name,name));
  menu.value=profiles.find(p=>p.id===(side==="arm"?"A01":"T02")).models[0];
  menu.onchange=refresh;
}
$("gap").oninput=()=>{
  $("gapValue").textContent=$("gap").value+" mm";
  renderPreview();
};
$("reset").onclick=()=>home();
document.querySelectorAll("#mode button").forEach(b=>b.onclick=()=>{
  view=b.dataset.mode;
  document.querySelectorAll("#mode button").forEach(other=>other.classList.toggle("active",other===b));
  document.querySelector(".foot").style.display=view==="pair"?"flex":"none";
  home();
  renderPreview();
});

function init(){
  const host=$("canvas"),scene=new THREE.Scene();
  const renderer=new THREE.WebGLRenderer({alpha:true,antialias:true});
  renderer.setPixelRatio(Math.min(2,window.devicePixelRatio));
  renderer.outputEncoding=THREE.sRGBEncoding;
  renderer.shadowMap.enabled=true;
  renderer.shadowMap.type=THREE.PCFSoftShadowMap;
  host.appendChild(renderer.domElement);
  const camera=new THREE.OrthographicCamera(-100,100,100,-100,.1,2000);
  camera.up.set(0,0,1);
  const controls=new THREE.OrbitControls(camera,renderer.domElement);
  const draw=()=>renderer.render(scene,camera);
  controls.enablePan=false;
  controls.minZoom=.6;controls.maxZoom=6;
  controls.addEventListener("change",draw);
  home=()=>{
    camera.position.set(158,-310,view==="tool"?-270:226);
    camera.zoom=1;
    camera.updateProjectionMatrix();
    controls.target.set(0,0,0);controls.update();draw();
  };
  scene.add(new THREE.HemisphereLight(0xf6fcff,0xc7d5e2,.29));
  for(const [x,y,z,c,power] of [[-4,-3,6,0xfff4df,.84],[3,2,3,0xd5f2ff,.48],[2,-4,-5,0xfff2de,.81]]){
    const light=new THREE.DirectionalLight(c,power);
    light.position.set(x,y,z).multiplyScalar(40);
    if(x===-4){
      light.castShadow=true;
      Object.assign(light.shadow.camera,{left:-105,right:105,top:105,bottom:-105,near:30,far:500});
      light.shadow.camera.updateProjectionMatrix();
      light.shadow.mapSize.set(1024,1024);
      light.shadow.normalBias=.23;
      light.shadow.bias=-.0003;
    }
    scene.add(light);
  }
  const group=new THREE.Group();
  scene.add(group);
  const palette={A:0x216276,T:0xf1e9da,bolt:0x485968,nut:0xfbb256,washer:0xd87f32};
  const mats={},cache={};
  for(const [key,color] of Object.entries(palette)){
    mats[key]=new THREE.MeshStandardMaterial({color:new THREE.Color(color).convertSRGBToLinear(),roughness:.45,metalness:key.length===1 ? .13 : .35});
  }
  const bytes=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0)).buffer;
  function place(id,x,y,z){
    if(!cache[id]){
      const [v,f]=parts[id];
      const geometry=new THREE.BufferGeometry();
      const points=Float32Array.from(new Int16Array(bytes(v)),n=>n/500);
      geometry.setAttribute("position",new THREE.BufferAttribute(points,3));
      geometry.setIndex(new THREE.BufferAttribute(new Uint16Array(bytes(f)),1));
      geometry.computeVertexNormals();
      cache[id]=geometry;
    }
    const object=new THREE.Mesh(cache[id],mats[id]||mats[id[0]]);
    object.castShadow=true;object.receiveShadow=true;
    object.position.set(x,y,z);
    group.add(object);
  }
  renderPreview=()=>{
    group.clear();
    const gap=+$("gap").value;
    if(view!=="pair")place(selected(view).id,0,0,view==="arm"?-6:6);
    else{
      place(selected("arm").id,0,0,gap/2);
      place(selected("tool").id,0,0,-gap/2);
      for(const [x,y] of ears){
        place("nut",x,y,.84*gap);
        place("washer",x,y,-.66*gap);
        place("bolt",x,y,-.96*gap);
      }
    }
    draw();
  };
  const resize=()=>{
    const w=host.clientWidth,h=host.clientHeight;
    renderer.setSize(w,h);
    const scale=Math.max(147/w, (view==="pair"?177:138)/Math.max(h-124,180));
    camera.left=-w*scale/2;camera.right=-camera.left;
    camera.top=h*scale/2;camera.bottom=-camera.top;
    camera.updateProjectionMatrix();draw();
  };
  new ResizeObserver(resize).observe(host);
  resize();home();
}
try{init()}catch(error){
  $("canvas").textContent="3D preview needs WebGL. The file selector still works.";
  console.warn(error);
}
refresh();

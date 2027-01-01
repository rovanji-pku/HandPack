"use strict";
const $=id=>document.getElementById(id);
const {models,families,refs,colors}=JSON.parse($('data').textContent);
const esc=x=>String(x??'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
const pack=(x,prec=3)=>Number(x.toFixed(prec)).toString();
const byModel=name=>models.find(v=>v.model===name);
const groups=['arm','tool'], initial={arm:byModel('RM75-B'),tool:byModel('Revo 2 Basic')};
const state={...initial,picks:{arm:0,tool:0},side:'tool',view:'pair',signal:true,raised:false,zh:false};
const tr=(en,zh)=>state.zh?zh:en;
const cap=side=>side==='arm'?tr('Robot arm','机械臂'):tr('Hand or gripper','手或夹爪');
const level=l=>({STEP:tr('STEP contact checked','STEP 已对位'),MESH:tr('Mesh contact checked','网格已对位'),SURFACE:tr('Surface dimensions','曲面测量'),PROFILE:tr('Profile comparison','轮廓比对'),PATTERN:tr('Pattern candidate','候选孔型'),DRAWING:tr('Drawing only','仅据图纸'),GAUGE:tr('Gauge only','仅作量规'),HOLD:tr('Open question','待补资料')})[l];
const mode=r=>r.ring==='Integral'?tr('One piece','一体座'):r.ring==='S63'?tr('S63 shim','S63 垫圈'):({keep:tr('Keep ring','保留原配'),direct:tr('Direct','拆环直装'),native:tr('Native mount','原生安装面'),hold:tr('Unresolved','资料不足')})[r.mode];
const route=(side=state.side)=>state[side].routes[state.picks[side]];
const fam=(side=state.side)=>families[route(side).family];
const color={arm:'#41688b',core:'#d0832a',tool:'#147e76',option:'#9c8165',signal:'#1796b0'};
const raised=()=>fam('arm')?.key==='A50'&&(route('arm').option==='R50'||state.raised);
const spacer=()=>route('tool').option==='S63';
const dot=c=>'<i class="dot" style="background:'+c+'"></i>';
const reviewed=v=>['STEP','MESH'].includes(v.level);
function segments(list,on,key){
 return '<div class="seg">'+list.map((x,i)=>'<button data-'+key+'="'+i+'" aria-pressed="'+(on===i)+'" class="'+(on===i?'chosen':'')+'">'+esc(x)+'</button>').join('')+'</div>';
}
function routeDelta(side){
 const picks=state[side].routes;
 const direct=picks.find(r=>r.mode==='direct'),keep=route(side).mode==='keep'&&route(side).oem_mm!=null?route(side):picks.find(r=>r.mode==='keep'&&r.oem_mm!=null);
 if(!direct||!keep||route(side).ring==='OEM breakaway')return '';
 const reach=v=>Math.abs(families[v.family].check.assembly_face_z_mm)+(v.oem_mm||0)+(v.option==='S63'?7:0);
 const delta=reach(keep)-reach(direct);
 if(delta<=0)return '';
 return '<div class="trimNote">'+tr('Direct saves '+pack(delta)+' mm at the same datum','同一基准直装缩短 '+pack(delta)+' mm')+'</div>';
}
function drawPicker(){
 $('choices').innerHTML=groups.map((side,i)=>{
  const m=state[side],f=fam(side),rs=m.routes;
  const choices=rs.length<2?'<div class="route">'+mode(rs[0])+'</div>':segments(rs.map(v=>rs.length>2?(v.ring==='OEM rigid'?tr('Rigid','刚性座'):v.ring==='OEM breakaway'?tr('Breakaway','防撞座'):mode(v)):mode(v)),state.picks[side],side+'route');
  return '<section class="deviceBlock"><div class="row"><b>'+cap(side)+'</b><span class="code '+side+'">'+esc(f?.key||'—')+'</span></div>'+
   '<button id="choose-'+side+'" class="device '+(state.side===side?'active':'')+'" data-select="'+side+'"><span><small>'+esc(m.brand)+'</small><strong>'+esc(m.model)+'</strong></span><i>⌄</i></button>'+choices+routeDelta(side)+'</section>';
 }).join('');
 const a=fam('arm'),b=fam('tool');
 if(!a||!b){
  $('length').innerHTML='<div class="warn">'+tr('No stack available for the unresolved interface.','未确认的接口不生成组合。')+'</div>';$('extra').innerHTML='';return;
 }
 const rows=[[color.arm,a.key,a.check.assembly_face_z_mm-9],[color.core,tr('C04 lock','C04 快换锁'),18],[color.tool,tr('Carrier','腕部载体'),14.5],[color.tool,b.key,-23.5-b.check.assembly_face_z_mm]];
 if(raised())rows.unshift([color.option,'R50',52]);
 if(spacer())rows.push([color.option,'S63',7]);
 const sum=rows.reduce((s,v)=>s+v[2],0);
 const gauge=groups.some(s=>route(s).level==='GAUGE');
 $('length').innerHTML='<div class="over">'+tr(gauge?'Gauge face spacing':'Adapter face spacing',gauge?'量规端面间距':'两端安装面间距')+'</div><div class="num">'+pack(sum)+' <small>mm</small></div><div class="bar">'+rows.map(([c,x,n])=>'<i style="background:'+c+';flex:'+n+'"></i>').join('')+'</div>'+
 rows.map(([c,k,n])=>'<div class="row stackRow"><span>'+dot(c)+esc(k)+'</span><b class="mono">'+pack(n)+' mm</b></div>').join('');
 const o=groups.filter(side=>route(side).mode==='keep');
 const extra=o.length?tr('OEM rings beyond these faces are excluded.','端面以外的原厂转接件另计。'):'';
 const known=o.filter(s=>route(s).oem_mm!=null).map(s=>(s==='arm'?tr('Arm','臂端'):tr('Tool','手端'))+' +'+pack(route(s).oem_mm)+' mm');
 $('extra').innerHTML=(a.key==='A50'?'<label class="check"><input type="checkbox" id="rise" '+(raised()?'checked ':'')+(route('arm').option==='R50'?'disabled':'')+'>'+tr('R50 shoulder riser · 52 mm','R50 加高座 · 52 mm')+'</label>':'')+extra+
 (known.length?'<div style="margin-top:4px">'+tr('Reference offset','原厂基准偏移')+' · '+known.join(' / ')+'</div>':'')+
 (a.key==='A40G'&&b.key==='T27'?'<div class="warn">'+tr('This pair uses two physical PiPER converters.','此组合需两件独立的 PiPER 原厂转换法兰。')+'</div>':'')+
 (gauge?'<div class="warn">'+tr('Fit gauge only. No rated attachment.','仅供比对，无承载确认。')+'</div>':'');
}
const files=(k,id,name,w='')=>'<button data-file="'+esc(k+'-'+id)+'" class="'+w+'">'+esc(name)+' <i>↓</i></button>';
function drawInspector(){
 const s=state.side,m=state[s],r=route(),f=fam();
 let h=segments([tr('Arm plate','臂端板'),tr('Tool plate','手端板')],groups.indexOf(s),'side');
 h+='<div class="mark '+s+'">'+esc(r.family||'—')+' &nbsp;·&nbsp; '+esc(m.brand)+'</div><h2>'+esc(f?(state.zh?f.zh:f.name):m.model)+'</h2>';
 h+='<span class="pill '+(reviewed(r)?'':'review')+'"><i class="dot"></i>'+level(r.level)+'</span><p class="note">'+esc(state.zh?r.note_zh:r.note)+'</p>';
 const docs=[[m.source,tr('Source','原厂资料')]];
 if(r.source)docs.push([r.source,tr('Reference','参考图档')]);
 r.refs.forEach(id=>docs.push([refs[id].source,refs[id].file]));
 const unique=new Set();
 h+='<div class="sources">'+docs.filter(d=>{if(unique.has(d[0]))return false;unique.add(d[0]);return true}).map(d=>'<a target="_blank" rel="noopener" href="'+esc(d[0])+'">'+esc(d[1])+' ↗</a>').join('')+'</div>';
 if(!f){$('inspector').innerHTML=h;return;}
 const description=state.zh?(f.key==='T23W'?'四选三 / 分左右手':f.layout==='radial'?f.n+' 个径向孔 / Ø'+f.bore:f.layout==='lateral'?'双侧孔 / 间距 22':f.layout==='housing'?'外壳量规':f.points?f.n+' 个特定坐标':f.n+' 孔 / Ø'+f.pcd+' 分度圆'):f.summary;
 const met=[[tr('Pattern','孔型'),description],[tr('Plate height','板体高度'),pack(f.plate)+' mm'],[tr('Plate in 7075','7075 板体估重'),pack(f.check.plate_g_7075,1)+' g']];
 if(f.skirt)met.splice(2,0,[tr('Projection','凸出长度'),pack(f.skirt)+' mm']);
 h+='<div class="split"></div>'+met.map(([k,v])=>'<div class="metric"><span>'+k+'</span><b>'+esc(v)+'</b></div>').join('');
 h+='<details class="details"><summary>'+tr('Face details','安装面细节 · EN')+'</summary><ul>'+f.spec.map(x=>'<li>'+esc(x)+'</li>').join('')+'</ul></details>';
 const k=f.key;
 h+='<div class="split"></div><div class="over">'+tr('Local files','内嵌文件')+' · '+k+'</div><div class="files">'+
 files(k,'plate.step',tr('Plate STEP','板体 STEP'),'primary')+files(k,'module.step',tr('Module STEP','模块 STEP'))+files(k,'plate.stl','STL')+
 files(k,'face.svg',tr('1:1 SVG','1:1 孔位图'))+files(k,'face.dxf','DXF')+files(k,'parts.csv',tr('Parts CSV','明细 CSV'),'wide')+
 (f.driver?files(k,'access.step',tr('Driver gauge STEP','工具空间量规 STEP'),'wide'):'')+
 ((s==='tool'&&spacer())?files('S63','part','S63 · STEP','wide'):'')+
 ((s==='arm'&&raised())?files('R50','part','R50 · STEP','wide'):'')+'</div>';
 h+='<p class="dim" style="margin-top:12px">'+tr('The module includes one side of the wrist. OEM bodies and the central lock are separate.','模块包含快换机构一侧的零件，原厂外壳和中间锁体另计。')+'</p>';
 $('inspector').innerHTML=h;
}
function topText(){
 document.documentElement.lang=state.zh?'zh-CN':'en';
 document.title='HandPack · '+state.arm.model+' × '+state.tool.model;
 $('headline').textContent=tr('Automatic wrist · Adapter library','自动换手 · 接口库');
 $('language').textContent=tr('中文','EN');$('guide').textContent=tr('Guide','说明');
 $('buildTitle').textContent=tr('Choose your hardware','选择硬件');
 $('reset').textContent='↺ '+tr('Reset view','复位');
 $('sceneTools').innerHTML=segments([tr('Stack','装配'),tr('Exploded','分解'),tr('Plate','单板')],['pair','split','plate'].indexOf(state.view),'view')+
  '<label class="check"><input type="checkbox" id="signals" '+(state.signal?'checked ':'')+(state.view==='plate'?'disabled':'')+'>'+tr('Signals','占位件')+'</label>';
 $('legend').innerHTML=[[color.arm,tr('Arm','臂端')],[color.core,tr('Collar','锁环')],[color.tool,tr('Tool','手端')],[color.signal,tr('Envelope','电子占位')]].map(([c,k])=>'<span>'+dot(c)+k+'</span>').join('');
 $('instructions').textContent=tr('Drag to orbit · Scroll to zoom','拖动旋转 · 滚动缩放');
 $('caption').textContent=state.view==='plate'?(fam()?.key||'—')+' / '+tr('PLATE','板体'):[raised()?'R50':'',route('arm').family||'?', 'C04',route('tool').family||'?',spacer()?'S63':''].filter(Boolean).join('  /  ');
 $('footerText').textContent=tr('Mechanical preview · Signal volumes only · No live pin assignments','机械预览 · 电子件仅表示空间 · 未定义带电引脚');
 $('footerNote').textContent=tr('Device and revision entries','型号及版本')+' '+models.length+'   /   '+tr('Families','板型及量规')+' '+Object.keys(families).length;
}
function choose(side){
 state.searchSide=side;$('searchTitle').textContent=cap(side);
 $('query').value='';$('query').placeholder=tr('Filter by brand, model or plate','搜品牌、型号或板号');hits();$('chooser').showModal();$('query').focus();
}
function hits(){
 const side=state.searchSide;
 const norm=str=>str.toLowerCase().replace(/[^a-z0-9\u3400-\u9fff]/g,'');
 const terms=$('query').value.trim().split(/\s+/).map(norm);
 const filtered=models.filter(m=>{
  if(m.side!==side)return false;
  const names=norm([m.brand+m.model,m.zh+m.model,m.brand==='WUJI'?'无极'+m.model:'',...m.routes.flatMap(r=>[r.family,r.ring])].join(' '));
  return terms.every(x=>names.includes(x));
 });
 $('results').innerHTML=filtered.map(m=>'<button data-id="'+m.id+'" class="hit '+(m.id===state[side].id?'current':'')+'"><span><small class="dim">'+esc(m.brand+(state.zh&&m.zh!==m.brand?' · '+m.zh:''))+'</small><b>'+esc(m.model)+'</b></span><span class="mono">'+esc([...new Set(m.routes.map(v=>(v.family||'—')+(v.level==='GAUGE'?' *':'')))].join(' / '))+'</span></button>').join('')||'<p class="dim">'+tr('No matching hardware','没有匹配的型号')+'</p>';
}
function help(){
 const steps=tr([
  ['01   Choose the physical face','Choose the exact model and revision. Direct removes the specified outer adapter. Keep ring preserves the named factory part. Some models expose only one documented route.'],
  ['02   Read the evidence','STEP and mesh checks compare selected reference parts, not complete machines. A drawing, measured surface or pattern still needs a fit check. A gauge does not retain the tool.'],
  ['03   Read the stack','Spacing runs between the two device-facing seats. It includes selected spacers. Separately listed OEM offsets are reference distances. The exploded view illustrates layers, not a motion sequence.'],
  ['04   Check a part','Save a 1:1 sheet. Print without scaling and measure its 100 mm bar. Look from +Z toward −Z. Blue and teal show arm and tool sides. Side axes in the drawing are not axial holes.'],
  ['05   Before power','Confirm screw depth, seating, cable clearance and retention with the hardware supported and isolated. Signal shapes mark reserved volume. Load tests and electrical integration remain open.']
 ],[
  ['01   先辨认安装面','选准版本。直装只拆掉指定的外侧转接件，保留必要的内腕和接头。保留原配时按标明的零件号安装。'],
  ['02   查看依据','STEP 和网格结果针对列出的原厂参考件。图纸、曲面或孔型仍需试配。量规不承担固定功能。'],
  ['03   理解间距','间距取两块自制件的设备贴合面，含所选垫件。原厂件延长量单列。分解视图只说明层次，不代表运动轨迹。'],
  ['04   复核孔位','以原尺寸打印 SVG，量取 100 mm 标尺。图纸从 +Z 看向 −Z，蓝色为臂端，青色为手端。径向线不是轴向钻孔。'],
  ['05   上电之前','断电并支撑设备，复核螺钉进深、贴面、锁紧与线束余量。信号几何只表示占位，实物承载和电气集成仍需验证。']
 ]);
 $('helpBody').innerHTML=steps.map(v=>'<b>'+esc(v[0])+'</b><p>'+esc(v[1])+'</p>').join('');$('help').showModal();
}
async function blob(id){
 const u=atob($('b-'+id).textContent),b=new Uint8Array(u.length);
 for(let i=0;i<b.length;i++)b[i]=u.charCodeAt(i);
 return new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).blob();
}
async function save(id){
 const m=state[state.side],k=id.split('-')[0];
 const name=(m.brand+'_'+m.model+'_'+k).replace(/[^a-z0-9-]+/ig,'_')+'_'+(id.endsWith('-part')?'option.step':id.slice(k.length+1));
 const a=document.createElement('a');a.href=URL.createObjectURL(await blob(id));a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),30000);
}
const scene=new THREE.Scene(),cam=new THREE.OrthographicCamera(-70,70,70,-70,.1,3000);
const root=new THREE.Group(),store=new Map();
scene.add(root);cam.up.set(0,0,1);
let renderer,orbit,serial=0,scale=160,fallback=null;
const render=()=>{if(renderer)renderer.render(scene,cam)};
function size(){
 if(!renderer)return;
 const box=$('viewport'),w=box.clientWidth,h=box.clientHeight,ar=w/(h||1);
 renderer.setSize(w,h,false);
 const a=scale/2;
 cam.left=-a*Math.max(1,ar);cam.right=-cam.left;cam.top=a/Math.min(1,ar);cam.bottom=-cam.top;
 cam.updateProjectionMatrix();render();
}
function setup(){
 try{
  renderer=new THREE.WebGLRenderer({antialias:true,alpha:true,powerPreference:'low-power'});
  renderer.setPixelRatio(Math.min(devicePixelRatio||1,2));
  renderer.outputEncoding=THREE.sRGBEncoding;
  renderer.toneMapping=THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure=.94;
  renderer.domElement.setAttribute('aria-label','HandPack 3D');
  $('viewport').append(renderer.domElement);
  orbit=new THREE.OrbitControls(cam,renderer.domElement);orbit.enablePan=false;orbit.minZoom=.55;orbit.maxZoom=5;
  orbit.addEventListener('change',render);
  scene.add(new THREE.HemisphereLight(0xf3faff,0xc6dce8,.67));
  for(const [xyz,c,v]of [[[1.3,-1,1.5],0xffefd4,.75],[[-2,1,1.1],0xe4f9ff,.84],[[.4,-1,-1],0xfffffc,.79],[[-1,1,-1],0xc1def7,.58]]){
   const l=new THREE.DirectionalLight(c,v);l.position.set(...xyz);scene.add(l);
  }
  // A small procedural studio environment keeps highlights stable while orbiting.
  const cn=document.createElement('canvas');cn.width=512;cn.height=256;
  const ctx=cn.getContext('2d');ctx.fillStyle='#4c606b';ctx.fillRect(0,0,512,256);
  for(const [x,y,w,h,c] of [[0,0,512,42,'#eaf2fa'],[170,28,125,90,'#ffffff'],[320,20,35,190,'#cce2ee'],[15,100,69,50,'#fef8dd'],[100,200,260,48,'#eefaff']]){
   ctx.fillStyle=c;ctx.fillRect(x,y,w,h);
  }
  const tex=new THREE.CanvasTexture(cn);tex.encoding=THREE.sRGBEncoding;
  tex.mapping=THREE.EquirectangularReflectionMapping;
  const pm=new THREE.PMREMGenerator(renderer);
  scene.environment=pm.fromEquirectangular(tex).texture;pm.dispose();tex.dispose();
  new ResizeObserver(size).observe($('viewport'));
 }catch(e){
  if(renderer)renderer.dispose();renderer=null;
  $('viewport').textContent='';
 }
}
function makePiece(p){
 const geometry=new THREE.BufferGeometry();
 geometry.setAttribute('position',new THREE.Float32BufferAttribute(p.v,3));
 geometry.setIndex(p.t);geometry.computeVertexNormals();
 const signal=p.g==='signal';
 const c=signal?(p.c==='feed'||p.c==='power'?'dc7435':'0babc5'):p.g==='collar'?'dd8c31':p.c==='tool'?'1c9993':p.c==='arm'?'416b90':colors[p.c]||'728997';
 const material=new THREE.MeshStandardMaterial({color:new THREE.Color('#'+c).convertSRGBToLinear(),metalness:signal ? .12 : .44,roughness:signal ? .44 : .34,envMapIntensity:.50,side:THREE.DoubleSide});
 const item=new THREE.Mesh(geometry,material);
 item.name=p.n;item.userData={g:p.g,signal};
 return item;
}
async function meshLayer(k){
 if(!store.has(k))store.set(k,blob(k+'-preview.json').then(v=>v.text()).then(s=>JSON.parse(s).map(makePiece)));
 return store.get(k);
}
function frame(reset){
 if(!renderer)return;
 const bounds=new THREE.Box3().setFromObject(root);
 if(bounds.isEmpty()){render();return;}
 const ctr=bounds.getCenter(new THREE.Vector3()),box=bounds.getSize(new THREE.Vector3());
 const plate=state.view==='plate',t=state.side==='tool';
 const view=new THREE.Vector3(.94,-1.48,plate?(t?-1.9:1.9):-.91);
 const prior=cam.position.clone().sub(orbit.target).normalize();
 if(reset||prior.lengthSq()<.2){cam.zoom=1;}else view.copy(prior);
 const unit=view.normalize(),right=cam.up.clone().cross(unit).normalize(),up=unit.clone().cross(right).normalize();
 const hull=new THREE.Box3();
 const v=new THREE.Vector3();
 for(const m of root.children){
  const attr=m.geometry.getAttribute('position');
  for(let j=0;j<attr.count;j+=2){
   v.fromBufferAttribute(attr,j).add(m.position).sub(ctr);
   hull.expandByPoint(new THREE.Vector3(v.dot(right),v.dot(up),0));
  }
 }
 const dim=hull.getSize(new THREE.Vector3());
 scale=Math.max(plate?88:114,dim.x*1.135,dim.y*1.15);
 cam.position.copy(ctr).add(unit.multiplyScalar(475));
 orbit.target.copy(ctr);cam.lookAt(ctr);orbit.update();size();
}
async function refresh(reset=false){
 const rev=++serial;
 if(root.children.length)root.remove(...root.children);
 const stage=$('status');stage.textContent='';
 if(!fam()||state.view!=='plate'&&(!fam('arm')||!fam('tool'))){
  render();stage.textContent=tr('Choose a documented interface','请选有安装面依据的型号');return;
 }
 if(!renderer){
  if(fallback)URL.revokeObjectURL(fallback);
  fallback=URL.createObjectURL(new Blob([await blob(fam().key+'-face.svg')],{type:'image/svg+xml'}));
  $('viewport').innerHTML='<img src="'+fallback+'" alt="Gauge">';
  $('instructions').textContent=tr('No WebGL · Plate drawing','无 WebGL · 显示孔位图');return;
 }
 const plate=state.view==='plate',expand=state.view==='split';
 const keys=plate?[fam().key]:[fam('arm').key,'core',fam('tool').key,...(raised()?['R50']:[]),...(spacer()?['S63']:[])];
 try{
  const layers=await Promise.all(keys.map(meshLayer));
  if(rev!==serial)return;
  layers.forEach((entries,i)=>{
   for(const obj of entries){
    const g=obj.userData.g,sig=obj.userData.signal;
    if(plate&&g!=='master')continue;
    if(!state.signal&&sig)continue;
    const part=obj.clone();
    if(expand){
     let dz=0;
     if(i===0)dz=25;
     if(i===2)dz=g==='master'||obj.name.startsWith('M3_rear')||obj.name.startsWith('dex_')||obj.name.startsWith('agx_')?-48:-19;
     if(keys[i]==='R50')dz=41;
     if(keys[i]==='S63')dz=-62;
     part.position.z=dz;
    }
    root.add(part);
   }
  });
  frame(reset);$('viewport').dataset.ready=keys.join(',');
 }catch(e){stage.textContent=tr('Use a current browser with gzip decompression.','请使用支持 gzip 解压的新版浏览器。');console.error(e);}
}
function update(reset=false){topText();drawPicker();drawInspector();refresh(reset)}
function select(m){
 const s=m.side;state[s]=m;state.side=s;state.picks[s]=0;
 if(s==='arm')state.raised=false;
 if(!fam('arm')||!fam('tool'))state.view='plate';
 if($('chooser').open)$('chooser').close();
 update(true);
}
$('query').addEventListener('input',hits);
$('query').addEventListener('keydown',e=>{if(e.key==='Enter')$('results').querySelector('button')?.click()});
document.addEventListener('click',e=>{
 const b=e.target.closest('button');if(!b)return;
 const d=b.dataset;
 if(b.classList.contains('dismiss')){b.closest('dialog').close();return;}
 if(d.select){choose(d.select);return;}
 if(d.id){select(models.find(m=>m.id===d.id));return;}
 if(d.file){save(d.file).catch(e=>{$('status').textContent=String(e)});return;}
 if(b.id==='language'){state.zh=!state.zh;update();return;}
 if(b.id==='guide'){help();return;}
 if(b.id==='reset'){frame(true);return;}
 if(d.view!==undefined){state.view=['pair','split','plate'][+d.view];update(true);return;}
 if(d.side!==undefined){state.side=groups[+d.side];update(state.view==='plate');return;}
 for(const side of groups)if(d[side+'route']!==undefined){
  state.picks[side]=+d[side+'route'];state.side=side;
  if(side==='arm')state.raised=false;
  update(true);return;
 }
});
document.addEventListener('change',e=>{
 if(e.target.id==='signals'){state.signal=e.target.checked;refresh();}
 if(e.target.id==='rise'){state.raised=e.target.checked;state.side='arm';update(true);}
});
setup();update(true);

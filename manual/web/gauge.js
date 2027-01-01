// Both templates show the exposed device side of the printed plate with +Y up.
function gaugeSVG(a,t) {
  const parts=['<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">',
    '<rect width="210" height="297" fill="white"/><g fill="#123640" font-family="Arial, sans-serif" font-size="3.5">'];
  const line=(x,y,u,v,w=.18)=>parts.push(`<path d="M${x} ${y}L${u} ${v}" stroke="#345861" stroke-width="${w}"/>`);
  const text=(x,y,s,size=3.5)=>parts.push(`<text font-size="${size}" x="${x}" y="${y}">${s.replaceAll("&","&amp;").replaceAll("<","&lt;")}</text>`);
  const circle=(x,y,r,style="")=>parts.push(`<circle cx="${x}" cy="${y}" r="${r}" stroke="#123640" stroke-width=".22" fill="none" ${style}/>`);
  function mark(x,y,r) {
    circle(x,y,r);line(x-r-1,y,x+r+1,y,.12);line(x,y-1-r,x,y+r+1,.12);
  }
  text(14,16,"HandPack   /   S68     +     "+a.id+"   /   "+t.id,6);
  text(14,23,"Device faces   ·   A4 at 100%   ·   mm   ·   Check the scale before comparing hole centers.");
  for(const [p,cy,flip] of [[a,86,1],[t,203,-1]]){
    const cx=108;
    const [d,n]=p.pattern;
    const radial=p.mode==="radial"||p.mode==="cross";
    text(14,cy-51,p.id+"    /    "+document.getElementById(p.side).value,4.5);
    text(14,cy-27,p.side.toUpperCase()+" PLATE",3.6);
    text(14,cy-19,p.mode==="gauge"?"NO RETENTION":n+" × M"+p.m+(radial?" radial":""));
    text(14,cy-12,"Bore Ø"+p.bore);
    text(14,cy-5,flip===1?"View from +Z":"View from −Z");
    text(14,cy+2,flip===1?"+X right":"+X left");
    text(14,cy+9,"+Y up");
    text(158,cy-18,"Corner holes");
    text(158,cy-11,"68 × 68");
    text(158,cy+1,radial?"Spokes show":"Dashed rings");
    text(158,cy+8,radial?"radial axes":"PCD / pilot");
    if(radial)text(158,cy+15,p.drive?+Math.abs(p.drive.z-(p.spigot?.[1]||p.sleeve||0)).toFixed(2)+" from seat":"4.1 below lip");
    line(cx-46,cy,cx+46,cy,.1);line(cx,cy-46,cx,cy+46,.1);
    circle(cx,cy,p.bore/2);
    const dash='stroke-dasharray="1.4 1"';
    if(d)circle(cx,cy,d/2,dash);
    if(p.post){
      text(14,cy+21,"Guide Ø"+p.post.od);
      text(14,cy+28,p.post.depth+" projection");
      for(const [start,span] of p.post.arcs) {
        let last;
        for(let a=0;a<=72;a++) {
          const ang=(start+a*span/72)*Math.PI/180;
          const pt=[cx+flip*p.post.od/2*Math.cos(ang),cy-p.post.od/2*Math.sin(ang)];
          if(last)line(...last,...pt,.38);
          last=pt;
        }
      }
    }
    if(p.pads){
      text(14,cy+21,p.cage.inner_angles.length+" inner arcs");
      text(14,cy+28,"at 0.5 depth");
      for(const loop of p.pads) {
        const pts=loop.map(([x,y])=>[cx+flip*x,cy-y].join(",")).join(" ");
        parts.push('<polygon points="'+pts+'" fill="none" stroke="#087569" stroke-width=".17"/>');
      }
    }
    if(p.sections){
      text(14,cy+21,p.liners.angle===0?"Round end +X":"Round end +Y");
      text(14,cy+28,p.liners.reach+" rail depth");
      for(const loop of [...p.sections.pads,p.sections.window]){
        const pts=loop.map(([x,y])=>[cx+flip*x,cy-y].join(",")).join(" ");
        parts.push('<polygon points="'+pts+'" fill="none" stroke="#087569" stroke-width=".17"/>');
      }
    }
    if(p.scope)text(14,cy+22,"GAUGE ONLY",3.3);
    if(p.id==="A08")circle(cx,cy,31.5,dash);
    for(const key of ["boss","spigot"])if(p[key])circle(cx,cy,p[key][0]/2,dash);
    if(p.register){
      const reg=p.register, gap=reg.radial??.35;
      if(reg.inside)circle(cx,cy,reg.inside[0]/2-gap,dash);
      if(reg.outside)circle(cx,cy,reg.outside[0]/2+gap,dash);
    }
    for(const [x,y] of S68.ears)mark(cx+flip*x,cy-y,2.3);
    for(const [x,y] of p.points){
      if(radial)line(cx+flip*x,cy-y,cx+flip*x*1.5,cy-y*1.5,.6);
      else mark(cx+flip*x,cy-y,(p.m+.5)/2);
    }
    for(const [x,y,pin] of p.pins||[]){
      mark(cx+flip*x,cy-y,(pin+.5)/2);
      text(cx+flip*x+3,cy-y-3,"PIN",2.6);
    }
    if(p.stop){
      const [r,angle,diam]=p.stop,theta=angle*Math.PI/180;
      circle(cx+flip*r*Math.cos(theta),cy-r*Math.sin(theta),diam/2,dash);
    }
  }
  text(14,262,"Center checks only. Place the printed side against the device. Check depth separately.");
  text(14,279,"100 mm");
  line(56,277,156,277,.32);
  for(let x=56;x<=156;x+=10)line(x,275,x,279,.32);
  return parts.join("")+"</g></svg>";
}

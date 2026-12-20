"use strict";
const $ = id => document.getElementById(id);
const statusColors = {"Passable":"#39d674","Flooded":"#ff5d69","Temporarily Inaccessible":"#ffc04c"};
let network = {locations:[],roads:[],positions:{},pin_configured:false,min_pin_length:4};
let selectedRoute = [], highlighted = null, currentPage = "dashboard", routeRequest = 0;
const pages = {
  dashboard:["Dashboard","Overview of the road network, reported conditions and available routes."],
  route:["Find Available Route","Search the graph for a route using passable roads."],
  network:["Road Network","View the current network and the latest entered incident reports."],
  status:["Update Road Status","Record a reported road condition."],
  location:["Add Location","Register a new location and optionally place it on the map."],
  road:["Connect Locations","Connect two locations with a weighted road."],
  pin:["Authorization PIN","Manage local authorization for network editing."]
};
function e(tag, text, cls) { const node=document.createElement(tag); if(text!==undefined)node.textContent=text; if(cls)node.className=cls;return node; }
async function api(path,payload){
  const response=await fetch("/api/"+path,payload===undefined ? {} : {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
  const body=await response.json(); if(!response.ok && !body.message)throw Error("Request failed ("+response.status+")");return body;
}
function selectOptions(select, values, placeholder="Select location") {
  const old=select.value; select.replaceChildren(new Option(placeholder,""),...values.map(value=>new Option(value,value)));
  if(values.includes(old))select.value=old;
  else if(values.length)select.value=values[0];
}
function syncStatusB(){
  const a=$("status-a").value;
  selectOptions($("status-b"),network.roads.filter(r=>r.a===a||r.b===a).map(r=>r.a===a?r.b:r.a),"No connected location");
  const road=network.roads.find(r=>(r.a===a&&r.b===$("status-b").value)||(r.b===a&&r.a===$("status-b").value));
  if(road)$("status").value=road.status;
}
function syncNetwork(data,first=false){
  network={...network,...data,positions:Object.assign(Object.create(null),data.positions||{})};
  const count=network.roads.length;
  $("total-roads").textContent=count;
  $("total-locations").textContent=network.locations.length;
  for(const [key,stat] of [["passable","Passable"],["flooded","Flooded"],["blocked","Temporarily Inaccessible"]]){
    const n=network.roads.filter(r=>r.status===stat).length;
    $(key).textContent=n;$(key+"-percent").textContent=count?"("+((n/count)*100).toFixed(1)+"%)":"";
  }
  for(const id of ["start","end","road-a","road-b","status-a"])selectOptions($(id),network.locations);
  if(first){
    if(network.locations.includes("Intramuros"))$("start").value="Intramuros";
    if(network.locations.includes("Sample General Hospital"))$("end").value="Sample General Hospital";
    else if(network.locations.length>1)$("end").value=network.locations[1];
  }
  syncStatusB();
  $("old-pin-row").hidden=!network.pin_configured;
  $("old-pin").required=network.pin_configured;
  $("pin-intro").textContent=network.pin_configured?"Change the authorization PIN. Enter the current PIN first.":"Set up authorization for editing. Choose a PIN of at least four characters.";
  $("pin-state").textContent=network.pin_configured?"● Authorization PIN configured":"○ Set a PIN to unlock editing";
  $("map-empty").hidden=Object.keys(network.positions).length>0;
  const unmapped=network.locations.filter(n=>!network.positions[n]);
  $("unmapped").hidden=!unmapped.length;
  $("unmapped").textContent=unmapped.length?unmapped.length+" location(s) have no coordinates and are not drawn on the map. They remain available in the road network and routing algorithm.":"";
  renderRoads(); draw();
}
function renderRoads(){
  const query=$("road-search").value.toLowerCase().trim(), filter=$("road-filter").value;
  const roads=network.roads.filter(r=>(!filter||r.status===filter)&&(!query||(r.a+" "+r.b).toLowerCase().includes(query)));
  const list=$("road-list"); list.replaceChildren();
  if(!roads.length){list.append(e("p","No matching road connections.","intro"));return;}
  for(const r of roads){
    const item=e("button",undefined,"road-item");item.type="button";item.style.textAlign="left";
    item.append(e("strong",r.a+" ↔ "+r.b));
    const status=e("div",r.status+" · "+Number(r.distance).toFixed(2)+" km","road-status");status.style.color=statusColors[r.status]||"#d6e6ef";
    item.append(status,e("small","Report: "+(r.report_time||"No report")));
    item.addEventListener("click",()=>{highlighted=r;showPopup(r.a+" ↔ "+r.b+" · "+r.status+" · "+Number(r.distance).toFixed(2)+" km");draw();});list.append(item);
  }
}
function nav(page){
  currentPage=page;
  for(const n of document.querySelectorAll(".nav")){n.classList.toggle("selected",n.dataset.page===page);if(n.dataset.page===page)n.setAttribute("aria-current","page");else n.removeAttribute("aria-current");}
  $("page-title").textContent=pages[page][0];$("page-description").textContent=pages[page][1];
  const target=page==="dashboard"?"route":page;
  for(const v of document.querySelectorAll(".tool-view"))v.hidden=v.dataset.view!==target;
  picking=false;canvas.classList.remove("picking");$("map-help").hidden=true;
  if(page!=="network"){highlighted=null;draw();}
}
function clearRoute(message="Route cleared. Select locations and calculate a new route."){
  routeRequest++;selectedRoute=[];$("route-result").className="route-result";$("route-result").replaceChildren(e("h3","Plan a route"),e("p",message));draw();
}
async function calculateRoute(){
  const start=$("start").value,end=$("end").value, request=++routeRequest;
  if(!start||!end){clearRoute("Add at least two locations first.");return;}
  const out=$("route-result"), button=$("route-form").querySelector("button[type=submit]");
  button.disabled=true;out.className="route-result";out.replaceChildren(e("h3","Calculating…"));
  selectedRoute=[];draw();
  try{
    const r=await api("route",{start,end});
    if(request!==routeRequest)return;
    if(!r.ok){out.className="route-result failed";out.replaceChildren(e("h3",r.kind==="SAME"?"Already at destination":"No route available"),e("p",r.message));return;}
    selectedRoute=r.path;
    out.className="route-result found";out.replaceChildren(e("h3","✓ Route Found"),e("p",r.path.join(" → ")));
    const metrics=e("div",undefined,"metrics"); for(const pair of [["Total Distance",Number(r.total_km).toFixed(2)+" km"],["Road Segments",r.segments.length]]){
      const col=e("div");col.append(e("small",pair[0]),e("strong",pair[1]));metrics.append(col);
    }
    out.append(metrics);
    const details=e("details",undefined,"segment-details");details.append(e("summary","View road segments & report times"));
    const list=e("ol");
    for(const seg of r.segments)list.append(e("li",seg.a+" → "+seg.b+" · "+Number(seg.distance).toFixed(2)+" km · "+seg.report_time));
    details.append(list);out.append(details);
    if(r.path.some(name=>!network.positions[name]))out.append(e("p","Some route locations have no map coordinates."));
    draw();
  }catch(err){if(request===routeRequest){out.className="route-result failed";out.replaceChildren(e("h3","Could not calculate route"),e("p",err.message));}}
  finally{button.disabled=false;}
}
for(const n of document.querySelectorAll(".nav"))n.addEventListener("click",()=>nav(n.dataset.page));
$("status-a").addEventListener("change",syncStatusB);
$("status-b").addEventListener("change",()=>{const r=network.roads.find(r=>(r.a===$("status-a").value&&r.b===$("status-b").value)||(r.b===$("status-a").value&&r.a===$("status-b").value));if(r)$("status").value=r.status;});
$("road-search").addEventListener("input",renderRoads);$("road-filter").addEventListener("change",renderRoads);
$("route-form").addEventListener("submit",ev=>{ev.preventDefault();calculateRoute();});
for(const id of ["start","end"])$(id).addEventListener("change",()=>clearRoute());
for(const form of document.querySelectorAll(".mutation"))form.addEventListener("submit",async ev=>{
  ev.preventDefault();const kind=form.dataset.view,payload=Object.fromEntries(new FormData(form));
  const feedback=form.querySelector(".feedback"),submit=form.querySelector("button[type=submit]");
  const notify=(msg,ok)=>{feedback.textContent=msg;feedback.className="feedback "+(ok?"good":"bad");};
  if(kind==="pin"&&payload.new_pin!==payload.confirm_pin){notify("The new PINs do not match.",false);return;}
  delete payload.confirm_pin;submit.disabled=true;notify("Saving…",true);
  try{
    const result=await api(kind==="pin"?"set-pin":kind,payload);notify(result.message,result.ok);
    if(result.ok){
      for(const input of form.querySelectorAll("input"))input.value="";
      syncNetwork(result.network||await api("network"));
      if(kind!=="pin")clearRoute("Network updated. Calculate a new route using the current conditions.");
      if(kind==="location"){picking=false;$("map-help").hidden=true;canvas.classList.remove("picking");}
    }
  }catch(err){notify(err.message,false);}finally{submit.disabled=false;}
});

// Request visible OpenStreetMap tiles in Web Mercator.
const tileURL="https://tile.openstreetmap.org/";
const canvas=$("map"),ctx=canvas.getContext("2d");
const initial={lat:14.5875,lon:120.985,zoom:14};
let map={...initial},width=0,height=0,dpr=1,picking=false,drag=null,tileCache=new Map(),frame=null;
const tileSize=256;
const clamp=(n,a,b)=>Math.max(a,Math.min(b,n));
function world(lat,lon,z){
  const size=tileSize*2**z,phi=clamp(lat,-85,85)*Math.PI/180;
  return [(lon+180)/360*size,(1-Math.log(Math.tan(phi)+1/Math.cos(phi))/Math.PI)/2*size];
}
function inverse(x,y,z){
  const size=tileSize*2**z;
  return [Math.atan(Math.sinh(Math.PI*(1-2*y/size)))*180/Math.PI,x/size*360-180];
}
function screen(lat,lon){
  const [x,y]=world(lat,lon,map.zoom),[cx,cy]=world(map.lat,map.lon,map.zoom);return [x-cx+width/2,y-cy+height/2];
}
function screenCoord(x,y){
  const [cx,cy]=world(map.lat,map.lon,map.zoom);return inverse(cx+x-width/2,cy+y-height/2,map.zoom);
}
function resize(){
  const rect=canvas.getBoundingClientRect();width=rect.width;height=rect.height;dpr=Math.min(window.devicePixelRatio||1,2);
  if(!canvas.dataset.sized){map.zoom=initial.zoom=width<420||height<535?13:14;canvas.dataset.sized="yes";}
  canvas.width=Math.round(width*dpr);canvas.height=Math.round(height*dpr);draw();
}
function schedule(){if(frame===null)frame=requestAnimationFrame(()=>{frame=null;draw();});}
function streetTiles(){
  ctx.fillStyle="#243f56";ctx.fillRect(0,0,width,height);
  const z=map.zoom,[cx,cy]=world(map.lat,map.lon,z),left=cx-width/2,top=cy-height/2;
  const startX=Math.floor(left/256),endX=Math.ceil((left+width)/256),startY=Math.floor(top/256),endY=Math.ceil((top+height)/256),max=2**z;
  let ready=0,failed=0,total=0;
  for(let y=startY;y<endY;y++)for(let x=startX;x<endX;x++){
    if(y<0||y>=max)continue;
    total++;
    const key=tileURL+z+"/"+((x%max+max)%max)+"/"+y+".png";
    let entry=tileCache.get(key);
    if(!entry){
      const img=new Image();
      entry={image:img,ready:false,failed:false};tileCache.set(key,entry);
      img.onload=()=>{entry.ready=true;entry.failed=false;schedule();};
      img.onerror=()=>{entry.failed=true;schedule();};
      img.src=key;
    }
    if(entry.ready){ctx.drawImage(entry.image,Math.round(x*256-left),Math.round(y*256-top),256,256);ready++;}
    if(entry.failed)failed++;
  }
  const mode=failed?"Street tiles unavailable":ready===total?"Manila · Street":"Loading streets…";
  if($("map-mode").textContent!==mode)$("map-mode").textContent=mode;
  $("retry").hidden=!failed;
  if(tileCache.size>180){for(const [k,v] of tileCache){if(v.ready||v.failed)tileCache.delete(k);if(tileCache.size<=120)break;}}
}
function drawLine(a,b,color,w,chosen=false){
  const pa=network.positions[a],pb=network.positions[b];if(!pa||!pb)return;
  const [x,y]=screen(...pa),[x2,y2]=screen(...pb);ctx.lineCap="round";ctx.lineJoin="round";
  ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(x2,y2);ctx.strokeStyle=chosen?"#0b469b":"#081725cc";ctx.lineWidth=w+4;ctx.stroke();
  ctx.strokeStyle=color;ctx.lineWidth=w;ctx.stroke();
  if(chosen){ctx.strokeStyle="#c6efff";ctx.lineWidth=2;ctx.stroke();}
}
function showPoint(name,chosen=false){
  const pos=network.positions[name];if(!pos)return;
  const [x,y]=screen(...pos);if(x<-20||x>width+20||y<-20||y>height+20)return;
  ctx.beginPath();ctx.arc(x,y,chosen?7:4.3,0,Math.PI*2);ctx.fillStyle=chosen?"#f0fcff":"#a7d9ff";ctx.strokeStyle=chosen?"#188cfd":"#0c2d43";ctx.lineWidth=chosen?3.5:2;ctx.fill();ctx.stroke();
  if(!chosen && map.zoom<15) return;
  if(!chosen && map.zoom===14 && !["Intramuros","Ermita","Malate","Sample General Hospital","Barangay Hall","Sampaloc","Binondo","Evacuation Center"].includes(name))return;
  ctx.font=(chosen?"600 ":"500 ")+(chosen?12:10)+"px Segoe UI,sans-serif";const tw=ctx.measureText(name).width;
  const side = x > width*.60 ? x-tw-16 : x+11;
  const xx=clamp(side,5,Math.max(5,width-tw-16)), yy=clamp(y+(name==="Malate"?17:-12),15,height-28);
  if(chosen){ctx.fillStyle="#113456ed";ctx.strokeStyle="#80cfff";ctx.lineWidth=1;ctx.beginPath();ctx.roundRect(xx-4,yy-9,tw+10,20,5);ctx.fill();ctx.stroke();}
  else{ctx.lineWidth=3;ctx.strokeStyle="#101a28";ctx.textAlign="left";ctx.textBaseline="middle";ctx.strokeText(name,xx,yy);}
  ctx.fillStyle="#f2f7ff";ctx.textAlign="left";ctx.textBaseline="middle";ctx.fillText(name,xx,yy);
}
function scale(){
  const metersPerPixel=156543.03392*Math.cos(map.lat*Math.PI/180)/2**map.zoom;
  const maxMeters=105*metersPerPixel;const m=[50,100,200,500,1000,2000,5000,10000,20000,50000].filter(n=>n<=maxMeters).pop()||25;
  const len=m/metersPerPixel,x=18,y=height-40;
  ctx.fillStyle="#071c32cc";ctx.fillRect(x-6,y-24,len+12,31);ctx.strokeStyle="#d7edf9";ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(x,y-5);ctx.lineTo(x,y);ctx.lineTo(x+len,y);ctx.lineTo(x+len,y-5);ctx.stroke();
  ctx.fillStyle="#e1f3ff";ctx.font="11px Segoe UI";ctx.textAlign="left";ctx.fillText(m>=1000?m/1000+" km":m+" m",x,y-12);
}
function draw(){
  if(!width||!height)return;ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,width,height);streetTiles();
  for(const road of network.roads)drawLine(road.a,road.b,statusColors[road.status]||"#8895a3",3.5);
  if(highlighted)drawLine(highlighted.a,highlighted.b,"#e1fcff",6);
  for(let i=1;i<selectedRoute.length;i++)drawLine(selectedRoute[i-1],selectedRoute[i],"#269aff",8,true);
  for(const name of Object.keys(network.positions))if(!selectedRoute.includes(name))showPoint(name);
  for(const name of selectedRoute)showPoint(name,true);
  scale();
}
function setZoom(delta){
  map.zoom=clamp(map.zoom+delta,11,18);draw();
}
function showPopup(value){const pop=$("map-popup");pop.hidden=false;pop.textContent=value;}
$("zoom-in").addEventListener("click",()=>setZoom(1));$("zoom-out").addEventListener("click",()=>setZoom(-1));
$("reset-map").addEventListener("click",()=>{map={...initial};$("map-popup").hidden=true;draw();});
$("retry").addEventListener("click",()=>{
  for(const [key,item] of tileCache)if(item.failed)tileCache.delete(key);
  draw();
});
canvas.addEventListener("wheel",ev=>{
  ev.preventDefault();
  if(!ev.deltaY)return;
  const z=clamp(map.zoom-Math.sign(ev.deltaY),11,18);
  if(z===map.zoom)return;
  const focus=screenCoord(ev.offsetX,ev.offsetY);
  const [x,y]=world(...focus,z);
  map.zoom=z;
  [map.lat,map.lon]=inverse(x-ev.offsetX+width/2,y-ev.offsetY+height/2,z);
  schedule();
},{passive:false});

$("pick-map").addEventListener("click",()=>{picking=!picking;canvas.classList.toggle("picking",picking);$("map-help").hidden=!picking;$("map-help").textContent="Click or tap a map point to fill coordinates.";});
canvas.addEventListener("pointerdown",ev=>{
  if(ev.button!==0)return;
  drag={x:ev.offsetX,y:ev.offsetY,clientX:ev.clientX,clientY:ev.clientY,moved:false};canvas.setPointerCapture(ev.pointerId);
});
canvas.addEventListener("pointermove",ev=>{
  if(!drag||picking)return;
  const dx=ev.clientX-drag.clientX,dy=ev.clientY-drag.clientY;
  if(Math.abs(ev.offsetX-drag.x)+Math.abs(ev.offsetY-drag.y)>4)drag.moved=true;
  if(!drag.moved)return;
  const [cx,cy]=world(map.lat,map.lon,map.zoom);[map.lat,map.lon]=inverse(cx-dx,cy-dy,map.zoom);
  map.lat=clamp(map.lat,-85,85);map.lon=clamp(map.lon,-180,180);drag.clientX=ev.clientX;drag.clientY=ev.clientY;
  canvas.classList.add("dragging");schedule();
});
canvas.addEventListener("pointerup",ev=>{
  if(!drag)return;canvas.classList.remove("dragging");
  if(picking){
    const [lat,lon]=screenCoord(ev.offsetX,ev.offsetY);$("lat").value=lat.toFixed(6);$("lon").value=lon.toFixed(6);picking=false;canvas.classList.remove("picking");$("map-help").textContent="Coordinates selected: "+lat.toFixed(5)+", "+lon.toFixed(5);drag=null;return;
  }
  if(!drag.moved){
    const nearest=Object.entries(network.positions).map(([n,p])=>{const [x,y]=screen(...p);return [n,Math.hypot(x-ev.offsetX,y-ev.offsetY),p];}).sort((a,b)=>a[1]-b[1])[0];
    if(nearest&&nearest[1]<14){showPopup(nearest[0]+" · "+network.roads.filter(r=>r.a===nearest[0]||r.b===nearest[0]).length+" connected roads");}
    else $("map-popup").hidden=true;
  }
  drag=null;
});
canvas.addEventListener("pointercancel",()=>{drag=null;canvas.classList.remove("dragging");});
canvas.addEventListener("keydown",ev=>{if(ev.key==="+"||ev.key==="="){setZoom(1);ev.preventDefault();}else if(ev.key==="-"){setZoom(-1);ev.preventDefault();}else if(["ArrowUp","ArrowDown","ArrowLeft","ArrowRight"].includes(ev.key)){const [x,y]=world(map.lat,map.lon,map.zoom);[map.lat,map.lon]=inverse(x+({"ArrowLeft":-80,"ArrowRight":80}[ev.key]||0),y+({"ArrowUp":-80,"ArrowDown":80}[ev.key]||0),map.zoom);draw();ev.preventDefault();}});
new ResizeObserver(resize).observe(canvas);
async function start(){
  try{syncNetwork(await api("network"),true);if(network.locations.length>1)await calculateRoute();}
  catch(err){$("global-error").hidden=false;$("global-error").textContent="Could not load the network: "+err.message+". Start the Python web server and reload this page.";}
}
start();

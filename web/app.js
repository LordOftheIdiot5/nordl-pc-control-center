'use strict';
const $=id=>document.getElementById(id), gib=n=>Number.isFinite(n)?(n/1073741824).toFixed(1)+' GiB':'Unavailable';
const element=(tag,text,cls)=>{const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e};
let data=null,busy=false;
async function api(path){const r=await fetch(path,{cache:'no-store'});if(!r.ok)throw Error('Local provider unavailable ('+r.status+')');return r.json()}
function bar(id,pct){const e=$(id);e.value=Number.isFinite(pct)?pct:0;e.classList.toggle('pressure',pct>=85)}
function render(d){data=d;const s=d.sample,i=d.inventory;$('status').textContent='Measured '+new Date(s.timestamp).toLocaleString()+' · local collector';$('cpu').textContent=s.cpuPercent.toFixed(1)+'%';$('ram').textContent=s.ramPercent.toFixed(1)+'%';bar('cpuBar',s.cpuPercent);bar('ramBar',s.ramPercent);$('cores').textContent=(i.logicalCores??'Unknown')+' logical cores';$('ramFree').textContent=gib(s.memoryAvailable)+' available of '+gib(s.memoryTotal);$('os').textContent=i.os;$('arch').textContent=i.architecture+' · '+i.release;$('count').textContent=d.observedMinutes;$('version').textContent='v'+d.version+' preview';
 const e=$('disks');e.replaceChildren();for(const x of i.disks){const card=element('div',undefined,'disk'),head=element('div',undefined,'diskhead'),p=element('progress');head.append(element('span',x.mount+' · '+x.filesystem),element('b',gib(x.free)+' free'));p.max=100;p.value=x.usedPercent;p.classList.toggle('pressure',x.usedPercent>=80);card.append(head,p,element('small',gib(x.total)+' total · '+x.usedPercent.toFixed(1)+'% used'));e.append(card)}if(!i.disks.length)e.append(element('p','No supported local filesystem detected.','muted'));
 const adv=$('advice');adv.replaceChildren();for(const x of d.advice){const c=element('article',undefined,'recommendation');c.append(element('span',x.level==='unknown'?'Insufficient data':x.level,'priority '+x.level),element('h3',x.part+' · '+x.title),element('p',x.evidence),element('p',x.action,'muted'));adv.append(c)}draw();
}
function draw(){const canvas=$('chart'),rect=canvas.getBoundingClientRect(),scale=Math.min(2,window.devicePixelRatio||1);canvas.width=Math.max(1,Math.round(rect.width*scale));canvas.height=Math.max(1,Math.round(rect.height*scale));const c=canvas.getContext('2d');c.scale(scale,scale);const w=rect.width,h=rect.height,l=43,r=12,t=10,b=27;
 const end=Math.floor(Date.now()/1000),span=Number($('range').value),start=end-span,points=(data?.history||[]).filter(p=>p.epoch>=start&&p.epoch<=end);const X=x=>l+(x-start)/span*(w-l-r),Y=y=>t+(100-y)/100*(h-t-b);c.font='11px system-ui';c.fillStyle='#9bb0c2';
 for(let y=0;y<=100;y+=25){c.strokeStyle='#293e50';c.beginPath();c.moveTo(l,Y(y));c.lineTo(w-r,Y(y));c.stroke();c.fillText(y+'%',3,Y(y)+4)}
 for(let f=0;f<=1;f+=.25){const x=X(start+span*f);c.fillText(new Date((start+span*f)*1000).toLocaleTimeString([],{hour:'2-digit',minute:'2-digit'}),Math.min(w-41,x),h-5)}
 for(const [key,color] of [['cpuPercent','#55d2b1'],['ramPercent','#75b6fa']]){let prev=null;c.strokeStyle=color;c.fillStyle=color;c.lineWidth=1.8;for(const p of points){const v=p[key];if(!Number.isFinite(v)){prev=null;continue}if(prev&&p.epoch-prev.epoch<=30){c.beginPath();c.moveTo(X(prev.epoch),Y(prev[key]));c.lineTo(X(p.epoch),Y(v));c.stroke()}c.beginPath();c.arc(X(p.epoch),Y(v),2,0,2*Math.PI);c.fill();prev=p}}
 $('chartNote').textContent=points.length+' measured samples · gaps are not interpolated';
}
async function refresh(){if(busy)return;busy=true;$('refresh').disabled=true;$('analyze').disabled=true;try{render(await api('/api/overview'))}catch(e){$('status').textContent=e.message+' · previous data may be stale'}finally{busy=false;$('refresh').disabled=false;$('analyze').disabled=false}}
async function sample(button,path,renderFn){const b=$(button);if(b.disabled||busy)return;b.disabled=true;try{renderFn(await api(path))}catch(e){const target=path.endsWith('processes')?$('processes'):$('sensors');target.replaceChildren();if(path.endsWith('processes')){const tr=element('tr'),td=element('td',e.message);td.colSpan=3;tr.append(td);target.append(tr)}else target.append(element('p',e.message))}finally{b.disabled=false}}
$('refresh').onclick=refresh;$('analyze').onclick=refresh;$('range').onchange=draw;
$('processRead').onclick=()=>sample('processRead','/api/processes',d=>{const e=$('processes');e.replaceChildren();$('processStatus').textContent=(d.partial?'Partial sample — not whole-system ranking':'Sample complete')+' · '+d.examined+' processes examined · '+new Date(d.timestamp).toLocaleString();for(const p of d.groups){const tr=element('tr');tr.append(element('td',p.name),element('td',String(p.count)),element('td',gib(p.rssBytes)));e.append(tr)}if(!d.groups.length){const tr=element('tr'),td=element('td','No readable groups');td.colSpan=3;tr.append(td);e.append(tr)}});
$('sensorRead').onclick=()=>sample('sensorRead','/api/sensors',d=>{const e=$('sensors');e.replaceChildren();if(!d.channels.length)e.append(element('p','No temperature provider available.','muted'));for(const s of d.channels){const row=element('div',undefined,'diskhead');row.append(element('span',s.channel),element('b',s.celsius.toFixed(1)+' °C'));e.append(row)}});
window.addEventListener('resize',draw);setInterval(()=>{if($('auto').checked&&!document.hidden)refresh()},5000);document.addEventListener('visibilitychange',()=>{if(!document.hidden&&$('auto').checked)refresh()});refresh();
const metric=(v,unit)=>Number.isFinite(v)?v.toFixed(1)+' '+unit:'Unavailable';
async function hardwareSample(button,path,target,gpu){const b=$(button),e=$(target);b.disabled=true;e.textContent='Reading local provider…';try{const d=await api(path);e.replaceChildren();if(!d.devices.length)e.append(element('p','No supported provider readings available.'));for(const x of d.devices){if(gpu){trendPoint(x.id+' utilization (%)',x.utilization,d.timestamp);trendPoint(x.id+' VRAM (GiB)',Number.isFinite(x.vramUsed)?x.vramUsed/1073741824:null,d.timestamp);trendPoint(x.id+' temperature (°C)',x.temperature,d.timestamp)}else{trendPoint(x.name+' disk temperature (°C)',x.temperature,d.timestamp)}const c=element('article',undefined,'recommendation');c.append(element('h3',x.name),element('p',gpu?(x.utilizationKind||'Utilization')+': '+metric(x.utilization,'%')+' · Dedicated memory: '+gib(x.vramUsed)+' / '+gib(x.vramTotal):'Health: '+(x.health||'Unavailable')+' · Wear: '+metric(x.wear,'%')),element('p','Temperature: '+metric(x.temperature,'°C')+' · '+x.source,'muted'));e.append(c)}e.append(element('p',d.note+' · '+new Date(d.timestamp).toLocaleString(),'muted'))}catch(err){e.textContent=err.message}finally{b.disabled=false}}
$('gpuRead').onclick=()=>hardwareSample('gpuRead','/api/gpu','gpuData',true);
$('storageRead').onclick=()=>hardwareSample('storageRead','/api/storage-health','storageData',false);

const trends=new Map();let trendBusy=false;
function trendPoint(key,value,stamp){
 if(!Number.isFinite(value)||!Number.isFinite(Date.parse(stamp)))return;
 let list=trends.get(key);
 if(!list){if(trends.size>=96)return;list=[];trends.set(key,list);$('hardwareMetric').append(new Option(key,key))}
 const time=Date.parse(stamp);if(list.length&&list[list.length-1].time>=time)return;
 list.push({time,value});if(list.length>240)list.shift();drawHardware();
}
function drawHardware(){
 const canvas=$('hardwareChart'),rect=canvas.getBoundingClientRect(),scale=Math.min(2,window.devicePixelRatio||1);canvas.width=Math.max(1,Math.round(rect.width*scale));canvas.height=Math.max(1,Math.round(rect.height*scale));const c=canvas.getContext('2d');c.scale(scale,scale);
 const points=trends.get($('hardwareMetric').value)||[],w=rect.width,h=rect.height;const l=54,r=12,t=14,b=24;
 if(!points.length){$('hardwareTrendStatus').textContent='No measured points for this channel.';return}
 const max=Math.max(1,...points.map(p=>p.value)),min=Math.min(0,...points.map(p=>p.value)),start=points[0].time,end=Math.max(start+15000,points.at(-1).time);
 const X=p=>l+(p.time-start)/(end-start)*(w-l-r),Y=p=>t+(max-p.value)/(max-min)*(h-t-b);
 c.font='11px system-ui';c.fillStyle='#9bb0c2';for(let i=0;i<=4;i++){const v=min+(max-min)*i/4,y=Y({value:v});c.strokeStyle='#293e50';c.beginPath();c.moveTo(l,y);c.lineTo(w-r,y);c.stroke();c.fillText(v.toFixed(1),2,y+4)}
 c.strokeStyle='#55d2b1';c.fillStyle='#55d2b1';let last=null;for(const p of points){if(last&&p.time-last.time<=45000){c.beginPath();c.moveTo(X(last),Y(last));c.lineTo(X(p),Y(p));c.stroke()}c.beginPath();c.arc(X(p),Y(p),2,0,Math.PI*2);c.fill();last=p}
 $('hardwareTrendStatus').textContent=points.length+' measured points · latest '+points.at(-1).value.toFixed(2)+' · '+new Date(points.at(-1).time).toLocaleTimeString()+' · gaps not interpolated';
}
$('hardwareMetric').onchange=drawHardware;window.addEventListener('resize',drawHardware);
async function liveHardware(){if(trendBusy||document.hidden||!$('hardwareAuto').checked)return;trendBusy=true;try{
 const d=await api('/api/gpu');for(const x of d.devices){trendPoint(x.id+' utilization (%)',x.utilization,d.timestamp);trendPoint(x.id+' VRAM (GiB)',Number.isFinite(x.vramUsed)?x.vramUsed/1073741824:null,d.timestamp);trendPoint(x.id+' temperature (°C)',x.temperature,d.timestamp)}
 const io=await api('/api/disk-rates');trendPoint('Disk read (MiB/s)',Number.isFinite(io.read)?io.read/1048576:null,io.timestamp);trendPoint('Disk write (MiB/s)',Number.isFinite(io.write)?io.write/1048576:null,io.timestamp);
 }catch(e){$('hardwareTrendStatus').textContent=e.message}finally{trendBusy=false}}
$('hardwareAuto').onchange=liveHardware;setInterval(liveHardware,15000);
let csvSelection=0,followHandle=null,lastFileVersion=null,lastRowSignature=null,followBusy=false;
async function readLog(file,id){const e=$('hwinfoData');try{
 const version=file.size+':'+file.lastModified;if(version===lastFileVersion)return;
 // Bound both memory and I/O; a long-running log needs only header and tail.
 let raw;if(file.size<=8*1024*1024)raw=await file.text();else{
 const head=await file.slice(0,65536).text(),tail=await file.slice(-524288).text(),nl=head.indexOf('\n'),first=tail.indexOf('\n');
 if(nl<0||first<0)throw Error('CSV header or tail exceeds read budget.');
 raw=head.slice(0,nl+1)+tail.slice(first+1);
 }
 const d=parseHwinfo(raw);if(id!==csvSelection)return;lastFileVersion=version;const signature=JSON.stringify(d);if(signature===lastRowSignature)return;lastRowSignature=signature;
 e.replaceChildren(element('p',d.items.length+' numeric channels · log timestamp: '+d.sourceTime,'muted'));
 for(const x of d.items){const r=element('div',undefined,'diskhead');r.append(element('span',x.label),element('b',String(x.value)));e.append(r);if(/\[(?:°C|W|RPM|%)\]/i.test(x.label))trendPoint('HWiNFO '+x.label,x.value,new Date().toISOString())}
 }catch(err){if(id===csvSelection)e.textContent=err.message}}
$('hwinfoFile').onchange=()=>{followHandle=null;lastFileVersion=null;lastRowSignature=null;const id=++csvSelection,file=$('hwinfoFile').files[0];if(file)readLog(file,id)};
$('hwinfoFollow').onclick=async()=>{if(!window.showOpenFilePicker){$('hwinfoData').textContent='Live following unavailable in this browser. Use file selection.';return}
 try{const [handle]=await window.showOpenFilePicker({multiple:false,types:[{description:'Sensor CSV',accept:{'text/csv':['.csv']}}]});followHandle=handle;lastFileVersion=null;lastRowSignature=null;++csvSelection;await followLog()}catch(e){if(e.name!=='AbortError')$('hwinfoData').textContent='Could not open log: '+e.message}};
async function followLog(){if(!followHandle||document.hidden||followBusy)return;followBusy=true;let id=csvSelection;try{const f=await followHandle.getFile();if(id===csvSelection)await readLog(f,id)}catch(e){if(id===csvSelection)$('hwinfoData').textContent='Follow unavailable; reselect log.'}finally{followBusy=false}}
setInterval(followLog,5000);
$('hwinfoClear').onclick=()=>{csvSelection++;followHandle=null;lastFileVersion=null;lastRowSignature=null;$('hwinfoFile').value='';$('hwinfoData').textContent='No log selected.'};

'use strict';
// Browser-only file parsing; no network requests or file paths are used.
function parseHwinfo(text) {
 const first=text.split(/\r?\n/,1)[0];
 const count=(delimiter)=>{let q=false,n=0;for(const ch of first){if(ch==='"')q=!q;else if(!q&&ch===delimiter)n++}return n};
 const sep=count(';')>count(',')?';':',';
 let rows=[],row=[],field='',quoted=false;
 for(let i=0;i<text.length;i++){const ch=text[i];if(ch==='"'){if(quoted&&text[i+1]==='"'){field+='"';i++}else quoted=!quoted}
 else if(!quoted&&ch===sep){row.push(field);field=''}
 else if(!quoted&&ch==='\n'){row.push(field.replace(/\r$/,''));rows.push(row);row=[];field=''}
 else field+=ch}
 // Discard last non-newline-terminated row: the logger may still be writing.
 const header=rows.shift()||[];const last=rows.reverse().find(r=>r.length===header.length);
 if(!last||header.length<3)throw Error('No complete CSV measurement found.');
 const seen=new Map(),items=[];
 for(let i=0;i<header.length;i++){const key=header[i].replace(/^\ufeff/,'').trim();if(!/\[(?:°C|C|RPM|W|MHz|%|MB|MiB|GB|GiB)\]/i.test(key))continue;
 const n=(seen.get(key)||0)+1;seen.set(key,n);const raw=last[i].trim();if(!/^-?\d+(?:[.,]\d+)?$/.test(raw))continue;
 const value=Number(raw.replace(',','.'));if(Number.isFinite(value))items.push({label:key+(n>1?' #'+n:''),value});}
 return {items:items.slice(0,256),sourceTime:last.slice(0,2).join(' ')}
}
if(typeof module!=='undefined')module.exports={parseHwinfo};

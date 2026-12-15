const assert=require('node:assert/strict');
const {parseHwinfo}=require('../web/hwinfo.js');
let d=parseHwinfo('Date;Time;CPU [°C];GPU [°C];GPU [°C];CPU [RPM]\n2026-01-01;12:00;51,5;30;40;0\n2026-01-01;12:01;99');
assert.equal(d.items[0].value,51.5);assert.equal(d.items[2].label,'GPU [°C] #2');assert.equal(d.items[3].value,0);
d=parseHwinfo('Date,Time,"CPU, Package [W]"\n1,2,42\n');assert.equal(d.items[0].value,42);
assert.throws(()=>parseHwinfo('Date,Time,x\nincomplete'));console.log('HWiNFO parser checks passed');

// GH_IO binary archive reader/writer. Opaque payloads are preserved byte-for-byte.
// This does not instantiate Grasshopper components or test Rhino compatibility.
'use strict';
const zlib = require('node:zlib');
const SIZES = {1:1,2:1,3:4,4:8,5:4,6:8,7:16,8:8,9:16,30:8,31:8,
 32:8,33:8,34:16,35:16,36:4,50:16,51:24,52:32,60:16,61:32,70:48,71:48,72:72,80:12};
function integer(n) {const b=Buffer.alloc(4);b.writeInt32LE(n);return b;}
function string(s) {const b=Buffer.from(s,'utf8'),h=[];let n=b.length;do {h.push((n&127)|(n>127?128:0));n=Math.floor(n/128);} while(n);return Buffer.concat([Buffer.from(h),b]);}
function guid(b) {const h=b.toString('hex');return `${h.slice(6,8)}${h.slice(4,6)}${h.slice(2,4)}${h.slice(0,2)}-${h.slice(10,12)}${h.slice(8,10)}-${h.slice(14,16)}${h.slice(12,14)}-${h.slice(16,20)}-${h.slice(20)}`;}
function guidBytes(s) {const b=Buffer.from(s.replaceAll('-',''),'hex');if(b.length!==16)throw Error('Invalid GUID');return Buffer.from([b[3],b[2],b[1],b[0],b[5],b[4],b[7],b[6],...b.subarray(8)]);}
function decode(input) {
 const b=zlib.inflateRawSync(input);let p=0;
 function int(){if(p+4>b.length)throw Error('Truncated integer');const n=b.readInt32LE(p);p+=4;return n;}
 function str(){let n=0,s=0,t;do{if(p>=b.length||s>28)throw Error('Invalid string');t=b[p++];n+=(t&127)*2**s;s+=7;}while(t&128);if(p+n>b.length)throw Error('Truncated string');const v=b.subarray(p,p+n).toString('utf8');p+=n;return v;}
 function chunk(){const name=str(),index=int(),ni=int(),nc=int();if(ni<0||ni>100000||nc<0||nc>100000)throw Error('Invalid chunk counts');const items=[],chunks=[];
  for(let j=0;j<ni;j++){const name=str(),index=int(),type=int(),start=p;let value;
   if(type===10)value=str();
   else if([20,21,37].includes(type)){const n=int();if(n<0)throw Error('Negative array length');p+=n*(type===21?8:1);value=b.subarray(start+4,p);}
   else if(SIZES[type]){p+=SIZES[type];const d=b.subarray(start,p);value=type===9?guid(d):type===3?d.readInt32LE():type===6?d.readDoubleLE():type===1?!!d[0]:d;}
   else throw Error('Unknown GH_IO type '+type);
   if(p>b.length)throw Error('Truncated payload');items.push({name,index,type,value,raw:b.subarray(start,p)});
  }
  for(let j=0;j<nc;j++)chunks.push(chunk());return {name,index,items,chunks};
 }
 const root=chunk();if(p!==b.length)throw Error('Trailing archive bytes');return root;
}
function raw(item){if(item.raw)return item.raw;const v=item.value;
 if(item.type===10)return string(v);if(item.type===9)return guidBytes(v);if(item.type===3)return integer(v);if(item.type===1)return Buffer.from([v?1:0]);
 if(item.type===6){const b=Buffer.alloc(8);b.writeDoubleLE(v);return b;}
 if([20,21,37].includes(item.type))return Buffer.concat([integer(v.length/(item.type===21?8:1)),v]);
 if(Buffer.isBuffer(v))return v;throw Error('Unsupported write type '+item.type);
}
function binary(c){return Buffer.concat([string(c.name),integer(c.index),integer(c.items.length),integer(c.chunks.length),...c.items.flatMap(i=>[string(i.name),integer(i.index),integer(i.type),raw(i)]),...c.chunks.map(binary)]);}
function encode(root){return zlib.deflateRawSync(binary(root));}
function item(c,name,index=-1){return c.items.find(i=>i.name===name&&i.index===index);}
function val(c,name,index=-1){return c&&item(c,name,index)?.value;}
function set(c,name,value,type,index=-1){let i=item(c,name,index);if(i){i.value=value;i.raw=null;}else c.items.push({name,index,type,value});}
function child(c,name,index=-1){return c.chunks.find(q=>q.name===name&&q.index===index);}
function walk(c,fn){fn(c);c.chunks.forEach(q=>walk(q,fn));}
function clone(c){return decode(encode(c));}
function objects(root){const d=child(root,'Definition')||root;return child(d,'DefinitionObjects');}
module.exports={decode,encode,binary,item,val,set,child,walk,clone,objects};

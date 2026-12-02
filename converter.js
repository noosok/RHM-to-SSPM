/* SSPM v2 writer, matching the desktop converter. */
(function(root){
'use strict';
const LIMIT=200*1024*1024,encoder=new TextEncoder(),decoder=new TextDecoder('utf-8',{fatal:true});
function join(parts){const out=new Uint8Array(parts.reduce((n,p)=>n+p.length,0));let at=0;for(const p of parts){out.set(p,at);at+=p.length;}return out;}
function number(n,size){const b=new Uint8Array(size),v=new DataView(b.buffer);if(size===1)v.setUint8(0,n);else if(size===2)v.setUint16(0,n,true);else if(size===4)v.setUint32(0,n,true);else v.setBigUint64(0,BigInt(n),true);return b;}
function string(value,long=false){const b=encoder.encode(String(value));if(b.length>(long?0xffffffff:65535))throw Error('A metadata text field is too long for SSPM.');return join([number(b.length,long?4:2),b]);}
async function hash(kind,b){return new Uint8Array(await crypto.subtle.digest(kind,b));}
async function convert(bytes){
 if(bytes.length>LIMIT)throw Error('The file exceeds the 200 MB limit.');
 let total=0;const names=new Set();let entries;
 try{entries=root.fflate.unzipSync(bytes,{filter(entry){total+=entry.originalSize;if(total>LIMIT)throw Error('The unpacked archive exceeds the 200 MB limit.');if(!['map','audio','cover'].includes(entry.name))return false;if(names.has(entry.name))throw Error('The RHM archive contains a duplicate entry: '+entry.name);names.add(entry.name);return true;}});}catch(e){if(/limit|duplicate/.test(e.message))throw e;throw Error('This is not a valid RHM archive.');}
 if(!entries.map)throw Error('The archive does not contain a map entry.');
 let m;try{m=JSON.parse(decoder.decode(entries.map));}catch{throw Error('The map entry is not valid UTF-8 JSON.');}
 if(!m||typeof m!=='object'||!Array.isArray(m.Notes))throw Error('The RHM map does not contain a valid Notes list.');
 const audio=entries.audio||new Uint8Array(),cover=entries.cover||new Uint8Array();
 let last=0,length=0;
 function grid(n){return [n.X,n.Y].every(v=>Number.isInteger(v)&&v>=0&&v<=2);}
 for(const n of m.Notes){
  if(!n||![n.Time,n.X,n.Y].every(v=>typeof v==='number'&&Number.isFinite(v)))throw Error('The map contains invalid note coordinates or timestamps.');
  if(!Number.isInteger(n.Time)||n.Time<0||n.Time>0xffffffff)throw Error('Note timestamps must be whole milliseconds between 0 and 4294967295.');
  if(![n.X,n.Y].every(v=>Number.isFinite(Math.fround(v))))throw Error('A note coordinate is outside the SSPM float32 range.');
  length+=grid(n)?8:14;last=Math.max(last,n.Time);
 }
 const notes=new Uint8Array(length),nv=new DataView(notes.buffer);let p=0;
 for(const n of m.Notes){nv.setUint32(p,n.Time,true);p+=4;notes[p++]=0;const isGrid=grid(n);notes[p++]=isGrid?0:1;if(isGrid){notes[p++]=n.X;notes[p++]=n.Y;}else{nv.setFloat32(p,n.X,true);p+=4;nv.setFloat32(p,n.Y,true);p+=4;}}
 const difficulty=m.Difficulty??0,rating=m.StarRating||0;
 if(!Number.isInteger(difficulty)||difficulty<0||difficulty>255)throw Error('Difficulty must be an integer between 0 and 255.');
 if(typeof rating!=='number'||!Number.isFinite(rating)||rating<0||rating>6553.5)throw Error('The map contains an invalid star rating.');
 const id=String(m.LegacyId||Array.from(await hash('SHA-256',bytes),b=>b.toString(16).padStart(2,'0')).join('').slice(0,32)).replace(/,/g,'').replace(/[\/\\:*?"<>|]/g,'_');
 const mappers=m.Mappers||[];if(!Array.isArray(mappers)||mappers.length>65535)throw Error('The map contains an invalid mapper list.');
 const strings=join([string(id),string(m.Title||m.SongName||'Untitled'),string(m.SongName||''),number(mappers.length,2),...mappers.map(v=>string(v))]);
 const extra={...m};delete extra.Notes;
 Object.assign(extra,{online_id:m.OnlineId??null,online_status:m.OnlineStatus??null,tags:m.Tags||[],audio_timing_mode:m.AudioTimingMode??null,timing_points:m.TimingPoints||[]});
 const fields=[['rhm_extra_json',JSON.stringify(extra)]];if(m.CustomDifficultyName)fields.push(['difficulty_name',String(m.CustomDifficultyName)]);
 const custom=join([number(fields.length,2),...fields.map(([k,v])=>join([string(k),number(11,1),string(v,true)]))]);
 const defs=join([number(1,1),string('ssp_note'),new Uint8Array([1,7,0])]);
 const blocks=[custom,audio,cover,defs,notes];let offset=128+strings.length;const pointers=[];
 for(const b of blocks){pointers.push(number(b.length?offset:0,8),number(b.length,8));offset+=b.length;}
 const header=new Uint8Array(48),v=new DataView(header.buffer);header.set(encoder.encode('SS+m'));v.setUint16(4,2,true);header.set(await hash('SHA-1',join([defs,notes])),10);v.setUint32(30,last,true);v.setUint32(34,m.Notes.length,true);v.setUint32(38,m.Notes.length,true);header[42]=difficulty;v.setUint16(43,Math.floor(rating*10+0.5),true);header[45]=audio.length?1:0;header[46]=cover.length?1:0;
 // Byte 47 means requires mods, NOT quantum notes. Legacy clients reject 1.
 header[47]=0;
 return join([header,...pointers,strings,...blocks]);
}
root.RHMConverter={convert};
})(globalThis);

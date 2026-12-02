 'use strict';
const $=id=>document.getElementById(id);let worker=null,url=null,outputName='',busy=false;
function release(){if(url)URL.revokeObjectURL(url);url=null;$('save').disabled=true;}
function fail(message){busy=false;$('choose').disabled=false;$('file').disabled=false;$('filename').textContent='Drop .rhm here';$('error').textContent=message;$('error').hidden=false;if(worker)worker.terminate();worker=null;}
async function load(file){
 if(!file||busy)return;
 release();$('error').hidden=true;
 if(!/\.rhm$/i.test(file.name)){fail('Please choose a .rhm file.');return;}
 if(file.size>200*1024*1024){fail('The file exceeds the 200 MB limit.');return;}
 if(!globalThis.Worker||!globalThis.crypto?.subtle){fail('Please open this site over HTTPS in a modern browser.');return;}
 busy=true;$('choose').disabled=true;$('file').disabled=true;$('filename').textContent='Converting…';
 try{
  const buffer=await file.arrayBuffer();worker=new Worker('worker.js');
  worker.onmessage=({data})=>{if(data.error){fail(data.error);return;}url=URL.createObjectURL(new Blob([data.bytes],{type:'application/octet-stream'}));outputName=file.name.replace(/\.rhm$/i,'.sspm');$('filename').textContent=file.name;$('save').disabled=false;$('choose').disabled=false;$('file').disabled=false;busy=false;worker.terminate();worker=null;};
  worker.onerror=event=>{event.preventDefault();release();fail('Conversion failed. Check that the file is a valid RHM map, then try again.');};
  worker.postMessage(buffer,[buffer]);
 }catch(error){fail(error.message||'The file could not be read.');}
}
$('choose').onclick=()=>$('file').click();$('file').onchange=event=>{load(event.target.files[0]);event.target.value='';};
for(const type of ['dragenter','dragover'])document.addEventListener(type,event=>{event.preventDefault();if(!busy)$('drop').classList.add('over');});
document.addEventListener('dragleave',event=>{if(!event.relatedTarget)$('drop').classList.remove('over');});
document.addEventListener('drop',event=>{event.preventDefault();$('drop').classList.remove('over');if(busy)return;if(event.dataTransfer.files.length!==1){$('error').textContent='Drop one .rhm file at a time.';$('error').hidden=false;return;}load(event.dataTransfer.files[0]);});
$('save').onclick=()=>{if(!url)return;const a=document.createElement('a');a.href=url;a.download=outputName;document.body.appendChild(a);a.click();a.remove();};
window.addEventListener('beforeunload',()=>{release();if(worker)worker.terminate();});

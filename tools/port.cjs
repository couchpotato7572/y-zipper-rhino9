'use strict';
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const A=require('./gh_archive.cjs');
const dir=path.resolve(__dirname,'..'),read=p=>fs.readFileSync(path.join(dir,p));
const originalPath=path.join(dir,'original','Y-zippers.gh');
fs.mkdirSync(path.dirname(originalPath),{recursive:true});
if(!fs.existsSync(originalPath))fs.copyFileSync(path.join(dir,'Y-zippers.gh'),originalPath);
const original=fs.readFileSync(originalPath),root=A.decode(original),obs=A.objects(root);
const byIndex=new Map(obs.chunks.map(o=>[o.index,o]));
const get=n=>byIndex.get(n),container=o=>o.chunks[0];
const nativeRelayType=A.val(get(491),'GUID');
const scriptTemplate2=A.clone(get(417)),scriptTemplate3=A.clone(get(502));
const curveHint=A.clone(A.child(A.child(container(get(417)),'ParameterData'),'InputParam',0));
const numberHint=A.clone(A.child(A.child(container(get(502)),'ParameterData'),'InputParam',0));
const changes=[],rewires=new Map();
// The original saved both windows as visible. Keep launch controls, but make
// opening a candidate definition an explicit opt-in while dependencies are checked.
for(const n of [1,224]){A.set(container(get(n)),'ToggleValue',false,1);A.set(container(get(n)),'NickName','Open Human UI',10);}
function id(label){const h=crypto.createHash('sha256').update('yzip-rh9-candidate:'+label).digest('hex');return h.slice(0,8)+'-'+h.slice(8,12)+'-4'+h.slice(13,16)+'-a'+h.slice(17,20)+'-'+h.slice(20,32);}
function source(c,ids){c.items=c.items.filter(i=>i.name!=='Source');ids.forEach((v,n)=>A.set(c,'Source',v,9,n));A.set(c,'SourceCount',ids.length,3);}
function output(o,n=0){return A.val(A.child(container(o),'param_output',n),'InstanceGuid');}
function treeInput(p){A.set(p,'Access',2,3);A.set(p,'ScriptParamAccess',2,3);A.set(p,'Optional',true,1);p.items=p.items.filter(i=>!['SimplifyData','Flatten','Reverse'].includes(i.name));p.chunks=p.chunks.filter(c=>c.name!=='PersistentData');}
function embed(o,file,withHelpers=true){const s=A.child(container(o),'Script');const code=(withHelpers?read('scripts/common.py').toString()+'\n\n':'')+read('scripts/'+file).toString();A.set(s,'Text',Buffer.from(code).toString('base64'),10);changes.push({original_index:o.index,instance:A.val(container(o),'InstanceGuid'),script:file});}
function replaceScript(index,title,file,inputs,oldOutput){const old=get(index),c=container(old),template=A.clone(inputs.length===3?scriptTemplate3:scriptTemplate2),tc=container(template);
 template.index=index;A.set(tc,'InstanceGuid',A.val(c,'InstanceGuid'),9);A.set(tc,'NickName',title,10);A.set(tc,'Description',title+'; see docs/PORT_REPORT.md. Candidate: Rhino 9 runtime unverified.',10);
 const attrs=A.child(tc,'Attributes'),oldAttrs=A.child(c,'Attributes');if(oldAttrs)tc.chunks[tc.chunks.indexOf(attrs)]=A.clone(oldAttrs);
 const pd=A.child(tc,'ParameterData');for(let p of pd.chunks){if(p.name==='InputParam'){
   const spec=inputs[p.index],hint=spec.kind==='number'?numberHint:curveHint;
   A.set(p,'Name',spec.name,10);A.set(p,'NickName',spec.name,10);A.set(p,'InstanceGuid',id(index+':in:'+p.index),9);
   A.set(p,'TypeHintID',A.val(hint,'TypeHintID'),9);p.chunks=p.chunks.filter(q=>q.name!=='ConverterData');p.chunks.push(A.clone(A.child(hint,'ConverterData')));treeInput(p);source(p,[spec.source]);
  }else if(p.name==='OutputParam')A.set(p,'InstanceGuid',id(index+':out:'+p.index),9);
 }
 const out=A.child(pd,'OutputParam',1);A.set(out,'Name','a',10);A.set(out,'NickName','a',10);A.set(out,'SimplifyData',false,1);
 obs.chunks[obs.chunks.indexOf(old)]=template;byIndex.set(index,template);embed(template,file);
 const outId=A.val(out,'InstanceGuid');if(oldOutput)rewires.set(oldOutput,outId);return outId;
}
// New standard Rhino-referenced Curve parameter, without stale object references.
const input=A.clone(get(309));input.index=1033;const ic=container(input),inputId=id('manual-input');
A.set(ic,'InstanceGuid',inputId,9);A.set(ic,'NickName','INPUT - Rhino rail',10);A.set(ic,'Description','Set one open Rhino curve. Clear values to use the original Human UI workflow. Rhino 9 candidate is not runtime verified.',10);source(ic,[]);ic.chunks=ic.chunks.filter(c=>c.name!=='PersistentData');
const ia=A.child(ic,'Attributes'),pivot=Buffer.alloc(8),bounds=Buffer.alloc(16);pivot.writeFloatLE(600,0);pivot.writeFloatLE(450,4);[500,435,200,30].forEach((v,i)=>bounds.writeFloatLE(v,i*4));A.set(ia,'Pivot',pivot,31);A.set(ia,'Bounds',bounds,35);obs.chunks.push(input);
// Override the two original guide senders. Empty manual input leaves legacy inputs active.
for(const index of [342,819]){const c=container(get(index)),legacy=A.val(c,'Source',0),old=A.val(c,'InstanceGuid');replaceScript(index,'Validate Rhino rail','input_curve.py',[{name:'legacy',source:legacy},{name:'referenced',source:inputId}],old);}
// Replace invalid-polyline routes with the same guide-sample/project/chord algorithm.
for(const spec of [{at:380,guide:473,edges:377,count:378,explode:381},{at:833,guide:936,edges:822,count:975,explode:837}]){
 replaceScript(spec.at,'Project tooth chords','project_segments.py',[
  {name:'guides',source:A.val(container(get(spec.guide)),'InstanceGuid')},
  {name:'edges',source:output(get(spec.edges))},
  {name:'counts',source:A.val(container(get(spec.count)),'InstanceGuid'),kind:'number'}
 ],output(get(spec.explode)));
}
for(const index of [417,942]){const o=get(index),pd=A.child(container(o),'ParameterData');treeInput(A.child(pd,'InputParam',0));embed(o,'orient_segments.py');}
for(const index of [571,572]){const o=get(index),pd=A.child(container(o),'ParameterData');treeInput(A.child(pd,'InputParam',0));embed(o,'arc_coordinates.py');}
embed(get(502),'trim_lengths.py');
// Avoid mutating geometry shared with other branches in the original orientation stage.
{
 const o=get(546),s=A.child(container(o),'Script');let code=Buffer.from(A.val(s,'Text'),'base64').toString();
 code=code.replace('long_curve = branch[0]','long_curve = branch[0].DuplicateCurve() if branch[0] else None').replace('short_curve = branch[1]','short_curve = branch[1].DuplicateCurve() if branch[1] else None');
 A.set(s,'Text',Buffer.from(code).toString('base64'),10);changes.push({original_index:546,fix:'Duplicate curves before Reverse'});
}
const removed=new Set([379,381,382,829,837,840,940]);
const removedGuids=new Set([...removed].map(n=>A.val(container(get(n)),'InstanceGuid')));
obs.chunks=obs.chunks.filter(o=>!removed.has(o.index));
A.walk(root,c=>{for(const i of c.items)if(i.name==='Source'&&rewires.has(i.value)){i.value=rewires.get(i.value);i.raw=null;}});
// Group membership indices are a separate serialized list; rebuild when removing dead nodes.
for(const o of obs.chunks.filter(o=>A.val(o,'Name')==='Group')){const c=container(o),members=c.items.filter(i=>i.name==='ID');if(members.length){const keep=members.filter(i=>!removedGuids.has(i.value));c.items=c.items.filter(i=>i.name!=='ID');keep.forEach((i,n)=>{i.index=n;c.items.push(i);});A.set(c,'ID_Count',keep.length,3);}}
// Telepathy objects in this archive already carry explicit Source GUIDs. Convert only
// those transport parameters to the existing native generic-data Relay type.
let transports=0,clusterCount=0;
function nativeTransports(document){const objects=A.objects(document);if(objects)for(const o of objects.chunks){
 if(A.val(o,'Lib')==='e03c3629-dd21-4a47-a710-b561b8803e8c'){
  A.set(o,'GUID',nativeRelayType,9);A.set(o,'Name','Relay',10);o.items=o.items.filter(i=>i.name!=='Lib');const c=container(o);A.set(c,'Name','Relay',10);A.set(c,'Access',2,3);transports++;
 }
 }
 A.walk(document,c=>{const i=A.item(c,'ClusterDocument');if(i){const nested=A.decode(i.value);nativeTransports(nested);i.value=A.encode(nested);i.raw=null;clusterCount++;}});
 // Remove only metadata for the now-absent transport library.
 const def=A.child(document,'Definition')||document,libs=A.child(def,'GHALibraries');
 if(libs){libs.chunks=libs.chunks.filter(c=>A.val(c,'Id')!=='e03c3629-dd21-4a47-a710-b561b8803e8c');libs.chunks.forEach((c,n)=>c.index=n);A.set(libs,'Count',libs.chunks.length,3);}
}
nativeTransports(root);
const staleSources=[],staleGroups=[];
function cleanSources(document,scope='root'){
 const ids=new Set();A.walk(document,c=>{const value=A.val(c,'InstanceGuid');if(value)ids.add(value);});
 const objectIds=new Set(A.objects(document).chunks.map(o=>A.val(container(o),'InstanceGuid')));
 A.walk(document,c=>{const sources=c.items.filter(i=>i.name==='Source');if(sources.length){
  const keep=sources.filter(i=>ids.has(i.value));for(const i of sources)if(!ids.has(i.value))staleSources.push({scope,param:A.val(c,'Name'),source:i.value});
  if(keep.length!==sources.length)source(c,keep.map(i=>i.value));
 }
 if(A.item(c,'ID_Count')){const members=c.items.filter(i=>i.name==='ID'),keep=members.filter(i=>objectIds.has(i.value));
  for(const i of members)if(!objectIds.has(i.value))staleGroups.push({scope,group:A.val(c,'InstanceGuid'),member:i.value});
  if(keep.length!==members.length){c.items=c.items.filter(i=>i.name!=='ID');keep.forEach((i,n)=>{i.index=n;c.items.push(i);});A.set(c,'ID_Count',keep.length,3);}
 }
 const item=A.item(c,'ClusterDocument');if(item){const nested=A.decode(item.value);cleanSources(nested,scope+'/'+A.val(c,'InstanceGuid'));item.value=A.encode(nested);item.raw=null;}
 });
}
cleanSources(root);
obs.chunks.forEach((o,n)=>o.index=n);A.set(obs,'ObjectCount',obs.chunks.length,3);
fs.mkdirSync(path.join(dir,'docs'),{recursive:true});
const candidate=A.encode(root);A.decode(candidate);fs.writeFileSync(path.join(dir,'Y-zippers.gh'),candidate);
const summary={status:'CANDIDATE_UNVERIFIED_IN_RHINO_9',source_commit:'67f1fd30c1f0aa750f590a577ded87650d06a6b6',source_sha256:crypto.createHash('sha256').update(original).digest('hex'),candidate_sha256:crypto.createHash('sha256').update(candidate).digest('hex'),objects:obs.chunks.length,cluster_documents:clusterCount,native_transport_replacements:transports,manual_input_id:inputId,changes,removed_original_indices:[...removed],removed_preexisting_dangling_sources:staleSources,removed_preexisting_stale_group_members:staleGroups};
fs.writeFileSync(path.join(dir,'docs','patch-manifest.json'),JSON.stringify(summary,null,2)+'\n');
// Export every embedded script, including unchanged scripts, for review.
fs.mkdirSync(path.join(dir,'scripts','embedded'),{recursive:true});
for(const o of obs.chunks){const s=A.child(container(o),'Script');if(s){const ext=A.val(o,'Name')==='C# Script'?'cs':'py';fs.writeFileSync(path.join(dir,'scripts','embedded',A.val(container(o),'InstanceGuid')+'.'+ext),Buffer.from(A.val(s,'Text'),'base64'));}}
console.log(JSON.stringify(summary,null,2));

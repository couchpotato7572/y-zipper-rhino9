'use strict';
const fs=require('fs'),path=require('path'),crypto=require('crypto'),A=require('./gh_archive.cjs');
const rootDir=path.resolve(__dirname,'..');
const original=A.decode(fs.readFileSync(path.join(rootDir,'original','Y-zippers.gh')));
const old=A.objects(original).chunks,doc=A.clone(original),objects=A.objects(doc),def=A.child(doc,'Definition');
const uid=tag=>{let h=crypto.createHash('sha256').update('sectional-engine:'+tag).digest('hex');return `${h.slice(0,8)}-${h.slice(8,12)}-4${h.slice(13,16)}-a${h.slice(17,20)}-${h.slice(20,32)}`;};
function sources(c,values){c.items=c.items.filter(i=>i.name!=='Source');A.set(c,'SourceCount',values.length,3);values.forEach((v,i)=>A.set(c,'Source',v,9,i));}
function position(c,x,y,w=200,h=40){let attr=A.child(c,'Attributes');if(!attr){attr={name:'Attributes',index:-1,items:[],chunks:[]};c.chunks.push(attr);}const pivot=Buffer.alloc(8),bounds=Buffer.alloc(16);pivot.writeFloatLE(x);pivot.writeFloatLE(y,4);[x-w/2,y-h/2,w,h].forEach((v,i)=>bounds.writeFloatLE(v,i*4));A.set(attr,'Pivot',pivot,31);A.set(attr,'Bounds',bounds,35);}
const rail=A.clone(old[309]);let c=rail.chunks[0];A.set(c,'InstanceGuid',uid('rail'),9);A.set(c,'NickName','INPUT - sectional rail',10);sources(c,[]);c.chunks=c.chunks.filter(q=>q.name!=='PersistentData');position(c,150,150);
function panel(tag,text,x,y){const p=A.clone(old[2]),c=p.chunks[0];A.set(c,'InstanceGuid',uid(tag),9);A.set(c,'UserText',text,10);A.set(c,'NickName',tag,10);sources(c,[]);position(c,x,y,350,100);return p;}
const reference=panel('reference master','reference.json',150,300),settings=panel('engine settings',JSON.stringify({tolerance:.02,max_step:2.,clearance:0.,max_strain:.02,flatten:false}),150,450);
const script=A.clone(old[502]);c=script.chunks[0];A.set(c,'InstanceGuid',uid('engine'),9);A.set(c,'NickName','Sectional MIT engine - EXPERIMENTAL',10);A.set(c,'Hidden',false,1);position(c,600,250,300,140);
const pd=A.child(c,'ParameterData'),params=pd.chunks.filter(q=>q.name==='InputParam'),names=['rail','reference_file','settings'];
for(const p of params){const index=p.index;A.set(p,'InstanceGuid',uid('input'+index),9);A.set(p,'Name',names[index],10);A.set(p,'NickName',names[index],10);A.set(p,'Access',0,3);A.set(p,'ScriptParamAccess',0,3);A.set(p,'Optional',true,1);p.items=p.items.filter(i=>!['SimplifyData','Mapping'].includes(i.name));p.chunks=p.chunks.filter(q=>q.name!=='PersistentData');
 const conv=A.child(p,'ConverterData');A.set(conv,'AssemblyName',index===0?'RhinoCommon':'System.Private.CoreLib',10);A.set(conv,'TypeName',index===0?'Rhino.Geometry.Curve':'System.Object',10);A.set(p,'TypeHintID',index===0?'9ba89ec2-5315-435f-a621-b66c5fa2f301':'1c282eeb-dd16-439f-94e4-7d92b542fe8b',9);sources(p,[uid(index===0?'rail':index===1?'reference master':'engine settings')]);}
const output=A.child(pd,'OutputParam',1),outputId=A.item(pd,'OutputId',1);
for(const [i,name] of [[1,'geometry'],[2,'patterns'],[3,'diagnostics']]){let p=i===1?output:A.clone(output);p.index=i;A.set(p,'InstanceGuid',uid('output'+i),9);A.set(p,'Name',name,10);A.set(p,'NickName',name,10);if(i>1){pd.chunks.push(p);A.set(pd,'OutputId',outputId.value,9,i);}}
A.set(A.child(pd,'OutputParam',0),'InstanceGuid',uid('stdout'),9);A.set(pd,'OutputCount',4,3);
A.set(A.child(c,'Script'),'Text',fs.readFileSync(path.join(rootDir,'scripts/sectional_component.py')).toString('base64'),10);
objects.chunks=[rail,reference,settings,script];objects.chunks.forEach((o,i)=>o.index=i);A.set(objects,'ObjectCount',4,3);
const libs=A.child(def,'GHALibraries');libs.chunks=libs.chunks.filter(l=>A.val(l,'Id')==='00000000-0000-0000-0000-000000000000');libs.chunks.forEach((l,i)=>l.index=i);A.set(libs,'Count',libs.chunks.length,3);
const layout=A.child(def,'RcpLayout');if(layout){layout.items=[];layout.chunks=[];A.set(layout,'GroupCount',0,3);}
A.set(A.child(def,'DocumentHeader'),'DocumentID',uid('document'),9);A.set(A.child(def,'DefinitionProperties'),'Name','Y-zippers-sectional.gh',10);
const bytes=A.encode(doc);A.decode(bytes);fs.writeFileSync(path.join(rootDir,'Y-zippers-sectional.gh'),bytes);
console.log(JSON.stringify({objects:4,binary_bytes:bytes.length,third_party_components:0,rhino_tested:false}));

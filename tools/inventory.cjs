'use strict';
const fs=require('node:fs'),path=require('node:path');const A=require('./gh_archive.cjs');
const dir=path.resolve(__dirname,'..'),result={status:'STATIC_ARCHIVE_INVENTORY',documents:[],libraries:{}};
function scan(root,scope){const def=A.child(root,'Definition')||root,obs=A.objects(root),libs=A.child(def,'GHALibraries');
 if(libs)for(const c of libs.chunks){const id=A.val(c,'Id');if(id==='00000000-0000-0000-0000-000000000000')continue;
  result.libraries[id]??={name:A.val(c,'Name'),saved_version:A.val(c,'Version'),saved_assembly:A.val(c,'AssemblyFullName'),objects:0,components:{},runtime_verified:false};
 }
 const doc={scope,objects:obs.chunks.length,scripts:[],clusters:0};result.documents.push(doc);
 for(const o of obs.chunks){const c=o.chunks[0],lib=result.libraries[A.val(o,'Lib')];if(lib){lib.objects++;const name=A.val(o,'Name');lib.components[name]=(lib.components[name]||0)+1;}
  const s=A.child(c,'Script');if(s)doc.scripts.push({instance:A.val(c,'InstanceGuid'),name:A.val(c,'NickName'),language:A.val(A.child(s,'LanguageSpec'),'Taxon')});
  const child=A.val(c,'ClusterDocument');if(child){doc.clusters++;scan(A.decode(child),scope+'/'+A.val(c,'InstanceGuid'));}
 }
}
scan(A.decode(fs.readFileSync(path.join(dir,'Y-zippers.gh'))),'root');
fs.writeFileSync(path.join(dir,'docs','inventory.json'),JSON.stringify(result,null,2)+'\n');
const dependencies={target:'Rhino 9 / Grasshopper 1 / Windows',status:'RUNTIME_UNVERIFIED',
 binary_dependencies_bundled:false,
 note:'Saved versions describe the upstream environment; they are not tested Rhino 9 version pins.',
 plugins:Object.values(result.libraries).filter(l=>l.objects>0),
 removed:['Telepathy'],
 human_ui_test_candidate:{version:'0.8.11-beta.1',status:'NOT_TESTED_WITH_THIS_DEFINITION',
 source:'https://github.com/andylebihan/humanui/blob/fix-net10-window-drag/beta/human-ui-0.8.11-beta.1-rh8_0-any.yak',
 discussion:'https://discourse.mcneel.com/t/new-humanui-for-rhino-8-wip-for-testing/219339'},
 rhino_net_guidance:'https://developer.rhino3d.com/en/guides/rhinocommon/moving-to-dotnet-core/'};
fs.writeFileSync(path.join(dir,'dependencies.json'),JSON.stringify(dependencies,null,2)+'\n');
const original=A.objects(A.decode(fs.readFileSync(path.join(dir,'original','Y-zippers.gh')))).chunks,outputs={};
for(const [key,index] of Object.entries({primary_sweep:356,projected_preview:808,main_preview:631,solid_union:1024}))outputs[key]=A.val(original[index].chunks[0],'InstanceGuid');
fs.writeFileSync(path.join(dir,'docs','original-output-ids.json'),JSON.stringify(outputs,null,2)+'\n');
console.log(Object.values(result.libraries).map(l=>({name:l.name,objects:l.objects,components:l.components})));

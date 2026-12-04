'use strict';
const fs=require('node:fs'),assert=require('node:assert/strict'),path=require('node:path'),z=require('node:zlib');
const A=require('../tools/gh_archive.cjs'),dir=path.resolve(__dirname,'..');
const original=fs.readFileSync(path.join(dir,'original/Y-zippers.gh')),candidate=fs.readFileSync(path.join(dir,'Y-zippers.gh'));
assert(A.binary(A.decode(original)).equals(z.inflateRawSync(original)),'Lossless original archive roundtrip');
assert(A.binary(A.decode(candidate)).equals(z.inflateRawSync(candidate)),'Lossless candidate archive roundtrip');
let documents=0,objects=0,scripts=0,transports=0;
function verify(root,scope='root'){
 documents++;const obs=A.objects(root),ids=new Set(),objectsIds=new Set();
 assert(obs,'DefinitionObjects exists');assert.equal(A.val(obs,'ObjectCount'),obs.chunks.length);
 obs.chunks.forEach((o,n)=>{assert.equal(o.index,n,'Contiguous object indices');objectsIds.add(A.val(o.chunks[0],'InstanceGuid'));});
 A.walk(root,c=>{const id=A.val(c,'InstanceGuid');if(id){assert(!ids.has(id),'Unique instance GUID '+id);ids.add(id);}});
 A.walk(root,c=>{objects++;const sources=c.items.filter(i=>i.name==='Source');
  if(A.item(c,'SourceCount'))assert.equal(A.val(c,'SourceCount'),sources.length,'Consistent source count');
  sources.forEach(i=>assert(ids.has(i.value),'Resolved wire '+scope+' '+i.value));
  const groupIds=c.items.filter(i=>i.name==='ID');if(A.item(c,'ID_Count')){assert.equal(A.val(c,'ID_Count'),groupIds.length);groupIds.forEach(i=>assert(objectsIds.has(i.value),'Resolved group member'));}
  const script=A.child(c,'Script');if(script){scripts++;assert(Buffer.from(A.val(script,'Text'),'base64').length>0);}
  const nested=A.item(c,'ClusterDocument');if(nested)verify(A.decode(nested.value),scope+'/'+A.val(c,'InstanceGuid'));
 });
 for(const o of obs.chunks)if(A.val(o,'Lib')==='e03c3629-dd21-4a47-a710-b561b8803e8c')transports++;
}
verify(A.decode(candidate));assert.equal(transports,0,'No Telepathy dependency remains');
// Core geometry operators remain byte-identical; compare before renumbering objects.
const geometryNames=new Set(['Sweep1','Unroll Brep','Fillet Edges Variable','Offset Brep','Rebuild Curve','Offset Curve','Loft','Extrude','Solid Difference','Solid Union','Cap Holes']);
let preservedGeometry=0;
function compare(orig,updated){const old=A.objects(orig).chunks,now=A.objects(updated).chunks,byId=new Map(now.map(o=>[A.val(o.chunks[0],'InstanceGuid'),o]));
 for(const o of old){const c=o.chunks[0],n=byId.get(A.val(c,'InstanceGuid'));if(geometryNames.has(A.val(o,'Name'))){assert(n,'Preserved geometry node');assert(A.binary(c).equals(A.binary(n.chunks[0])),'Unchanged geometry operator '+A.val(o,'Name'));preservedGeometry++;}
  const nested=A.item(c,'ClusterDocument');if(nested){assert(n);compare(A.decode(nested.value),A.decode(A.val(n.chunks[0],'ClusterDocument')));}
 }
}
compare(A.decode(original),A.decode(candidate));
const report={status:'PASS',scope:'OFFLINE_STRUCTURAL_CHECKS_ONLY',archive_documents:documents,archive_chunks:objects,embedded_scripts:scripts,unchanged_core_geometry_nodes:preservedGeometry,unresolved_wires:0,duplicate_instance_guids:0,rhino_9_tested:false};
fs.writeFileSync(path.join(dir,'tests/offline-results.json'),JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report,null,2));

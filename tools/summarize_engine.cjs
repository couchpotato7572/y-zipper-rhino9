const fs=require('fs'),path=require('path');
const root=path.resolve(__dirname,'..');
const read=name=>JSON.parse(fs.readFileSync(path.join(root,'tests',name),'utf8'));
const primary=read('engine-results.json'),limits=read('engine-targeted-results.json');
if(primary.status!=='PASS'||limits.status!=='PASS')throw Error('Numerical tests failed');
const fixtures=primary.fixtures;
const summary={status:'NUMERICAL_TESTS_PASS_ACCEPTANCE_BLOCKED',engine_unit_tests:primary.tests_run+limits.tests_run,
 numerical_fixtures:fixtures.length,original_zipper_geometry_tested:false,rhino9_tested:false,
 connected_coupon_components: [...new Set(fixtures.map(f=>f.connected_coupon_components))],
 invalid_coupon_faces:fixtures.reduce((n,f)=>n+f.invalid_coupon_faces,0),
 frame_discontinuities:fixtures.reduce((n,f)=>n+f.frame_discontinuities,0),
 incomplete_collision_checks:fixtures.filter(f=>!f.collision_check_complete).map(f=>f.fixture),
 collision_fixtures:fixtures.filter(f=>f.coupon_collision_regions).map(f=>({fixture:f.fixture,regions:f.coupon_collision_regions})),
 coupon_strain_exceeding_two_percent:fixtures.filter(f=>f.maximum_coupon_edge_strain>.02).map(f=>f.fixture),
 runtime_seconds_range:[Math.min(...fixtures.map(f=>f.generation_seconds)),Math.max(...fixtures.map(f=>f.generation_seconds))],
 note:'These timings/clearances apply only to numerical test coupons, not actual zipper generation. A passing unit suite is not geometry acceptance.',
 blockers:['Original-design master capture and fidelity comparison','Actual failing .3dm/.gh/settings','Rhino 9 native load/recompute suite','Procedural MIT tooth generation and full live legacy UI integration','Manufacturing/export and carrier-skin flattening acceptance']};
fs.writeFileSync(path.join(root,'tests/engine-summary.json'),JSON.stringify(summary,null,2)+'\n');
console.log(JSON.stringify(summary,null,2));

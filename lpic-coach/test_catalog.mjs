import test from 'node:test';
import assert from 'node:assert/strict';
import {filterCatalog,normalize} from './pages/catalog.mjs';
const rows=[
 {id:'a',day:12,level:1,priority:2,topic:'Shell',title:'شل و یوزر',objectives:['105.1'],status:'done',pending_review:true},
 {id:'b',day:2,level:1,priority:1,topic:'Permissions',title:'ACL permission',objectives:['104.5'],status:'verified',pending_review:false},
 {id:'c',day:50,level:2,priority:1,topic:'Storage',title:'Filesystem recovery',objectives:['203.1'],status:'blocked',pending_review:true},
 {id:'d',day:4,level:1,priority:3,topic:'Shell',title:'Shell basics',objectives:['103.1'],status:'not_started',pending_review:false},
];
test('search handles Persian/Arabic digits, case and character variants',()=>{
 assert.equal(normalize('١۲ ي ك'),'12 ی ک');
 assert.deepEqual(filterCatalog(rows,{q:'۱۲'}).map(r=>r.id),['a']);
 assert.deepEqual(filterCatalog(rows,{q:'acl 104.5'}).map(r=>r.id),['b']);
 assert.deepEqual(filterCatalog(rows,{q:'شل يوزر'}).map(r=>r.id),['a']);
});
test('filters combine level, topic, priority, status and query',()=>{
 assert.deepEqual(filterCatalog(rows,{level:'2',priority:'1',status:'blocked',topic:'Storage',q:'recovery'}).map(r=>r.id),['c']);
 assert.deepEqual(filterCatalog(rows,{level:'1',topic:'Storage'}),[]);
});
test('self-completed and coach-verified are distinct but both count as done',()=>{
 assert.deepEqual(filterCatalog(rows,{status:'done'}).map(r=>r.id),['b','a']);
 assert.deepEqual(filterCatalog(rows,{status:'verified'}).map(r=>r.id),['b']);
 assert.deepEqual(filterCatalog(rows,{status:'pending_review'}).map(r=>r.id),['a','c']);
});
test('priority sorting keeps prerequisite-day order within each priority',()=>{
 assert.deepEqual(filterCatalog(rows,{sort:'priority'}).map(r=>r.id),['b','c','a','d']);
 assert.deepEqual(rows.map(r=>r.id),['a','b','c','d']);
});

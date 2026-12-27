// Exercise the shipped script offline with minimal DOM stubs.
const assert=require('node:assert/strict'),fs=require('node:fs');
const elements={};
global.document={getElementById(id){return elements[id]??={replaceChildren(...opts){this.value=opts[0].value}}},querySelectorAll(){return []}};
global.Option=function(label,value){this.value=value};
const js=fs.readFileSync('index.html','utf8').split('<script>')[1].split('</script>')[0];
eval(js+`
assert.equal(summary(state()).n,29343);
assert.equal(summary(state()).p,7687);
assert.equal(summary(state()).margin.toFixed(2),'-21.52');
pick('city','Hyderabad');
assert.equal(summary(state()).margin.toFixed(2),'-52.14');
pick('store_id','SHYD01');pick('wk','W4');pick('arm','Control');pick('slot','01:00');
assert.ok(summary(state()).b>0);
reset();pick('slot','Day');assert.equal(summary(state()).n,144383);
assert.match(answer('Mumbai night margin'),/9.41/);
assert.match(answer('forecast'),/14,152/);
for (const r of rows) assert.ok(data.buyers[[r.store_id,r.wk,r.arm,r.slot].join('|')]);
console.log('Dashboard filters, repeat denominators, drill-down and chat passed');
`)


// 只读取现有网页数据，核验背景覆盖、典型误分与档案渲染；不计算原始格网。
const fs=require('fs'),vm=require('vm'),assert=require('assert/strict');
const root=process.cwd(),window={};
vm.runInNewContext(fs.readFileSync('data/web-bundle.js','utf8'),{window});
vm.runInNewContext(fs.readFileSync('data/zoning/region-zones.js','utf8'),{window});
const canonical=JSON.parse(fs.readFileSync('data/zoning/region-zones.json','utf8'));
assert.deepEqual(JSON.parse(JSON.stringify(window.ATLAS_ZONING)),canonical.regions,'网页和独立数据不一致');
const rainfall=window.ATLAS_DATA['./data/processed/rainfall_admin.json'];
const rows=[...rainfall.provinces,...rainfall.subregions];
assert.equal(rows.length,509);assert.equal(Object.keys(canonical.regions).length,509);
const issues=[],refs=new Set();
for(const row of rows){
 const code=String(row.code),r=canonical.regions[code];assert(r,'缺少 '+code);
 assert.equal(r.name,row.name);
 for(const key of ['climate','thermal','moisture','vegetation','naturalRegion','ecologicalContext'])assert(r[key]?.trim(),code+' 缺少 '+key);
 for(const ref of [r.reference,...r.theoryReferences]){assert(/^https?:\/\//.test(ref.url));assert(ref.title.trim());refs.add(ref.url);}
 assert(!/待核|正在核|暂无|undefined|De Martonne/.test(JSON.stringify(r)),code+' 含旧占位内容');
 if(/^(21|22|23)/.test(code)&&/热带/.test(r.climate))issues.push(code+' 东北气候异常');
 if(code.startsWith('46')&&r.thermal!=='热带')issues.push(code+' 海南热量背景异常');
 if(/^(54|63)/.test(code)&&!r.thermal.includes('青藏高原'))issues.push(code+' 高原热量背景异常');
 if(code.startsWith('65')&&/寒温带/.test(r.thermal))issues.push(code+' 新疆教材温度带混淆');
 if(code.startsWith('33')&&r.climate==='温带季风气候')issues.push(code+' 浙江气候异常');
}
assert.deepEqual(issues,[]);
assert.equal(canonical.regions['150100'].climate,'温带大陆性气候');
assert(canonical.regions['710000'].climate.includes('北部')&&canonical.regions['710000'].climate.includes('南部'));
assert(canonical.regions['513200'].climate.includes('高原'));
assert(canonical.regions['632500'].thermal.includes('青藏高原'));
// 用轻量 DOM 驱动真实 renderDetail，遍历全部地区的单年/多年两种情形。
class Element{
 constructor(tag){this.tagName=tag;this.childNodes=[];this.textContent='';this.className='';}
 append(...nodes){this.childNodes.push(...nodes);}
 replaceChildren(...nodes){this.childNodes=nodes;}
 get children(){return this.childNodes.filter(n=>n instanceof Element);}
}
const nodes=new Map();const document={getElementById(id){if(!nodes.has(id))nodes.set(id,new Element('div'));return nodes.get(id);},createElement(tag){return new Element(tag);}};
let code=fs.readFileSync('climate.js','utf8');
const startup='setup();setupPicker(\'period-select\');setupPicker(\'region-select\');refresh();';
assert(code.includes(startup),'页面启动语句改变，需更新核验入口');
code=code.replace(startup,'window.__backgroundCheck={state,records,valueFor,renderDetail};');
vm.runInNewContext(code,{window,document,console});
const api=window.__backgroundCheck;
function walk(n,fn){if(!(n instanceof Element))return;fn(n);n.childNodes.forEach(c=>walk(c,fn));}
let renders=0;
for(const period of ['1991-2020','2009']){
 api.state.period=period;const years=period==='2009'?[2009]:Array.from({length:30},(_,i)=>1991+i);
 for(const [code,record] of api.records){
  api.state.selected=code;api.state.values.set(code,{p:api.valueFor(record.p,'precipitation_mm',years),t:api.valueFor(record.t,'temperature_c',years)});api.renderDetail();
  let archive=null;walk(nodes.get('climate-detail-body'),n=>{if(n.className==='zone-archive')archive=n;});assert(archive,code+' 未渲染背景');
  let count=0,links=0;walk(archive,n=>{if(n.className==='zone-row')count++;if(n.tagName==='a'){links++;assert(n.href.startsWith('http'));}});
  assert(count>=5,code+' 分类不足');assert(links>=4,code+' 来源不足');renders++;
 }
}
const report={passed:true,regions:rows.length,provinces:rainfall.provinces.length,cities:rainfall.subregions.length,distinctReferences:refs.size,archiveRenders:renders,geographicWarnings:issues,limits:'教材尺度背景；未执行精确区划图层叠加或本次浏览器目视验收。'};
fs.mkdirSync('reports',{recursive:true});fs.writeFileSync('reports/theoretical-background-verification.json',JSON.stringify(report,null,2)+'\n');
console.log(JSON.stringify(report,null,2));

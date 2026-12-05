// 根据已查阅的地区气候描述整理教材层级；不读取年降水/气温数值。
const fs=require('fs'),vm=require('vm');
const window={};vm.runInNewContext(fs.readFileSync('data/web-bundle.js','utf8'),{window});
const data=window.ATLAS_DATA['./data/processed/rainfall_admin.json'];
const regions=[...data.provinces,...data.subregions];
const candidates=new Map(fs.existsSync('reports/background-candidates.json')?JSON.parse(fs.readFileSync('reports/background-candidates.json','utf8')).map(r=>[r.code,r]):[]);
const curatedSources=fs.existsSync('data/zoning/climate-sources.json')?JSON.parse(fs.readFileSync('data/zoning/climate-sources.json','utf8')):{};
const overrides=JSON.parse(fs.readFileSync('data/zoning/climate-overrides.json','utf8'));
const reviewed=JSON.parse(fs.readFileSync('data/zoning/theoretical-adjustments.json','utf8'));
const shared={
 china:{title:'中国政府网. 气候[EB/OL]. 2014（中央政府驻港联络办转载）',url:'https://www.locpg.gov.cn/zggq/2014-01/04/c_125956314.htm'},
 belts:{title:'中国地图出版集团. 气候和自然带分布模式图[图]',url:'https://www.sinomaps.com/files/head/3-151111110F4.pdf#page=4'},
 hk:{title:'香港天文台. 香港的气候[EB/OL]',url:'https://www.hko.gov.hk/sc/cis/climahk.htm'},
 mo:{title:'国务院港澳事务办公室. 地理环境和人口：澳门气候[EB/OL]. 2026',url:'https://www.hmo.gov.cn/2026/08/27/ARTIVqDjqzDYO7PXqK3RKcih260827.shtml'},
 sh:{title:'上海市人民政府新闻办公室. 上海概览2025：气候[M/OL]',url:'https://www.shanghai.gov.cn/shanghai/newshanghai/shgl2025.pdf#page=6'},
 hb:{title:'青海省海北州建筑物空间分布数据研发（2020）：研究区概况[J]. 全球变化数据学报, 2022',url:'https://geodoi.ac.cn/DOIPaper/HTML/2022139404/202204139415.html'}
};
shared.natural={title:'赵松乔. 中国综合自然地理区划的一个新方案[J]. 地理学报, 1983, 38(1): 1–10. DOI: 10.11821/xb198301001',url:'https://www.geog.com.cn/CN/10.11821/xb198301001'};
function anchor(r){const code=String(r.code);if(reviewed[code]?.reference)return {text:reviewed[code].description||reviewed[code].climate,source:reviewed[code].reference,scope:r.name};
 if(/^(11|12|50)/.test(code)&&!code.endsWith('0000')){const parent=regions.find(p=>String(p.code)===code.slice(0,2)+'0000'),a=anchor(parent);return {...a,scope:parent.name+'区域'};}
 if(code==='460300'){const o=overrides[code];return {text:o.text,source:{title:o.title,url:o.url},scope:r.name};}
 if(code.startsWith('46'))return {text:'海南岛属热带季风海洋性气候。',source:{title:'海南省人民政府. 海南省概况：气候（商务部转载）',url:'https://fdi.mofcom.gov.cn/resource/pdf/2020/10/21/500426a68f8a4346a2bf69f16298aa9f.pdf#page=4'},scope:'海南岛区域'};if(overrides[code]){const o=overrides[code];return {text:o.text,source:{title:o.title,url:o.url},scope:r.name};}
 if(code.startsWith('81'))return {text:'香港位于亚热带，受冬夏季风影响，夏季炎热潮湿，冬季较干燥。',source:shared.hk,scope:'香港区域'};
 if(code.startsWith('82'))return {text:'澳门位于亚热带，属海洋性季风气候，夏季湿热多雨，冬季冷凉较干。',source:shared.mo,scope:'澳门区域'};
 if(code.startsWith('31'))return {text:'上海属北亚热带季风性气候。',source:shared.sh,scope:'上海区域'};
 if(code==='632200')return {text:'海北州位于青藏高原东北部，属于高原大陆性气候。',source:shared.hb,scope:r.name};
 if(curatedSources[code])return curatedSources[code];
 const list=candidates.get(code),alias=r.name.replace(/(?:布依族|苗族|土家族|傣族|景颇族|壮族|羌族|哈尼族|彝族|蒙古族|蒙古|藏族|回族|白族|傈僳族|侗族|黎族)/g,'').replace(/(?:自治州|自治区|自治县|特别行政区|地区|市|区|县|盟|省)$/,'');
 const c=[...(list?.selected||[]),...(list?.candidates||[])].find(c=>c.key==='climate'&&classify(c.text,code).climate&&(c.text.includes(alias)||(c.source.title.includes(alias)&&/概况|地理|气候|城市介绍|自然/.test(c.source.title)))&&!/品牌|保护区|项目|工程|公园|全省70%/.test(c.text));return c?{text:c.text,source:c.source,scope:r.name}:null;
}
function classify(text,code=''){
 // 仅分析气候类型的短语，不把冬季干旱等季节特征当作干湿分区。
 const type=text.match(/(?:属于|气候属|属|气候为|类型为)([^，。；：]{2,55}?气候(?:区|带)?)/)?.[1]||text.match(/(?:寒温带|中温带|暖温带|亚热带|热带|温带|高原|大陆性|海洋性)[^，。；：]{0,55}?气候/)?.[0];
 const transition=/过渡|分别|跨|并存|南部|北部/.test(text)&&/亚热带/.test(text)&&/暖温带/.test(text);
 const original=text;text=type||text;
 if(!/温带|热带/.test(text)){const heat=original.match(/寒温带|中温带|暖温带|亚热带|(?<!亚)热带/g);if(heat)text+=' '+[...new Set(heat)].join(' ');else if(/温带/.test(original))text+=' 温带';}
 if(!/温带|热带|高原|高寒/.test(text)&&/^(15|64|65)/.test(code)&&/大陆|荒漠|干旱/.test(text))text+=' 温带大陆性气候';
 if(transition)text+=' 暖温带与亚热带季风过渡';

 const sub=/亚热带/.test(text),trop=/(?<!亚)热带/.test(text.replace(/亚热带/g,'')),alpine=/高原|高寒/.test(text)&&!sub&&!trop,temperate=/暖温带|中温带|寒温带|(?<!亚)温带|温带/.test(text);
 const thermal=[];if(/寒温带/.test(text))thermal.push('寒温带');if(/中温带/.test(text))thermal.push('中温带');if(/暖温带/.test(text))thermal.push('暖温带');if(sub)thermal.push('亚热带');if(trop)thermal.push('热带');if(alpine)thermal.push('高原／山地垂直地带');
 const climates=[];if(sub)climates.push('亚热带季风气候');if(sub&&/暖温带/.test(text))climates.push('温带季风气候');if(trop)climates.push('热带季风气候');if(temperate&&!sub&&!trop&&!alpine)climates.push(/季风/.test(text)?'温带季风气候':'温带大陆性气候');if(alpine)climates.push('高原山地气候');if(!climates.length&&/季风/.test(text))climates.push('温带季风气候');
 const humidity=[];if(/半干旱/.test(text))humidity.push('半干旱');if(/半湿润|亚湿润/.test(text))humidity.push('半湿润');if(/湿润/.test(text.replace(/半湿润|亚湿润/g,'')))humidity.push('湿润');if(/干旱/.test(text.replace(/半干旱/g,'')))humidity.push('干旱');
 if(!humidity.length){if(sub||trop)humidity.push('湿润型背景');else if(alpine)humidity.push('山地干湿差异显著');else if(climates.includes('温带季风气候'))humidity.push('湿润—半湿润型背景');else if(climates.includes('温带大陆性气候'))humidity.push('干旱—半干旱型背景');}
 if(!thermal.length&&temperate)thermal.push('温带');if(!thermal.length&&/季风/.test(text))thermal.push('温带');
 const belts=[];if(sub)belts.push('亚热带常绿阔叶林带');if(trop)belts.push('热带季雨林带');if(!sub&&!trop&&!alpine&&climates.includes('温带季风气候'))belts.push(/寒温带/.test(text)?'寒温带针叶林带':'温带落叶阔叶林带');
 if(!sub&&!trop&&!alpine&&climates.includes('温带大陆性气候')){if(humidity.includes('干旱'))belts.push('温带荒漠带');if(humidity.includes('半干旱'))belts.push('温带草原带');if(!belts.length)belts.push('温带草原—荒漠带');}
 if(alpine)belts.push('山地垂直自然带');
 const natural=alpine?'高原／山地地带性背景':climates.includes('温带大陆性气候')?'内陆干旱、半干旱地带背景':'东部季风地带背景';
 return {climate:[...new Set(climates)].join('／'),thermal:[...new Set(thermal)].join('／'),moisture:[...new Set(humidity)].join('—'),vegetation:[...new Set(belts)].join('／'),naturalRegion:natural};
}

function macroRegion(code,climate){
 if(/^(54|63)/.test(code))return '青藏高寒区';
 if(code.startsWith('65'))return '西北干旱半干旱区';
 if(code.startsWith('15'))return ['150000','150400','150500','150700','152200'].includes(code)?'东部季风区—西北干旱半干旱区过渡':'西北干旱半干旱区';
 if(code.startsWith('64'))return code==='640400'?'东部季风区—西北干旱半干旱区过渡':'西北干旱半干旱区';
 if(code.startsWith('62')){if(code==='620000')return '东部季风区、西北干旱半干旱区与青藏高寒区交汇';if(code==='623000')return '青藏高寒区—东部季风区过渡';if(['620200','620300','620600','620700','620900'].includes(code))return '西北干旱半干旱区';if(['620100','620400','622900'].includes(code))return '东部季风区—西北干旱半干旱区过渡';}
 if(['510000','513200','513300','513400','530000','533400'].includes(code))return '东部季风区—青藏高寒区过渡';
 return '东部季风区';
}
function applyTeachingDetails(code,fields,description){
 fields.naturalRegion=macroRegion(code,fields.climate);
 // 教材气候类型按宏观区域表达；大陆性季风仍属于季风气候。
 if(fields.climate==='温带大陆性气候'&&!/^(15|62|64|65)/.test(code))fields.climate='温带季风气候';
 if(/^(15|64|65)/.test(code)&&fields.climate==='温带季风气候'&&!['150400','150500','150700','152200'].includes(code))fields.climate='温带大陆性气候（季风影响存在区域差异）';
 if(code.startsWith('23')&&code!=='230000'){fields.thermal=code==='232700'?'寒温带—中温带过渡':'中温带';}
 if(fields.moisture.includes('型背景'))fields.moisture=fields.climate.includes('亚热带')||fields.climate.replace(/亚热带/g,'').includes('热带')?'湿润型背景':fields.climate.includes('温带大陆')?'干旱—半干旱型背景':'湿润—半湿润型背景';
 const belt=[];
 if(fields.climate.includes('亚热带'))belt.push('亚热带常绿阔叶林带');
 if(fields.climate.replace(/亚热带/g,'').includes('热带'))belt.push('热带季雨林带');
 if(fields.climate.includes('温带季风'))belt.push(fields.moisture==='半干旱'?'温带草原带':fields.moisture==='干旱'?'温带荒漠带':fields.thermal==='寒温带'?'寒温带针叶林带':fields.thermal==='中温带'?'温带针阔叶混交林带':'温带落叶阔叶林带');
 if(fields.climate.includes('温带大陆')){if(fields.moisture==='干旱')belt.push('温带荒漠带');else if(fields.moisture==='半干旱')belt.push('温带草原带');else if(fields.moisture.includes('半湿润')||fields.moisture.includes('湿润'))belt.push('温带森林—草原过渡带');else belt.push('温带草原—荒漠过渡带');}
 if(fields.climate.includes('高原山地'))belt.push(/^(54|63)/.test(code)?'高寒草甸—草原—高山荒漠带谱':'山地森林—高山草甸—冰雪垂直带谱');
 fields.vegetation=[...new Set(belt)].join('／');
 const impacts=[];if(fields.climate.includes('亚热带'))impacts.push('雨热同期，热量较充足，对应常绿阔叶林地带');else if(fields.climate.includes('热带'))impacts.push('全年热量充足，干湿季节变化影响植物生长节律');else if(fields.climate.includes('温带季风'))impacts.push('夏季水热配合较好，冬季低温使生长具有季节性');
 if(fields.climate.includes('温带大陆'))impacts.push('水分限制较明显，随干湿条件形成草原与荒漠的地带差异');if(fields.climate.includes('高原山地'))impacts.push('海拔制约热量条件，自然带随高度发生垂直更替');fields.ecologicalContext=impacts.join('；');
 if(/立体|垂直/.test(description)&&!fields.climate.includes('高原山地'))fields.zonality='山地垂直地带性与纬度地带性相叠加';
 return fields;
}

const out={},missing=[];
for(const r of regions){const code=String(r.code),a=anchor(r);if(!a){missing.push({code:r.code,name:r.name,reason:'缺少气候来源'});continue;}
 const specific=reviewed[code]||{}, seed={...classify(a.text,code),...Object.fromEntries(Object.entries(specific).filter(([k])=>['climate','thermal','moisture'].includes(k)))};
 const fields=applyTeachingDetails(code,seed,a.text);
 Object.assign(fields,Object.fromEntries(Object.entries(specific).filter(([k])=>['climate','thermal','moisture','vegetation','naturalRegion','ecologicalContext','zonality'].includes(k))));
 // “大陆性半干旱”是水分背景，不等同于城市全年受单一植被带覆盖。
 if(fields.climate==='温带季风气候'&&fields.thermal==='温带')fields.vegetation='温带森林地带（含针阔混交林、落叶阔叶林的区域差异）';
 if(['130700','130800','610800'].includes(code))fields.naturalRegion='东部季风区—西北干旱半干旱区过渡';
 if(/^(54|63)/.test(code)&&!specific.thermal)fields.thermal='青藏高原区';
 if(Object.values(fields).some(v=>!v))missing.push({code:r.code,name:r.name,reason:'分类未完整',text:a.text,fields});
 out[r.code]={name:r.name,...fields,scope:a.scope,climateDescription:a.text,reference:a.source,theoryReferences:[shared.china,shared.belts,shared.natural,...(code.startsWith('23')?[{title:'国家林业和草原局. 关于造林区域划分与黑龙江中温带区域的提案复文[EB/OL]. 2021',url:'https://www.forestry.gov.cn/c/www/gkjyfw/96441.jhtml'}]:[])],basis:'教材尺度的区域背景概括。气候与热量、水分描述参照地区资料；理论自然带按教材地带性关系整理，不代表实际植被覆盖或精确区划叠加。未使用页面逐年温雨数据分类。'};
}
fs.mkdirSync('reports',{recursive:true});
fs.writeFileSync('reports/theoretical-background-draft.json',JSON.stringify(out,null,2));
fs.writeFileSync('reports/theoretical-background-audit.json',JSON.stringify({total:regions.length,records:Object.keys(out).length,missing},null,2));
console.log(JSON.stringify({total:regions.length,records:Object.keys(out).length,missing}));
if(process.argv.includes('--publish')){
 if(missing.length||Object.keys(out).length!==509)throw Error('背景资料未完整，停止导出');
 const published=Object.fromEntries(Object.entries(out).map(([code,{climateDescription,basis,...record}])=>{
  const ref=record.reference;
  // 不把 PDF 解析乱码伪装成论文题名；此时明确标为原站公开资料。
  if(!ref.title||/<4D|<453|^#|�|ï¼|^[^\u4e00-\u9fff]*$|^—/.test(ref.title)||ref.title.length>85){record.reference={...ref,title:`${record.name}自然环境资料[EB/OL]（${new URL(ref.url).hostname}公开文档）`};}
  return [code,record];
 }));
 const metadata={scope:'34个省级地区与475个市级展示单元；教材尺度的理论地理背景',method:'地区气候资料结合教材地带性关系作概括；跨区并列，山地保留垂直差异。理论自然带为类型对应，不表示实际植被覆盖，亦非精确区划边界叠加。未用项目逐年温雨值判定。',updated:'2026-12-06',fields:{climate:'资料描述的气候类型或教材层级概括',thermal:'资料支持的热量带或山地热量背景',moisture:'水分背景概括；带“型背景”等字样的条目不是精确干湿区边界归属',vegetation:'理论地带性自然带对应',naturalRegion:'三大自然区背景及其过渡',ecologicalContext:'依据教材水热与自然带关系作的解释'}};
 fs.writeFileSync('data/zoning/region-zones.json',JSON.stringify({metadata,regions:published},null,2)+'\n');
 fs.writeFileSync('data/zoning/region-zones.js','// 地理背景静态资料；生成依据及口径见同目录 region-zones.json。\nwindow.ATLAS_ZONING = '+JSON.stringify(published)+';\n');
 console.log('已导出教材尺度背景：'+Object.keys(published).length+'个地区');
}

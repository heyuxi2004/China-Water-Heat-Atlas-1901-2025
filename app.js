(() => {
  'use strict';

  const NS = 'http://www.w3.org/2000/svg';
  const COLORS = ['#e4ece6', '#c6ded6', '#9bcbbf', '#6cafa9', '#368f9a', '#176d83', '#154c69'];
  const BREAKS = [300, 500, 700, 1000, 1400, 1800];
  const START_YEAR = 1901;
  const FALLBACK_END_YEAR = 2025;
  const LANDMARKS = {
    '110000':['北京','故宫','Forbidden City Beijing'], '120000':['天津','天津之眼','Tianjin Eye'],
    '130000':['石家庄','河北博物院','Hebei Museum Shijiazhuang'], '140000':['太原','晋祠','Jinci Temple Taiyuan'],
    '150000':['呼和浩特','大召寺','Dazhao Temple Hohhot'], '210000':['沈阳','沈阳故宫','Mukden Palace Shenyang'],
    '220000':['长春','伪满皇宫博物院','Puppet Emperor Palace Changchun'], '230000':['哈尔滨','圣索菲亚教堂','Saint Sophia Cathedral Harbin'],
    '310000':['上海','东方明珠','Oriental Pearl Tower Shanghai'], '320000':['南京','中山陵','Sun Yat-sen Mausoleum Nanjing'],
    '330000':['杭州','西湖','West Lake Hangzhou'], '340000':['合肥','包公园','Baohe Park Hefei'],
    '350000':['福州','三坊七巷','Three Lanes and Seven Alleys Fuzhou'], '360000':['南昌','滕王阁','Tengwang Pavilion Nanchang'],
    '370000':['济南','趵突泉','Baotu Spring Jinan'], '410000':['郑州','河南博物院','Henan Museum Zhengzhou'],
    '420000':['武汉','黄鹤楼','Yellow Crane Tower Wuhan'], '430000':['长沙','岳麓书院','Yuelu Academy Changsha'],
    '440000':['广州','广州塔','Canton Tower Guangzhou'], '450000':['南宁','青秀山','Qingxiu Mountain Nanning'],
    '460000':['海口','骑楼老街','Qilou Old Street Haikou'], '500000':['重庆','洪崖洞','Hongya Cave Chongqing'],
    '510000':['成都','武侯祠','Wuhou Shrine Chengdu'], '520000':['贵阳','甲秀楼','Jiaxiu Tower Guiyang'],
    '530000':['昆明','翠湖','Green Lake Park Kunming'], '540000':['拉萨','布达拉宫','Potala Palace Lhasa'],
    '610000':['西安','大雁塔','Giant Wild Goose Pagoda Xi an'], '620000':['兰州','中山桥','Zhongshan Bridge Lanzhou'],
    '630000':['西宁','塔尔寺','Kumbum Monastery Xining'], '640000':['银川','鼓楼','Yinchuan Drum Tower'],
    '650000':['乌鲁木齐','新疆国际大巴扎','Xinjiang International Grand Bazaar Urumqi'],
    '710000':['台北','台北 101','Taipei 101'], '810000':['香港','太平山顶','Victoria Peak Hong Kong'],
    '820000':['澳门','大三巴牌坊','Ruins of St Paul Macau']
  };

  const $ = (id) => document.getElementById(id);
  const state = {provinces:[], subregions:[], sea:null, stats:null, latest:FALLBACK_END_YEAR,
    provinceByCode:new Map(), childByCode:new Map(), dataProvince:new Map(), dataChild:new Map(),
    mapProvince:null, selected:null, hovered:null, mapYear:FALLBACK_END_YEAR, transform:null, photoMeta:new Map(),
    query:{province:'',child:'',year:''}, tier:'province', page:0};
  const photoCache = new Map();
  const prefetchedPhotos = new Map();
  function prefetchPhotos(features) {
    for (const feature of features) {
      const code=String(feature.properties.code), photo=state.photoMeta.get(code);
      if (!photo?.file || prefetchedPhotos.has(code)) continue;
      const img=new Image();
      img.decoding='async';
      img.src=photo.file;
      prefetchedPhotos.set(code,img);
    }
  }
  let hoverTimer = null;

  function svg(name, attrs={}) { const node=document.createElementNS(NS,name); for(const [key,value] of Object.entries(attrs)) node.setAttribute(key,String(value)); return node; }
  function node(name,text,cls) { const element=document.createElement(name); if(cls) element.className=cls; if(text!==undefined) element.textContent=text; return element; }
  function clear(element) { for(const chart of element.querySelectorAll('.trend-chart'))chart._resizeObserver?.disconnect();element.replaceChildren(); }
  function number(value) { return value===null || !Number.isFinite(value) ? '暂无可用数据' : `${value.toLocaleString('zh-CN',{minimumFractionDigits:2,maximumFractionDigits:2})} mm/年`; }
  function pointEach(geometry, callback) { const walk=(part) => { if(typeof part[0]==='number'){callback(part);return;} for(const item of part) walk(item); }; walk(geometry.coordinates); }
  function sourceFeature(map,code) { return map.get(String(code)) || null; }
  function annual(record,year) { const entry=record?.annual?.[String(year)]; const value=entry?.precipitation_mm; return {value:typeof value==='number' && Number.isFinite(value)?value:null,coverage:typeof entry?.coverage==='number'?entry.coverage:null,quality:entry?.data_quality||null}; }
  function coverageLabel(value) {const pct=value*100;return Math.abs(pct-Math.round(pct))<0.005?String(Math.round(pct)):pct.toFixed(2);}
  function qualityNote(item,isProvince=false) {if(item.value===null)return '该年暂无可用降水数据。';if(item.coverage===null||item.coverage>=1)return '';const estimate=item.quality==='grid_sample_estimate';return isProvince?(estimate?'仅依据有数据格网估计，不能视为完整省域平均。':'部分格网无有效值，结果依据有值格网计算。'):`有效格网覆盖率 ${coverageLabel(item.coverage)}%；${estimate?'仅依据有数据格网估计，不能视为完整地区平均。':'部分格网无有效值，结果依据有值格网计算。'}`;}
  function resultCell(record,year,isProvince) {const item=annual(record,year),note=qualityNote(item,isProvince);return {text:`${number(item.value)}${note?' *':''}`,title:note};}
  function appendQualityKey(body,records,year,isProvince) {const affected=records.some(record=>year?Boolean(qualityNote(annual(record,year),isProvince)):Object.keys(record.annual||{}).some(y=>Boolean(qualityNote(annual(record,y),isProvince))));if(affected)body.append(node('p','* 该值涉及部分无效格网；选择具体地区和年份可查看说明。','result-quality-note'));}
  function comparisonCard(record,year) {const values=[];for(let y=START_YEAR;y<=state.latest;y++){const value=annual(record,y).value;if(value!==null)values.push(value);}const current=annual(record,year).value;if(current===null||!values.length)return null;const mean=values.reduce((sum,value)=>sum+value,0)/values.length,delta=current-mean;const card=node('div',undefined,'comparison-card');card.append(node('strong',`${year} 年与本地多年平均相比`));card.append(node('p',`多年平均 ${mean.toFixed(2)} mm/年（${values.length} 个有值年份）；${year} 年${delta>=0?'偏多':'偏少'} ${Math.abs(delta).toFixed(2)} mm，约 ${Math.abs(delta/mean*100).toFixed(1)}%。`));return card;}
  function multiYearMeanCard(record) {const values=[];for(let year=START_YEAR;year<=state.latest;year++){const value=annual(record,year).value;if(value!==null)values.push(value);}if(!values.length)return null;const mean=values.reduce((sum,value)=>sum+value,0)/values.length;const card=node('div',undefined,'single-result');card.append(node('small',`${START_YEAR}—${state.latest} 年多年平均`));card.append(node('strong',`${mean.toFixed(2)} mm/年`));card.append(node('small',`${values.length} 个有值年份`));return card;}
  function classify(value) { if(value===null) return -1; return BREAKS.findIndex(bound=>value<bound) === -1 ? COLORS.length-1 : BREAKS.findIndex(bound=>value<bound); }
  function color(value) { const idx=classify(value); return idx<0?'#d9dfd9':COLORS[idx]; }
  function regionRecord(code) { return state.dataProvince.get(String(code)) || state.dataChild.get(String(code)) || null; }
  function regionFeature(code) { return state.provinceByCode.get(String(code)) || state.childByCode.get(String(code)) || null; }

  const rad=Math.PI/180;
  const p1=25*rad,p2=47*rad,p0=35*rad,l0=105*rad;
  const n=.5*(Math.sin(p1)+Math.sin(p2));
  const c=Math.cos(p1)**2+2*n*Math.sin(p1);
  const rho0=Math.sqrt(c-2*n*Math.sin(p0))/n;
  function projectRaw(lon,lat) { const r=Math.sqrt(Math.max(0,c-2*n*Math.sin(lat*rad)))/n; const theta=n*(lon*rad-l0); return [r*Math.sin(theta),rho0-r*Math.cos(theta)]; }
  function fit(features,box) { let minX=Infinity,minY=Infinity,maxX=-Infinity,maxY=-Infinity; for(const feature of features) pointEach(feature.geometry,([lon,lat])=>{const [x,y]=projectRaw(lon,lat);minX=Math.min(x,minX);maxX=Math.max(x,maxX);minY=Math.min(-y,minY);maxY=Math.max(-y,maxY);}); const scale=Math.min(box.w/(maxX-minX),box.h/(maxY-minY)); return {scale, ox:box.x+(box.w-(maxX-minX)*scale)/2-minX*scale, oy:box.y+(box.h-(maxY-minY)*scale)/2-minY*scale}; }
  function mapPoint(lon,lat,t) { const [x,y]=projectRaw(lon,lat); return [x*t.scale+t.ox,-y*t.scale+t.oy]; }
  function pathGeometry(geometry,t,point=mapPoint) { const polygons=geometry.type==='Polygon'?[geometry.coordinates]:geometry.coordinates; let d=''; for(const polygon of polygons) for(const ring of polygon) { ring.forEach(([lon,lat],index)=>{const [x,y]=point(lon,lat,t); d+=`${index?'L':'M'}${x.toFixed(2)},${y.toFixed(2)}`;}); d+='Z'; } return d; }
  function boundsCenter(geometry) { let x0=Infinity,x1=-Infinity,y0=Infinity,y1=-Infinity;pointEach(geometry,([x,y])=>{x0=Math.min(x0,x);x1=Math.max(x1,x);y0=Math.min(y0,y);y1=Math.max(y1,y)});return [(x0+x1)/2,(y0+y1)/2]; }

  async function fetchJson(url,required=false) { if(window.ATLAS_DATA && Object.hasOwn(window.ATLAS_DATA,url))return window.ATLAS_DATA[url]; try { const response=await fetch(url); if(!response.ok) throw new Error(`${response.status}`); return await response.json(); } catch(error) { if(required) throw new Error(`无法载入 ${url}：${error.message}`); return null; } }
  async function load() {
    try {
      const [provinces,subregions,raw,status,photos]=await Promise.all([
        fetchJson('./data/boundaries/provinces.geojson',true),
        fetchJson('./data/boundaries/subregions.geojson',true),
        fetchJson('./data/boundaries/raw-datav/100000_full.json',true),
        fetchJson('./data/processed/status.json',true),
        fetchJson('./assets/photos/manifest.json')
      ]);
      const stats=status.available?await fetchJson('./data/processed/rainfall_admin.json',true):null;
      state.provinces=provinces.features; state.subregions=subregions.features;
      state.sea=raw.features.find(feature=>String(feature.properties?.adcode)==='100000_JD') || null;
      state.provinceByCode=new Map(state.provinces.map(feature=>[String(feature.properties.code),feature]));
      state.childByCode=new Map(state.subregions.map(feature=>[String(feature.properties.code),feature]));
      state.photoMeta=new Map((Array.isArray(photos)?photos:[]).map(photo=>[String(photo.code),photo]));
      if(stats && Array.isArray(stats.provinces) && Array.isArray(stats.subregions)) {
        state.stats=stats; state.dataProvince=new Map(stats.provinces.map(record=>[String(record.code),record]));
        state.dataChild=new Map(stats.subregions.map(record=>[String(record.code),record]));
        const years=Object.keys(stats.provinces[0]?.annual || {}).map(Number).filter(Number.isInteger);
        if(years.length) state.latest=Math.max(...years);
        $('data-status').textContent=`真实降水数据已载入 · ${Math.min(...years)}—${state.latest}`;
        $('data-status').classList.add('ready');
      } else $('data-status').textContent='边界已载入 · 降水统计待你运行脚本生成';
      state.mapYear=state.latest;
      $('header-year').textContent=`${START_YEAR}—${state.latest}`;
      setupSelectors(); renderLegend(); renderMap(); renderResults();
    } catch(error) { $('data-status').textContent=error.message; $('map-empty').hidden=false; }
  }

  function setupSelectors() {
    const province=$('province-select'),year=$('year-select');
    for(const feature of state.provinces) province.add(new Option(feature.properties.name,feature.properties.code));
    for(let y=state.latest;y>=START_YEAR;y--) year.add(new Option(`${y} 年`,String(y)));
    province.addEventListener('change',()=>{const child=$('subregion-select');clear(child);child.add(new Option('不限下一级',''));const matches=state.subregions.filter(f=>String(f.properties.parent_code)===province.value);for(const feature of matches) child.add(new Option(feature.properties.name,feature.properties.code));child.disabled=!province.value || matches.length===0;});
    $('query-form').addEventListener('submit',event=>{event.preventDefault();state.query={province:province.value,child:$('subregion-select').value,year:year.value};state.tier='province';state.page=0;state.mapYear=Number(year.value)||state.latest;state.mapProvince=province.value||null;state.selected=state.query.child||state.query.province||null;renderMap();renderDetail();renderResults();$('results').scrollIntoView({behavior:'smooth',block:'start'});});
  }

  function renderLegend() {const scale=$('legend-scale');clear(scale);const ranges=['<300','300–499','500–699','700–999','1000–1399','1400–1799','≥1800'];COLORS.forEach((fill,index)=>{const bin=node('div',undefined,'legend-bin');bin.style.background=fill;bin.title=`${ranges[index]} mm/年`;if(index===0||index===3||index===6)bin.append(node('span',ranges[index]));scale.append(bin);});}
  function drawGraticule(t) {const group=$('graticule');clear(group);if(state.mapProvince) return;for(const lon of [80,90,100,110,120,130]){let d='';for(let lat=18;lat<=54;lat+=2){const [x,y]=mapPoint(lon,lat,t);d+=`${lat===18?'M':'L'}${x.toFixed(1)},${y.toFixed(1)}`;}group.append(svg('path',{d}));}for(const lat of [20,30,40,50]){let d='';for(let lon=75;lon<=134;lon+=2){const [x,y]=mapPoint(lon,lat,t);d+=`${lon===75?'M':'L'}${x.toFixed(1)},${y.toFixed(1)}`;}group.append(svg('path',{d}));}}
  function drawScale(t) {const group=$('map-scale');clear(group);const km=state.mapProvince?100:500;const width=Math.max(24,km*t.scale/6371);group.append(svg('path',{d:`M55,637 L55,646 L${(55+width).toFixed(1)},646 L${(55+width).toFixed(1)},637`}));const label=svg('text',{x:55,y:631});label.textContent=`${km} km`;group.append(label);}
  function drawSouthSea(t) {const group=$('south-sea-main');clear(group);if(state.mapProvince||!state.sea)return;group.append(svg('path',{d:pathGeometry(state.sea.geometry,t),class:'sea-boundary','fill-rule':'evenodd'}));for(const feature of state.provinces){const polygons=feature.geometry.type==='Polygon'?[feature.geometry.coordinates]:feature.geometry.coordinates;const islands=polygons.filter(polygon=>polygon[0].every(point=>point[1]<18));if(islands.length)group.append(svg('path',{d:pathGeometry({type:'MultiPolygon',coordinates:islands},t),class:'sea-islands','fill-rule':'evenodd'}));}const [x,y]=mapPoint(113.5,17.5,t);const label=svg('text',{x:x.toFixed(1),y:y.toFixed(1)});label.textContent='南海诸岛';group.append(label);}
  function drawSea() {
    const group=$('scs-features');clear(group);
    $('sea-inset-svg').style.display=state.mapProvince?'none':'';
    if(!state.sea)return;
    let minX=Infinity,minY=Infinity,maxX=-Infinity,maxY=-Infinity;
    pointEach(state.sea.geometry,([x,y])=>{minX=Math.min(minX,x);maxX=Math.max(maxX,x);minY=Math.min(minY,y);maxY=Math.max(maxY,y)});
    const s=Math.min(185/(maxX-minX),145/(maxY-minY));
    const point=(lon,lat)=>[900-(maxX-minX)*s/2+(lon-minX)*s,645-(lat-minY)*s];
    group.append(svg('path',{d:pathGeometry(state.sea.geometry,null,point),'fill-rule':'evenodd'}));
    const clip=svg('clipPath',{id:'sea-land-clip'});
    clip.append(svg('rect',{x:793,y:497,width:214,height:162}));
    group.append(clip);
    const land=svg('g',{'clip-path':'url(#sea-land-clip)',class:'sea-inset-land'});
    for(const f of state.provinces){
      let visible=false;
      pointEach(f.geometry,([lon,lat])=>{if(lon>=minX&&lon<=maxX&&lat>=18&&lat<=25)visible=true;});
      if(visible)land.append(svg('path',{d:pathGeometry(f.geometry,null,point),'fill-rule':'evenodd'}));
    }
    group.append(land);
    for(const f of state.provinces){const polys=f.geometry.type==='Polygon'?[f.geometry.coordinates]:f.geometry.coordinates;const south=polys.filter(p=>p[0].every(p=>p[1]<18));if(south.length)group.append(svg('path',{d:pathGeometry({type:'MultiPolygon',coordinates:south},null,point),'fill-rule':'evenodd'}));}
  }
  function drawRequiredLabels(t) {if(state.mapProvince)return;const labels=$('map-labels');for(const [name,lon,lat,dx,dy] of [['香港',114.17,22.30,8,-5],['澳门',113.55,22.20,-8,14],['钓鱼岛',123+28.4/60,25+44.6/60,12,-11],['赤尾屿',124+33.5/60,25+55.3/60,12,16]]){const [x,y]=mapPoint(lon,lat,t);const dot=svg('circle',{cx:x.toFixed(1),cy:y.toFixed(1),r:2.5,class:'required-island-dot'});labels.append(dot);const label=svg('text',{x:(x+dx).toFixed(1),y:(y+dy).toFixed(1),'text-anchor':dx<0?'end':'start',class:'required-map-label'});label.textContent=name;labels.append(label);}}
  function showTooltip(event,feature,level) {const name=feature.properties.name,code=String(feature.properties.code);const latest=annual(level==='province'?state.dataProvince.get(code):state.dataChild.get(code),state.latest);const tooltip=$('map-tooltip');clear(tooltip);tooltip.append(node('strong',name));tooltip.append(node('div',`${state.latest} 年：${number(latest.value)}`));if(state.mapYear!==state.latest){const selected=annual(regionRecord(code),state.mapYear);tooltip.append(node('small',`${state.mapYear} 年：${number(selected.value)}`));}const quality=qualityNote(latest,level==='province');if(quality)tooltip.append(node('small',quality));tooltip.hidden=false;const area=$('map-wrap').getBoundingClientRect();tooltip.style.left=`${Math.min(Math.max(event.clientX-area.left+13,8),area.width-205)}px`;tooltip.style.top=`${Math.min(Math.max(event.clientY-area.top+13,8),area.height-105)}px`;}
  function paintFeature(path) {const active=path.dataset.code===state.hovered||path.dataset.code===state.selected;path.setAttribute('fill',active&&path.dataset.photoReady==='true'?`url(#map-photo-${path.dataset.code})`:path.dataset.baseFill);}
  function loadMapPhoto(path,code) {getPhoto(code).then(photo=>{if(!photo||!path.isConnected)return;let pattern=$(`map-photo-${code}`);if(!pattern){pattern=svg('pattern',{id:`map-photo-${code}`,patternUnits:'objectBoundingBox',patternContentUnits:'objectBoundingBox',width:1,height:1});pattern.append(svg('image',{href:photo.url,x:0,y:0,width:1,height:1,preserveAspectRatio:'xMidYMid slice'}));$('map-photo-defs').append(pattern);}path.dataset.photoReady='true';paintFeature(path);});}
  function hideTooltip() {state.hovered=null;$('map-tooltip').hidden=true;for(const path of $('map-features').querySelectorAll('.is-hovered')){path.classList.remove('is-hovered');paintFeature(path);}clearTimeout(hoverTimer);}
  function bindFeature(path,feature,level) {const code=String(feature.properties.code);path.setAttribute('tabindex','0');path.setAttribute('role','button');path.setAttribute('aria-label',`${feature.properties.name}，查看降水变化`);path.dataset.code=code;path.dataset.baseFill=path.getAttribute('fill');const enter=event=>{hideTooltip();state.hovered=code;path.classList.add('is-hovered');showTooltip(event,feature,level);hoverTimer=setTimeout(()=>loadMapPhoto(path,code),0);};path.addEventListener('pointerenter',enter);path.addEventListener('pointermove',event=>showTooltip(event,feature,level));path.addEventListener('pointerleave',hideTooltip);path.addEventListener('focus',()=>enter({clientX:260,clientY:240}));path.addEventListener('blur',hideTooltip);path.addEventListener('click',()=>{if(performance.now()<suppressMapClickUntil)return;hideTooltip();if(level==='province'){state.mapProvince=code;state.selected=code;}else state.selected=code;
    const provinceSelect=document.getElementById('province-select'),childSelect=document.getElementById('subregion-select'),yearSelect=document.getElementById('year-select');
    provinceSelect.value=level==='province'?code:String(feature.properties.parent_code);
    provinceSelect.dispatchEvent(new Event('change'));
    childSelect.value=level==='province'?'':code;
    yearSelect.value='';
    state.query={province:provinceSelect.value,child:childSelect.value,year:''};state.page=0;
    renderMap();renderDetail();renderResults();});path.addEventListener('keydown',event=>{if(event.key==='Enter'||event.key===' '){event.preventDefault();path.click();}});}
  function mainFeature(feature) {const geometry=feature.geometry;const polygons=geometry.type==='Polygon'?[geometry.coordinates]:geometry.coordinates;const north=polygons.filter(p=>p[0].some(point=>point[1]>=18));return north.length?{...feature,geometry:{type:'MultiPolygon',coordinates:north}}:feature;}
  function renderMap() {if(!state.provinces.length)return;resetCamera();hideTooltip();const child=state.mapProvince?state.subregions.filter(f=>String(f.properties.parent_code)===state.mapProvince):null;const original=child?.length?child:state.mapProvince?[sourceFeature(state.provinceByCode,state.mapProvince)].filter(Boolean):state.provinces;const features=original.map(mainFeature);prefetchPhotos(original);const level=child?.length?'child':'province';const mobile=window.matchMedia('(max-width:760px)').matches;const t=fit(features,state.mapProvince?{x:35,y:25,w:730,h:555}:{x:20,y:20,w:750,h:570});state.transform=t;const mapSvg=$('map-svg');mapSvg.setAttribute('viewBox','0 0 800 700');$('scs-inset').removeAttribute('transform');$('map-scale').removeAttribute('transform');const group=$('map-features'),labels=$('map-labels');clear(group);clear(labels);clear($('map-photo-defs'));drawGraticule(t);drawSouthSea(t);drawScale(t);drawSea();drawRequiredLabels(t);for(const feature of features){const code=String(feature.properties.code);const value=annual(level==='province'?state.dataProvince.get(code):state.dataChild.get(code),state.mapYear).value;const path=svg('path',{d:pathGeometry(feature.geometry,t),'fill-rule':'evenodd',fill:color(value)});if(code===state.selected)path.classList.add('is-selected');bindFeature(path,feature,level);group.append(path);if(code===state.selected)loadMapPhoto(path,code);if(level==='province'){const [lon,lat]=boundsCenter(feature.geometry);const [x,y]=mapPoint(lon,lat,t);if((feature.properties.name.length<6&&feature.geometry.coordinates.length>1)||code==='710000'){const label=svg('text',{x:x.toFixed(1),y:y.toFixed(1),'text-anchor':'middle'});label.textContent=feature.properties.name.replace(/(省|自治区|特别行政区)$/,'');labels.append(label);}}}if(!state.mapProvince){const [x,y]=mapPoint(121.53,25.03,t);const label=svg('text',{x:x.toFixed(1),y:y.toFixed(1),'text-anchor':'middle'});label.textContent='台北';labels.append(label);} $('back-map').hidden=!state.mapProvince;$('map-title').textContent=state.mapProvince?`${sourceFeature(state.provinceByCode,state.mapProvince)?.properties.name} · ${child?.length?'下一级区域':'省级资料（下一级边界暂缺）'}`:'全国降水分布';$('map-subtitle').textContent=`${state.mapYear} 年 · ${level==='province'?'省域':'地区'}平均年降水量`;}

  async function getPhoto(code) {if(photoCache.has(code))return photoCache.get(code);const local=state.photoMeta.get(code);if(!local)return null;const photo={url:local.file,title:local.title,city:local.city,landmark:local.landmark,page:local.source,artist:local.artist,license:local.license,licenseUrl:local.license_url};photoCache.set(code,photo);return photo;}
  async function showDetailPhoto(code) {const area=$('detail-photo'),caption=$('photo-caption');area.querySelector('img')?.remove();const fallback=area.querySelector('.photo-fallback');fallback.hidden=false;fallback.textContent='正在载入景点照片…';clear(caption);const photo=await getPhoto(String(code));if(state.selected!==code)return;if(!photo){fallback.textContent='该地区景点照片正在补充';return;}fallback.hidden=true;const img=node('img');img.alt=`${photo.city} · ${photo.landmark}`;img.src=photo.url;img.onerror=()=>{img.remove();fallback.hidden=false;fallback.textContent='景点照片暂不可用';clear(caption);};area.prepend(img);caption.append(node('span',`${photo.city} · ${photo.landmark}`));}
  function trendChart(record) {
    const entries=[];
    for(let year=START_YEAR;year<=state.latest;year++){
      const value=annual(record,year).value;
      if(value!==null)entries.push({year,value});
    }
    if(!entries.length)return null;
    const chart=svg('svg',{class:'trend-chart',role:'img','aria-label':'逐年平均年降水量变化曲线，横轴年份，纵轴毫米每年'});
    const values=entries.map(entry=>entry.value),min=Math.min(...values),max=Math.max(...values),span=Math.max(1,max-min);
    const draw=()=>{
      if(!chart.isConnected)return;
      const width=Math.max(250,Math.round(chart.getBoundingClientRect().width));
      const left=46,right=width-18;
      chart.setAttribute('viewBox',`0 0 ${width} 190`);
      clear(chart);
      const yUnit=svg('text',{x:4,y:14});yUnit.textContent='降水量（mm/年）';chart.append(yUnit);
      const xUnit=svg('text',{x:(left+right)/2,y:183,'text-anchor':'middle'});xUnit.textContent='年份（年）';chart.append(xUnit);
      for(let i=0;i<3;i++){
        const y=25+i*55;
        chart.append(svg('line',{x1:left,x2:right,y1:y,y2:y,class:'grid'}));
        const tick=svg('text',{x:4,y:y+3});tick.textContent=String(Math.round(max-i*span/2));chart.append(tick);
      }
      let d='',open=false;
      for(let year=START_YEAR;year<=state.latest;year++){
        const value=annual(record,year).value;
        if(value===null){open=false;continue;}
        const x=left+(year-START_YEAR)/Math.max(1,state.latest-START_YEAR)*(right-left),y=135-(value-min)/span*110;
        d+=`${open?'L':'M'}${x.toFixed(1)},${y.toFixed(1)}`;
        open=true;
      }
      chart.append(svg('path',{d,class:'trend'}));
      for(const year of [START_YEAR,Math.round((START_YEAR+state.latest)/2),state.latest]){
        const text=svg('text',{x:left+(year-START_YEAR)/Math.max(1,state.latest-START_YEAR)*(right-left),y:158,'text-anchor':'middle'});
        text.textContent=String(year);chart.append(text);
      }
    };
    const observer=new ResizeObserver(()=>{
      if(!chart.isConnected){observer.disconnect();return;}
      draw();
    });
    chart._resizeObserver=observer;
    observer.observe(chart);
    requestAnimationFrame(draw);
    return chart;
  }
  function renderDetail() {const body=$('detail-content');clear(body);const code=state.selected;if(!code){$('detail-title').textContent=`${state.latest} 年 · 地区档案`;$('detail-hint').textContent='点击地图中的地区，查看最近一年数值与百余年变化；筛选年份见下方检索。';$('detail-photo').querySelector('img')?.remove();$('detail-photo').querySelector('.photo-fallback').hidden=false;$('detail-photo').querySelector('.photo-fallback').textContent='在地图上选择一个地区';clear($('photo-caption'));const placeholder=node('div',undefined,'detail-placeholder');placeholder.append(node('span','↗'));placeholder.append(node('p','选择一片土地，查看逐年降水变化。'));body.append(placeholder);return;}const feature=regionFeature(code);if(!feature)return;const record=regionRecord(code),latest=annual(record,state.latest),isProvince=state.provinceByCode.has(code);$('detail-title').textContent=`${state.latest} 年 · ${feature.properties.name}`;$('detail-hint').textContent='';showDetailPhoto(code);const head=node('div',undefined,'detail-title');head.append(node('h4',feature.properties.name));head.append(node('span',isProvince?'省级地区':'下一级地区'));body.append(head);const metric=node('div',undefined,'metric');metric.append(node('small',`${state.latest} 年 · 最近一年`));metric.append(node('strong',number(latest.value)));const quality=qualityNote(latest,isProvince);if(quality)metric.append(node('small',quality));body.append(metric);const comparison=comparisonCard(record,state.latest);if(comparison)body.append(comparison);const extra=window.ATLAS_DATA?.['./data/processed/supplementary-observations.json']?.records?.find(r=>r.code===code&&r.year===state.latest);if(extra){const note=node('div',undefined,'empty-result');note.append(node('strong',`${extra.year} 年官方参考：${number(extra.precipitation_mm)}`));note.append(node('p',`${extra.metric}。来源：${extra.source}。此值单独展示，不拼接格网变化曲线。`));body.append(note);}if(isProvince&&state.mapProvince){const missing=state.subregions.filter(f=>String(f.properties.parent_code)===code&&annual(regionRecord(f.properties.code),state.latest).value===null);if(missing.length)body.append(node('p',`${state.latest} 年下一级缺测：${missing.map(f=>f.properties.name).join('、')}。`,'detail-note'));}body.append(node('p',`${START_YEAR}—${state.latest} 年降水变化`,'chart-title'));const chart=trendChart(record);if(chart)body.append(chart);else body.append(node('div','逐年统计尚未生成，或该地区没有足够有效格网。','empty-result'));if(code==='710000')body.append(node('p','台湾省保留在全国地图中；当前边界来源未提供省内下一级区域。','detail-note'));body.append(node('p','没有数据的年份在曲线中留空，不按零降水处理。','detail-note'));}

  function table(headers,rows,matrix=false) {const wrap=node('div',undefined,'result-table-wrap'),t=node('table',undefined,'result-table'),thead=node('thead'),tr=node('tr');for(const header of headers)tr.append(node('th',header));thead.append(tr);t.append(thead);const tbody=node('tbody');for(const row of rows){const line=node('tr');row.forEach((item,index)=>{const cell=node('td',matrix&&index>0?'':String(item.text??item),matrix&&index>0?'matrix-cell':'');if(matrix&&index>0){cell.style.background=item.value===null?'#d9dfd9':color(item.value);}if(item&&typeof item==='object'&&item.title)cell.title=item.title;line.append(cell);});tbody.append(line);}t.append(tbody);wrap.append(t);return wrap;}
  function addCsvButton(container) {if(!state.stats)return;const button=node('button','下载完整省级与下一级逐年数据 CSV','back-map');button.type='button';button.addEventListener('click',()=>{const rows=['level,code,name,parent_code,year,precipitation_mm,coverage'];for(const [level,records] of [['province',state.stats.provinces],['subregion',state.stats.subregions]])for(const rec of records)for(let year=START_YEAR;year<=state.latest;year++){const item=annual(rec,year);const safeName=String(rec.name).replaceAll('"','""');rows.push([level,rec.code,`"${safeName}"`,rec.parent_code||'',year,item.value??'',item.coverage??''].join(','));}const blob=new Blob(['\ufeff',rows.join('\r\n')],{type:'text/csv;charset=utf-8'});const url=URL.createObjectURL(blob),anchor=node('a');anchor.href=url;anchor.download='china_precipitation_1901_latest.csv';anchor.click();setTimeout(()=>URL.revokeObjectURL(url),1000);});container.append(button);}
  function tierControls(container) {const bar=node('div',undefined,'tier-controls');for(const [tier,label] of [['province',`省级 ${state.stats.provinces.length} 个`],['child',`下一级 ${state.stats.subregions.length} 个`]]){const button=node('button',label,'back-map');button.type='button';button.style.marginRight='8px';if(state.tier===tier)button.style.borderColor='#147c87';button.addEventListener('click',()=>{state.tier=tier;state.page=0;renderResults();});bar.append(button);}addCsvButton(bar);container.append(bar);}
  function renderResults() {const body=$('results-body');clear(body);const {province,child,year}=state.query,code=child||province,oneYear=Number(year);const feature=regionFeature(code),record=regionRecord(code);$('results-title').textContent=code?`${feature?.properties.name||'所选地区'} · ${year||'全部年份'}`:`全部地区 · ${year||'全部年份'}`;if(!state.stats){$('results-summary').textContent='真实降水统计尚未生成。地图边界和筛选可操作，数值将在你运行数据脚本后出现。';body.append(node('div','当前没有可展示的降水数值。请先运行数据处理脚本；本页不会用模拟数据填充。','empty-result'));return;}if(code&&year){const item=annual(record,oneYear);$('results-summary').textContent='';const card=node('div',undefined,'single-result');const value=node('strong',number(item.value));card.append(value);card.append(node('small',`${feature?.properties.name} · ${year} 年`));body.append(card);const note=qualityNote(item,state.provinceByCode.has(code));if(note)body.append(node('p',note,'result-quality-note'));const comparison=comparisonCard(record,oneYear);if(comparison)body.append(comparison);return;}if(code){$('results-summary').textContent=`${START_YEAR}—${state.latest} 年逐年记录，缺测保留为空。`;const meanCard=multiYearMeanCard(record);if(meanCard)body.append(meanCard);const chart=trendChart(record);if(chart)body.append(chart);const rows=[];for(let y=START_YEAR;y<=state.latest;y++)rows.push([y,resultCell(record,y,state.provinceByCode.has(code))]);body.append(table(['年份','平均年降水量'],rows));appendQualityKey(body,[record],null,state.provinceByCode.has(code));return;}tierControls(body);const records=state.tier==='province'?state.stats.provinces:state.stats.subregions;const pageSize=year?50:20,pageCount=Math.ceil(records.length/pageSize);state.page=Math.min(state.page,pageCount-1);const slice=records.slice(state.page*pageSize,(state.page+1)*pageSize);if(year){$('results-summary').textContent=`${year} 年 · ${state.tier==='province'?'省级':'下一级'}所有地区`;body.append(table(['地区','年降水量'],slice.map(rec=>[rec.name,resultCell(rec,oneYear,state.tier==='province')])));appendQualityKey(body,slice,oneYear,state.tier==='province');}else{$('results-summary').textContent='';const years=Array.from({length:state.latest-START_YEAR+1},(_,i)=>START_YEAR+i);body.append(table(['地区',...years.map(String)],slice.map(rec=>[rec.name,...years.map(y=>{const item=annual(rec,y);return {value:item.value,title:`${rec.name} · ${y} 年：${number(item.value)}${qualityNote(item,state.tier==='province')?'；'+qualityNote(item,state.tier==='province'):''}`};})]),true));appendQualityKey(body,slice,null,state.tier==='province');}if(pageCount>1){const paging=node('div',undefined,'paging');paging.style.marginTop='12px';const prev=node('button','上一页','back-map'),next=node('button','下一页','back-map');prev.disabled=state.page===0;next.disabled=state.page===pageCount-1;prev.onclick=()=>{state.page--;renderResults()};next.onclick=()=>{state.page++;renderResults()};paging.append(prev,node('span',` 第 ${state.page+1} / ${pageCount} 页 `),next);body.append(paging);}}

  const camera={zoom:1,x:0,y:0};
  let panStart=null,suppressMapClickUntil=0;
  function applyCamera() {const z=camera.zoom;$('map-camera').setAttribute('transform',`translate(${400*(1-z)+camera.x} ${320*(1-z)+camera.y}) scale(${z})`);$('zoom-label').textContent=`${Math.round(z*100)}%`;$('zoom-out').disabled=z<=1;$('zoom-in').disabled=z>=5;$('map-svg').classList.toggle('can-pan',z>1);$('map-svg').style.touchAction=z>1?'none':'pan-y';if(state.transform)drawScale({...state.transform,scale:state.transform.scale*z});}
  function resetCamera(){camera.zoom=1;camera.x=0;camera.y=0;panStart=null;applyCamera();}
  function zoomMap(factor){hideTooltip();camera.zoom=Math.min(5,Math.max(1,camera.zoom*factor));if(camera.zoom===1){camera.x=0;camera.y=0;}applyCamera();}
  $('zoom-in').addEventListener('click',()=>zoomMap(1.3));
  $('zoom-out').addEventListener('click',()=>zoomMap(1/1.3));
  $('zoom-reset').addEventListener('click',resetCamera);
  const mapCanvas=$('map-svg');
  mapCanvas.addEventListener('pointerdown',event=>{if(camera.zoom<=1||event.button!==0)return;panStart={id:event.pointerId,x:event.clientX,y:event.clientY,panX:camera.x,panY:camera.y,moved:false};});
  mapCanvas.addEventListener('pointermove',event=>{if(!panStart||event.pointerId!==panStart.id)return;const dx=event.clientX-panStart.x,dy=event.clientY-panStart.y;if(!panStart.moved&&Math.hypot(dx,dy)<5)return;panStart.moved=true;mapCanvas.setPointerCapture(event.pointerId);hideTooltip();const matrix=mapCanvas.getScreenCTM();const scale=matrix?matrix.a:mapCanvas.getBoundingClientRect().width/800;const limit=700*(camera.zoom-1);camera.x=Math.max(-limit,Math.min(limit,panStart.panX+dx/scale));camera.y=Math.max(-limit,Math.min(limit,panStart.panY+dy/scale));applyCamera();});
  function endPan(event){if(!panStart||event.pointerId!==panStart.id)return;if(panStart.moved)suppressMapClickUntil=performance.now()+300;if(mapCanvas.hasPointerCapture(event.pointerId))mapCanvas.releasePointerCapture(event.pointerId);panStart=null;}
  mapCanvas.addEventListener('pointerup',endPan);mapCanvas.addEventListener('pointercancel',endPan);
  $('enter-button').addEventListener('click',()=>{$('cover').hidden=true;$('atlas').hidden=false;window.scrollTo(0,0);});
  $('cover-back').addEventListener('click',()=>{document.documentElement.classList.remove('direct-atlas');$('atlas').hidden=true;$('cover').hidden=false;history.replaceState(null,'',location.pathname);window.scrollTo(0,0);});
  if(location.hash==='#atlas'){$('cover').hidden=true;$('atlas').hidden=false;}
  $('back-map').addEventListener('click',()=>{state.mapProvince=null;state.selected=null;renderMap();renderDetail();});
  window.addEventListener('resize',()=>renderMap());
  load();
})();





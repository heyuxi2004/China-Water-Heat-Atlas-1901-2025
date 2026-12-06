(() => {
  'use strict';
  const NS='http://www.w3.org/2000/svg';
  const START=1901, END=2025;
  const P_BREAKS=[400,800];
  const T_BREAKS=[0,10,18,24];
  const TEMP_LABELS=['<0℃','0—10℃','10—18℃','18—24℃','≥24℃'];
  const TEMP_DOMAINS=['0℃以下温度域','冷温域','暖温域','亚热域','热带温度域'];
  // Blue–orange hue direction, ordered lightness, and redundant precipitation textures.
  // Adapted palette: do not claim ColorBrewer certification for this 3 × 5 matrix.
  const PALETTE=[['#b5cee2','#c5dce2','#dddcd1','#edcf9a','#e5b7a1'],['#6f9fc7','#83b9c1','#b9b8a5','#d5ae68','#cc8b69'],['#285e8b','#367f8b','#73796b','#97732c','#975236']];
  const MUTED_COLOR='#e4e8e4';
  const $=id=>document.getElementById(id);
  const svg=(tag,attrs={})=>{const el=document.createElementNS(NS,tag);for(const [key,value] of Object.entries(attrs))el.setAttribute(key,String(value));return el;};
  const el=(tag,text,cls)=>{const out=document.createElement(tag);if(cls)out.className=cls;if(text!==undefined)out.textContent=text;return out;};
  const clear=target=>target.replaceChildren();
  const data=window.ATLAS_DATA||{};
  const rainfall=data['./data/processed/rainfall_admin.json'];
  const temperature=data['./data/processed/temperature_admin.json'];
  const provinces=data['./data/boundaries/provinces.geojson']?.features||[];
  const subregions=data['./data/boundaries/subregions.geojson']?.features||[];
  const raw=data['./data/boundaries/raw-datav/100000_full.json']?.features||[];
  const sea=raw.find(feature=>String(feature.properties?.adcode)==='100000_JD');
  const records=new Map();
  const state={period:'1991-2020',scope:'subregion-all',scopes:['subregion-all'],criteria:{rain:'any',temp:'any',rainRange:null,tempRange:null},selected:null,focus:null,matched:[],values:new Map()};

  function years(){const all=new Set();for(const part of state.period.split(',')){if(part.includes('-')){const [first,last]=part.split('-').map(Number);for(let year=first;year<=last;year++)all.add(year);}else all.add(Number(part));}return [...all].sort((a,b)=>a-b);}
  function periodLabel(){const chosen=years();return chosen.length===1?`${chosen[0]} 年`:chosen.length===END-START+1?`${START}—${END} 年平均`:chosen.length===30&&chosen[0]===1991&&chosen.at(-1)===2020?'1991—2020 年平均':`${chosen[0]}—${chosen.at(-1)} 年（选中 ${chosen.length} 年）`;}
  function valueFor(record,key,chosenYears){
    if(!record)return {value:null,used:0,estimated:0};
    let sum=0,used=0,estimated=0;
    for(const year of chosenYears){const entry=record.annual?.[year];const value=entry?.[key];if(typeof value==='number'&&Number.isFinite(value)){sum+=value;used++;if(entry.data_quality==='grid_sample_estimate')estimated++;}}
    return {value:used?sum/used:null,used,estimated};
  }
  function buildValues(){
    const chosen=years();state.values=new Map();
    for(const [code,entry] of records){state.values.set(code,{p:valueFor(entry.p,'precipitation_mm',chosen),t:valueFor(entry.t,'temperature_c',chosen)});}
  }
  function classIndex(value,breaks){let index=0;while(index<breaks.length&&value>=breaks[index])index++;return index;}
  function group(p,t){if(p===null||t===null)return null;const pi=classIndex(p,P_BREAKS),ti=classIndex(t,T_BREAKS);return {pi,ti,color:PALETTE[pi][ti],paint:pi===0?PALETTE[pi][ti]:`url(#water-heat-${pi}-${ti})`};}
  const fmt=(value,unit)=>value===null?'暂无数据':`${value.toFixed(2)} ${unit}`;
  function candidates(){
    const result=new Map();for(const scope of state.scopes){let group=[];
      if(scope==='province-all')group=rainfall.provinces;
      else if(scope==='subregion-all')group=[...rainfall.subregions,...rainfall.provinces.filter(record=>!rainfall.subregions.some(item=>String(item.parent_code)===String(record.code)))];
      else {const children=rainfall.subregions.filter(record=>String(record.parent_code)===scope);group=children.length?children:[...rainfall.subregions,...rainfall.provinces].filter(record=>String(record.code)===scope);}
      for(const record of group)result.set(String(record.code),record);
    }return [...result.values()];
  }
  function bandMatches(value,band,breaks,range){return band==='any'||(band==='low'&&value<breaks[0])||(band==='middle'&&value>=breaks[0]&&value<breaks[1])||(band==='high'&&value>=breaks[1])||(band.startsWith('temp')&&Number(band.slice(4))===classIndex(value,breaks))||(band==='custom'&&range&&value>=range[0]&&value<=range[1]);}
  function passes(code){
    const record=records.get(code),value=state.values.get(code),c=state.criteria;
    if(!record||!value||value.p.value===null||value.t.value===null)return false;
    return bandMatches(value.p.value,c.rain,P_BREAKS,c.rainRange)&&bandMatches(value.t.value,c.temp,T_BREAKS,c.tempRange);
  }
  function refresh(){
    buildValues();
    const pool=candidates();
    state.matched=pool.filter(record=>passes(String(record.code))).map(record=>String(record.code));
    const scopeName=state.scopes.length===1?$('region-select').selectedOptions[0]?.textContent:`${state.scopes.length} 个地区范围`;
    $('climate-summary').textContent=`${periodLabel()} · ${scopeName} · ${state.matched.length} 个地区符合条件`;
    $('match-count').textContent=`${state.matched.length} 个`;
    renderLegend();renderMap();renderScatter();renderMatches();renderDetail();
  }

  const RAD=Math.PI/180,p1=25*RAD,p2=47*RAD,p0=35*RAD,l0=105*RAD;
  const n=.5*(Math.sin(p1)+Math.sin(p2)),c=Math.cos(p1)**2+2*n*Math.sin(p1),rho0=Math.sqrt(c-2*n*Math.sin(p0))/n;
  function project(lon,lat){const r=Math.sqrt(Math.max(0,c-2*n*Math.sin(lat*RAD)))/n,theta=n*(lon*RAD-l0);return [r*Math.sin(theta),rho0-r*Math.cos(theta)];}
  function eachPoint(geometry,fn){const walk=part=>{if(typeof part[0]==='number'){fn(part);return;}for(const item of part)walk(item);};walk(geometry.coordinates);}
  function mainGeometry(geometry){const polygons=geometry.type==='Polygon'?[geometry.coordinates]:geometry.coordinates;const north=polygons.filter(p=>p[0].some(point=>point[1]>=18));return north.length?{type:'MultiPolygon',coordinates:north}:geometry;}
  function fit(geometries){let x0=Infinity,x1=-Infinity,y0=Infinity,y1=-Infinity;for(const geom of geometries)eachPoint(geom,([lon,lat])=>{const [x,y]=project(lon,lat);x0=Math.min(x0,x);x1=Math.max(x1,x);y0=Math.min(y0,-y);y1=Math.max(y1,-y);});const scale=Math.min(700/(x1-x0),570/(y1-y0));return {scale,ox:40+(700-(x1-x0)*scale)/2-x0*scale,oy:28+(570-(y1-y0)*scale)/2-y0*scale};}
  const mapPoint=(lon,lat,t)=>{const [x,y]=project(lon,lat);return [x*t.scale+t.ox,-y*t.scale+t.oy];};
  function geometryPath(geometry,point){const polys=geometry.type==='Polygon'?[geometry.coordinates]:geometry.coordinates;let d='';for(const poly of polys)for(const ring of poly){ring.forEach(([lon,lat],i)=>{const [x,y]=point(lon,lat);d+=`${i?'L':'M'}${x.toFixed(1)},${y.toFixed(1)}`;});d+='Z';}return d;}
  function select(code,scroll=true){if(!records.has(code))return;if(!records.get(code).parent_code&&state.scope==='province-all'&&subregions.some(feature=>String(feature.properties.parent_code)===code)){openProvince(code);return;}state.selected=code;renderLegend();renderMap();renderScatter();renderMatches();renderDetail();if(scroll)$('climate-detail-title').scrollIntoView({behavior:'smooth',block:'nearest'});}
  function openProvince(code){$('region-select').value=code;applyFilters();state.selected=code;renderLegend();renderMap();renderScatter();renderMatches();renderDetail();}
  function ensurePatterns(){
    if($('water-heat-patterns'))return;
    const defs=svg('defs',{id:'water-heat-patterns'});
    for(let pi=1;pi<3;pi++)for(let ti=0;ti<5;ti++){
      const pattern=svg('pattern',{id:`water-heat-${pi}-${ti}`,width:12,height:12,patternUnits:'userSpaceOnUse'});
      pattern.append(svg('rect',{width:12,height:12,fill:PALETTE[pi][ti]}));
      if(pi===1)pattern.append(svg('circle',{cx:6,cy:6,r:1.35,fill:'#193b4c','fill-opacity':.48}));
      else pattern.append(svg('path',{d:'M-3 3L3 -3M0 12L12 0M9 15L15 9',fill:'none',stroke:'#ffffff','stroke-opacity':.48,'stroke-width':1.35}));
      defs.append(pattern);
    }
    $('climate-map').prepend(defs);
  }
  function renderLegend(){
    const target=$('climate-legend');clear(target);
    const heading=el('div',undefined,'legend-heading');heading.append(el('strong','水热组合色'),el('span','灰色为不符合条件；降水由素面、点纹到斜纹递增'));target.append(heading);
    const grid=el('div',undefined,'bivar-grid');
    grid.append(el('span','降水 / 气温'));
    for(const label of TEMP_LABELS)grid.append(el('span',label,'legend-column'));
    const chosen=state.values.get(state.selected),selectedGroup=group(chosen?.p.value??null,chosen?.t.value??null);
    for(let pi=2;pi>=0;pi--){grid.append(el('span',[`<${P_BREAKS[0]}`,`${P_BREAKS[0]}—${P_BREAKS[1]}`,`≥${P_BREAKS[1]}`][pi]+' mm','legend-row'));for(let ti=0;ti<TEMP_LABELS.length;ti++){const cell=el('span',undefined,'legend-swatch');cell.style.backgroundColor=PALETTE[pi][ti];cell.dataset.rainBand=String(pi);cell.setAttribute('aria-label',`降水${['少于400','400至800','至少800'][pi]} mm/年，气温${TEMP_LABELS[ti]}`);cell.title=cell.getAttribute('aria-label');if(selectedGroup?.pi===pi&&selectedGroup.ti===ti){cell.classList.add('is-selected');cell.title=`${records.get(state.selected)?.name||'当前地区'}所在色块`;}grid.append(cell);}}
    target.append(grid);
  }
  function renderMap(){
    ensurePatterns();
    const shapes=$('climate-map-shapes'),outlines=$('climate-map-outlines'),labels=$('climate-map-labels');clear(shapes);clear(outlines);clear(labels);
    $('climate-tooltip').hidden=true;
    $('climate-map-badge').textContent=`匹配 ${state.matched.length} / ${candidates().length} 个地区`;
    if(state.focus){renderSubregionMap(shapes,outlines,labels);return;}
    $('climate-map-title').textContent='全国市级水热分布';
    $('climate-map-back').hidden=true;
    const t=fit(provinces.map(f=>mainGeometry(f.geometry)));
    const matched=new Set(state.matched);
    const filtered=state.criteria.rain!=='any'||state.criteria.temp!=='any';
    const cityFeatures=[...subregions,...provinces.filter(feature=>!subregions.some(child=>String(child.properties.parent_code)===String(feature.properties.code)))];
    for(const feature of cityFeatures){
      const code=String(feature.properties.code),value=state.values.get(code),g=group(value?.p.value??null,value?.t.value??null);
      const parent=String(feature.properties.parent_code||''),isMatch=matched.has(code)||(state.scope==='province-all'&&matched.has(parent)),fill=filtered&&!isMatch?MUTED_COLOR:g?.paint||MUTED_COLOR;
      const path=svg('path',{d:geometryPath(mainGeometry(feature.geometry),(lon,lat)=>mapPoint(lon,lat,t)),fill,stroke:filtered&&!isMatch?MUTED_COLOR:g?.color||MUTED_COLOR,class:'climate-region climate-national-city'});
      if(filtered&&!isMatch)path.classList.add('is-muted');
      if(state.selected===code)path.classList.add('is-active');
      shapes.append(path);
    }
    for(const province of provinces){
      const code=String(province.properties.code),d=geometryPath(mainGeometry(province.geometry),(lon,lat)=>mapPoint(lon,lat,t));
      outlines.append(svg('path',{d,class:'climate-province-outline'}));
      const hit=svg('path',{d,class:'climate-province-hit'}),value=state.values.get(code);
      hit.setAttribute('tabindex','0');hit.setAttribute('role','button');hit.setAttribute('aria-label',`${province.properties.name}，点击查看市级地区；降水 ${fmt(value?.p.value??null,'mm/年')}，气温 ${fmt(value?.t.value??null,'℃')}`);
      hit.addEventListener('click',()=>openProvince(code));hit.addEventListener('keydown',event=>{if(event.key==='Enter'||event.key===' '){event.preventDefault();openProvince(code);}});
      hit.addEventListener('pointermove',event=>showTooltip(event,province.properties.name,value));hit.addEventListener('pointerleave',()=>{$('climate-tooltip').hidden=true;});
      outlines.append(hit);
    }
    if(sea){const path=svg('path',{d:geometryPath(sea.geometry,(lon,lat)=>mapPoint(lon,lat,t)),class:'climate-sea-line'});shapes.append(path);}
    for(const [name,lon,lat,dx,dy] of [['台北',121.53,25.03,4,-4],['香港',114.17,22.3,7,-6],['澳门',113.55,22.2,-8,13],['钓鱼岛',123.473,25.743,8,-7],['赤尾屿',124.558,25.922,8,12]]){
      const [x,y]=mapPoint(lon,lat,t),dot=svg('circle',{cx:x,cy:y,r:2.2,class:'climate-map-dot'});labels.append(dot);
      const label=svg('text',{x:x+dx,y:y+dy,'text-anchor':dx<0?'end':'start'});label.textContent=name;labels.append(label);
    }
    drawInset();
  }
  function renderSubregionMap(shapes,outlines,labels){
    const parent=records.get(state.focus),features=subregions.filter(feature=>String(feature.properties.parent_code)===state.focus);
    if(!parent||!features.length){state.focus=null;renderMap();return;}
    $('climate-map-title').textContent=`${parent.name} · 市级地区`;
    $('climate-map-back').hidden=false;
    const t=fit(features.map(feature=>feature.geometry));
    for(const feature of features){
      const code=String(feature.properties.code),value=state.values.get(code),g=group(value?.p.value??null,value?.t.value??null);
      const isMatch=state.matched.includes(code),filtered=state.criteria.rain!=='any'||state.criteria.temp!=='any';
      const fill=filtered&&!isMatch?MUTED_COLOR:g?.paint||MUTED_COLOR;
      const path=svg('path',{d:geometryPath(feature.geometry,(lon,lat)=>mapPoint(lon,lat,t)),fill,stroke:filtered&&!isMatch?MUTED_COLOR:g?.color||MUTED_COLOR,class:'climate-region'});
      if(filtered&&!isMatch)path.classList.add('is-muted');
      if(state.selected===code)path.classList.add('is-active');
      path.setAttribute('tabindex','0');path.setAttribute('role','button');path.setAttribute('aria-label',`${feature.properties.name}，降水 ${fmt(value?.p.value??null,'mm/年')}，气温 ${fmt(value?.t.value??null,'℃')}`);
      path.addEventListener('click',()=>select(code));path.addEventListener('keydown',event=>{if(event.key==='Enter'||event.key===' '){event.preventDefault();select(code);}});
      path.addEventListener('pointermove',event=>showTooltip(event,feature.properties.name,value));path.addEventListener('pointerleave',()=>{$('climate-tooltip').hidden=true;});
      shapes.append(path);
    }
    const boundary=provinces.find(feature=>String(feature.properties.code)===state.focus);
    if(boundary)outlines.append(svg('path',{d:geometryPath(boundary.geometry,(lon,lat)=>mapPoint(lon,lat,t)),class:'climate-province-outline'}));
    const label=svg('text',{x:400,y:665,'text-anchor':'middle'});label.textContent=parent.name;labels.append(label);
  }
  function drawInset(){
    if(!sea)return;
    const labels=$('climate-map-labels'),frame=svg('g',{class:'climate-inset'});
    frame.append(svg('rect',{x:612,y:490,width:170,height:185,rx:10}));
    const title=svg('text',{x:625,y:514});title.textContent='南海诸岛';frame.append(title);
    let x0=Infinity,x1=-Infinity,y0=Infinity,y1=-Infinity;eachPoint(sea.geometry,([x,y])=>{x0=Math.min(x0,x);x1=Math.max(x1,x);y0=Math.min(y0,y);y1=Math.max(y1,y);});
    const s=Math.min(148/(x1-x0),139/(y1-y0));
    const point=(lon,lat)=>[697-(x1-x0)*s/2+(lon-x0)*s,660-(lat-y0)*s];
    const clip=svg('clipPath',{id:'climate-inset-clip'});clip.append(svg('rect',{x:617,y:519,width:160,height:151}));frame.append(clip);
    const land=svg('g',{'clip-path':'url(#climate-inset-clip)',class:'inset-land'});
    const selected=new Set(state.matched),filtered=state.criteria.rain!=='any'||state.criteria.temp!=='any';
    for(const feature of subregions){let visible=false;eachPoint(feature.geometry,([lon,lat])=>{if(lon>=x0&&lon<=x1&&lat>=3&&lat<=26)visible=true;});if(!visible)continue;const code=String(feature.properties.code),parent=String(feature.properties.parent_code),v=state.values.get(code),g=group(v?.p.value??null,v?.t.value??null),isMatch=selected.has(code)||(state.scope==='province-all'&&selected.has(parent)),fill=filtered&&!isMatch?MUTED_COLOR:g?.paint||MUTED_COLOR;land.append(svg('path',{d:geometryPath(feature.geometry,point),fill,stroke:filtered&&!isMatch?MUTED_COLOR:g?.color||MUTED_COLOR,class:'inset-city'}));}
    for(const feature of provinces){const code=String(feature.properties.code);if(subregions.some(child=>String(child.properties.parent_code)===code))continue;let visible=false;eachPoint(feature.geometry,([lon,lat])=>{if(lon>=x0&&lon<=x1&&lat>=3&&lat<=26)visible=true;});if(!visible)continue;const v=state.values.get(code),g=group(v?.p.value??null,v?.t.value??null),fill=filtered&&!selected.has(code)?MUTED_COLOR:g?.paint||MUTED_COLOR;land.append(svg('path',{d:geometryPath(feature.geometry,point),fill,stroke:filtered&&!selected.has(code)?MUTED_COLOR:g?.color||MUTED_COLOR,class:'inset-city'}));}
    for(const feature of provinces)land.append(svg('path',{d:geometryPath(feature.geometry,point),class:'inset-province-outline'}));
    frame.append(land);
    frame.append(svg('path',{d:geometryPath(sea.geometry,point),class:'inset-sea-line'}));
    labels.append(frame);
  }
  function showTooltip(event,name,value){const tip=$('climate-tooltip');tip.textContent=`${name} · ${fmt(value?.p.value??null,'mm/年')} / ${fmt(value?.t.value??null,'℃')}`;tip.hidden=false;const bounds=tip.parentElement.getBoundingClientRect();tip.style.left=`${Math.max(8,Math.min(event.clientX-bounds.left+12,bounds.width-220))}px`;tip.style.top=`${Math.max(8,Math.min(event.clientY-bounds.top+12,bounds.height-45))}px`;}

  function renderScatter(){
    const chart=$('climate-scatter');clear(chart);
    const chosen=state.selected&&state.values.get(state.selected);
    if(!chosen||!Number.isFinite(chosen.p.value)||!Number.isFinite(chosen.t.value)){chart.append(el('p','点击地图或地区列表，查看该地区的降水与气温对照。','comparison-empty'));return;}
    const record=records.get(state.selected),level=record.parent_code?'subregions':'provinces',levelName=record.parent_code?'市级':'省级';
    const pool=rainfall[level].map(r=>state.values.get(String(r.code))).filter(v=>Number.isFinite(v?.p.value)&&Number.isFinite(v?.t.value));
    chart.append(el('h4',record.name,'comparison-region'),el('p',periodLabel()+' · 全国 '+pool.length+' 个'+levelName+'地区','comparison-scope'));
    for(const [label,key,unit,cls] of [['年降水量','p','mm/年','rain'],['年平均气温','t','℃','temp']]){
      const vals=pool.map(v=>v[key].value).sort((a,b)=>a-b),median=(vals[Math.floor((vals.length-1)/2)]+vals[Math.floor(vals.length/2)])/2,actual=chosen[key].value,difference=actual-median;
      const card=el('section',undefined,'compare-card '+cls);card.append(el('h5',label));
      const metrics=el('div',undefined,'compare-values');
      for(const [title,value] of [['所选地区',actual],['全国'+levelName+'中位数',median]]){const item=el('div');item.append(el('span',title),el('strong',value.toFixed(2)),el('small',unit));metrics.append(item);}card.append(metrics);
      card.append(el('p',Math.abs(difference)<.005?'与全国同级中位数持平':(difference>0?'高于':'低于')+'全国同级中位数 '+Math.abs(difference).toFixed(2)+' '+unit,'compare-difference'));chart.append(card);
    }
  }
  function renderMatches(){const list=$('match-list');clear(list);if(!state.matched.length){list.append(el('p','没有地区同时符合当前降水和气温条件。','climate-empty'));return;}for(const code of state.matched){const record=records.get(code),value=state.values.get(code),button=el('button',undefined,'match-row');button.type='button';const name=state.scope==='subregion-all'&&record.parent_code?`${records.get(String(record.parent_code))?.name||''} · ${record.name}`:record.name;button.append(el('strong',name));button.append(el('span',fmt(value.p.value,'mm/年')));button.append(el('span',fmt(value.t.value,'℃')));if(state.selected===code)button.classList.add('is-active');button.addEventListener('click',()=>select(code));list.append(button);}}
  function archiveRow(label,value){const row=el('div',undefined,'zone-row');row.append(el('span',label,'zone-label'),el('strong',value,'zone-value'));return row;}
  function renderDetail(){const target=$('climate-detail-body');clear(target);const code=state.selected;if(!code||!records.has(code)){$('climate-detail-title').textContent='选择一个地区';target.append(el('p','从地图或地区列表选择。','climate-empty'));return;}const record=records.get(code),value=state.values.get(code);$('climate-detail-title').textContent=record.parent_code?`${records.get(String(record.parent_code))?.name||''} · ${record.name}`:record.name;
    target.append(el('div',`${record.parent_code?'市级地区':'省级地区'} · ${periodLabel()}`,'detail-period'));
    const metrics=el('div',undefined,'dual-metrics');for(const [label,item,unit,cls] of [['年降水量',value.p,'mm/年','rain'],['年平均气温',value.t,'℃','temp']]){const card=el('div',undefined,`dual-metric ${cls}`);card.append(el('small',label));card.append(el('strong',fmt(item.value,unit)));card.append(el('small',`${item.used} 个有效年份${item.estimated?` · ${item.estimated} 年低覆盖估计`:''}`));metrics.append(card);}target.append(metrics);
    const assigned=window.ATLAS_ZONING?.[code];
    if(assigned){
      const zones=el('section',undefined,'zone-archive');zones.append(el('h4','地理背景'));
      for(const [label,key] of [['气候类型','climate'],['温度带','thermal'],['干湿背景','moisture'],['理论自然带','vegetation'],['三大自然区','naturalRegion']]){
        if(assigned[key])zones.append(archiveRow(label,assigned[key]));
      }
      if(assigned.zonality)zones.append(archiveRow('地带性',''+assigned.zonality));
      if(assigned.ecologicalContext)zones.append(el('p',assigned.ecologicalContext,'zone-context'));
      const refs=[assigned.reference,...(assigned.theoryReferences||[])].filter(Boolean);
      const citations=el('details',undefined,'zone-citation');citations.append(el('summary','参考资料 · '+refs.length+' 条'));
      if(assigned.scope!==record.name)citations.append(el('p','背景概括范围：'+assigned.scope,'zone-scope'));
      refs.forEach((ref,index)=>{const p=el('p'),a=el('a','['+(index+1)+'] '+ref.title);a.href=ref.url;a.target='_blank';a.rel='noopener noreferrer';p.append(a);citations.append(p);});
      zones.append(citations);target.append(zones);
    }
    if(years().length===1){const baseYears=Array.from({length:30},(_,i)=>1991+i),bp=valueFor(record.p,'precipitation_mm',baseYears).value,bt=valueFor(record.t,'temperature_c',baseYears).value;if(bp!==null&&bt!==null){const note=el('p',`与 1991—2020 年相比：降水 ${(value.p.value-bp)>=0?'多':'少'} ${Math.abs(value.p.value-bp).toFixed(2)} mm/年，气温 ${(value.t.value-bt)>=0?'高':'低'} ${Math.abs(value.t.value-bt).toFixed(2)} ℃。`,'climate-compare');target.append(note);}}
  }
  function customRange(kind){
    const minText=$(`${kind}-custom-min`).value.trim(),maxText=$(`${kind}-custom-max`).value.trim();
    if(!minText||!maxText)return {range:null,error:`请填写${kind==='rain'?'降水':'气温'}范围的下限和上限。`};
    const min=Number(minText),max=Number(maxText);
    if(!Number.isFinite(min)||!Number.isFinite(max)||(kind==='rain'&&min<0)||min>max)return {range:null,error:`${kind==='rain'?'降水':'气温'}范围需要有效的下限和上限，且下限不能高于上限。`};
    return {range:[min,max],error:null};
  }
  function applyFilters(){
    const rain=$('rain-band').value,temp=$('temp-band').value;
    $('rain-custom').hidden=rain!=='custom';$('temp-custom').hidden=temp!=='custom';
    const rainResult=rain==='custom'?customRange('rain'):{range:null,error:null};
    const tempResult=temp==='custom'?customRange('temp'):{range:null,error:null};
    const error=$('filter-error'),message=[rainResult.error,tempResult.error].filter(Boolean).join(' ');
    error.textContent=message;error.hidden=!message;
    const nextScopes=[...$('region-select').selectedOptions].map(option=>option.value);
    if(!nextScopes.length){$('region-select').options[1].selected=true;nextScopes.push('subregion-all');}
    const nextScope=nextScopes.length===1?nextScopes[0]:'multi';
    if(JSON.stringify(nextScopes)!==JSON.stringify(state.scopes)){state.scopes=nextScopes;state.scope=nextScope;state.focus=rainfall.provinces.some(item=>String(item.code)===nextScope)&&rainfall.subregions.some(item=>String(item.parent_code)===nextScope)?nextScope:null;state.selected=null;}
    const nextCriteria={rain,temp,rainRange:rainResult.range,tempRange:tempResult.range};
    if(JSON.stringify(nextCriteria)!==JSON.stringify(state.criteria))state.selected=null;
    const chosenPeriods=[...$('period-select').selectedOptions].map(option=>option.value);
    if(!chosenPeriods.length){$('period-select').options[0].selected=true;chosenPeriods.push('1991-2020');}
    state.period=chosenPeriods.join(',');state.criteria=nextCriteria;
    $('period-select')._sync?.();$('region-select')._sync?.();
    refresh();
  }
  function setupPicker(id){
    const select=$(id),wrapper=el('div',undefined,'compact-picker');
    select.parentNode.insertBefore(wrapper,select);wrapper.append(select);select.hidden=true;
    const trigger=el('button',undefined,'picker-trigger');trigger.type='button';trigger.setAttribute('aria-expanded','false');wrapper.append(trigger);
    const popup=el('div',undefined,'picker-popup');popup.hidden=true;wrapper.append(popup);
    const modes=el('div',undefined,'picker-modes');popup.append(modes);let multi=false,draft=new Set();
    const single=el('button','单选'),multiple=el('button','多选');single.type=multiple.type='button';modes.append(single,multiple);
    const search=el('input',undefined,'picker-search');search.type='search';search.placeholder=id==='region-select'?'搜索省份或市名':'搜索年份';popup.append(search);
    const list=el('div',undefined,'picker-options');popup.append(list);
    const footer=el('div',undefined,'picker-footer'),count=el('span'),confirm=el('button','确定','picker-confirm');confirm.type='button';footer.append(count,confirm);popup.append(footer);
    function close(){popup.hidden=true;trigger.setAttribute('aria-expanded','false');}
    function read(){draft=new Set([...select.selectedOptions].map(o=>o.value));}
    function commit(){if(!draft.size)return;for(const option of select.options)option.selected=draft.has(option.value);select.dispatchEvent(new Event('change'));close();}
    function paint(){single.classList.toggle('active',!multi);multiple.classList.toggle('active',multi);footer.hidden=!multi;count.textContent='已选 '+draft.size+' 项';confirm.disabled=!draft.size;list.replaceChildren();
      for(const option of select.options){
        const v=option.value,isCity=!!records.get(v)?.parent_code;
        if(id==='region-select'&&multi){if(v==='province-all'||v==='subregion-all')continue;if(isCity&&draft.has(String(records.get(v).parent_code)))continue;if(isCity&&!search.value&&!draft.has(v))continue;}
        if(id==='period-select'&&multi&&v.includes('-'))continue;
        if(search.value&&!option.textContent.includes(search.value))continue;
        const row=el('button',undefined,'picker-option');row.type='button';row.setAttribute('aria-pressed',String(draft.has(v)));
        row.append(el('span',multi?(draft.has(v)?'☑':'☐'):(draft.has(v)?'●':'○')),el('span',option.textContent.replace(' · 市级地区',' · 全省各市')));
        row.addEventListener('click',event=>{event.preventDefault();event.stopPropagation();if(!multi){draft=new Set([v]);commit();return;}
          if(draft.has(v))draft.delete(v);else {draft.add(v);if(id==='region-select'){for(const item of [...draft])if(String(records.get(item)?.parent_code)===v)draft.delete(item);}}
          const scroll=list.scrollTop;paint();list.scrollTop=scroll;
        });list.append(row);
      }
      if(id==='region-select'&&multi&&!search.value){const hint=el('p','选择省份可包含省内各市；单独选市请搜索市名。','picker-hint');list.append(hint);}
    }
    function sync(){const chosen=[...select.selectedOptions];trigger.textContent=chosen.length===1?chosen[0].textContent:'已选 '+chosen.length+' 项';trigger.title=chosen.map(o=>o.textContent).join('、');}
    single.addEventListener('click',e=>{e.preventDefault();multi=false;draft=new Set([[...draft][0]||select.options[0].value]);paint();});
    multiple.addEventListener('click',e=>{e.preventDefault();multi=true;if(id==='region-select')for(const value of ['province-all','subregion-all'])draft.delete(value);else {const expanded=new Set();for(const v of draft){if(v.includes('-')){const [a,b]=v.split('-').map(Number);for(let y=a;y<=b;y++)expanded.add(String(y));}else expanded.add(v);}draft=expanded;}paint();});
    search.addEventListener('input',paint);confirm.addEventListener('click',e=>{e.preventDefault();commit();});
    trigger.addEventListener('click',e=>{e.preventDefault();if(!popup.hidden){close();return;}read();search.value='';popup.hidden=false;trigger.setAttribute('aria-expanded','true');paint();});
    document.addEventListener('click',e=>{if(!wrapper.contains(e.target))close();});wrapper.addEventListener('keydown',e=>{if(e.key==='Escape'){close();trigger.focus();}});select.addEventListener('change',sync);select._sync=sync;sync();
  }
  function setup(){
    for(let year=END;year>=START;year--){const option=new Option(`${year} 年`,String(year));$('period-select').add(option);}
    for(const province of rainfall.provinces){const hasChildren=rainfall.subregions.some(item=>String(item.parent_code)===String(province.code));$('province-options').append(new Option(`${province.name}${hasChildren?' · 市级地区':' · 省级数据'}`,String(province.code)));}
    for(const city of rainfall.subregions){const parent=records.get(String(city.parent_code));$('city-options').append(new Option(`${parent?.name||''} · ${city.name}`,String(city.code)));}
    $('climate-filter').addEventListener('submit',event=>event.preventDefault());
    for(const id of ['period-select','region-select','rain-band','temp-band'])$(id).addEventListener('change',applyFilters);
    for(const id of ['rain-custom-min','rain-custom-max','temp-custom-min','temp-custom-max'])$(id).addEventListener('input',applyFilters);
    $('reset-filter').addEventListener('click',()=>{$('climate-filter').reset();state.selected=null;state.focus=null;applyFilters();});
    $('climate-map-back').addEventListener('click',()=>{$('region-select').value='subregion-all';applyFilters();});
    $('enter-button').addEventListener('click',()=>{$('cover').hidden=true;$('atlas').hidden=false;window.scrollTo(0,0);});
    $('cover-back').addEventListener('click',()=>{document.documentElement.classList.remove('direct-atlas');$('atlas').hidden=true;$('cover').hidden=false;history.replaceState(null,'',location.pathname);window.scrollTo(0,0);});
    if(location.hash==='#atlas'){$('cover').hidden=true;$('atlas').hidden=false;}
  }
  if(!rainfall||!temperature||!provinces.length){$('climate-summary').textContent='缺少降水、气温或边界数据；请检查同目录的 data/web-bundle.js。';return;}
  for(const level of ['provinces','subregions']){const temps=new Map(temperature[level].map(item=>[String(item.code),item]));for(const item of rainfall[level]){const code=String(item.code);records.set(code,{code,name:item.name,parent_code:item.parent_code,p:item,t:temps.get(code)});}}
  setup();setupPicker('period-select');setupPicker('region-select');refresh();
})();

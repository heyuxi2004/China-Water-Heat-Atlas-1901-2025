# 山河水热｜中国降水与气温时空图集

> **2026 年课程作业 · 修改中**
> 本仓库是我的课程作业，目前仍在修改、调试和验证。搜索到本仓库的同学请独立完成自己的作业，不要抄袭或直接提交本作品的代码、地图、数据处理结果和文字。

中国科学院大学《现代地图学》课程交互地图项目。作品使用中国 1 km 逐月降水和逐月平均气温数据，展示 1901—2025 年全国省级与市级行政区域的年降水和年平均气温变化。西北暖湿化是选题缘起之一，作品不预设全国各地具有相同变化趋势。

## 当前进度

封面设有降水、气温和水热综合三个入口。降水与气温页支持地图悬停、下钻、逐年曲线、地区与年份筛选和 CSV 导出。水热综合页以市级地区填色、省级界线描边，把同一地区、同一时段的两项指标联动筛选，并在地图、对照卡片与地区档案中呈现；全国地图先点省份，再点市级地区。气温筛选使用 Sayre 等（2020）期刊论文中的全球生态温度域年均温界值 0/10/18/24 ℃，降水使用 400/800 mm 参考档位；地区档案另列教材尺度的气候、温度带、干湿背景、理论自然带与三大自然区概括，参考资料放在档案下方。分类资料不随所选年份改变，未用本项目逐年温雨值推定。气温年度统计由数据持有者运行 `scripts/build_temperature.py` 得到，按每月实际天数合成年平均气温，质量报告保存在 `temperature/output/`。

封面、全国地图、地区悬停、省级下钻、逐年曲线、地区与年份筛选、CSV 导出已写入网页。省级边界 34 个、下一级 475 个；台湾省在全国图保留，但当前边界来源无其下一级文件。已核对的地区景点照片保存在 `assets/photos/`，当前覆盖数量见 `reports/photo-coverage.json`，逐张来源、作者、许可见 `assets/photos/manifest.json`。

**1901—2025 年降水统计已由数据持有者生成。** `data/processed/status.json` 已标记可用。39 个原先缺少可用统计的地区已根据有效格网补值，质量标签保存在统计数据中；不能将估计值理解为完整行政区的实测均值。全国版图已由数据持有者对照标准地图逐项目视确认。

## 运行数据处理

数据持有者已在确认过的 `E:\anaconda3\envs\python_gis\python.exe` 环境运行单一入口 `scripts/build_data.py`。详见 [脚本说明](scripts/RUNME.md)。如需从原始资料重建，PowerShell 命令是：

```powershell
$map = (Get-Location).Path
& python "$map\scripts\build_data.py" build --provinces "$map\data\boundaries\provinces.geojson" --subregions "$map\data\boundaries\subregions.geojson"
```

默认逐年处理 1901—2025，年度检查点位于 `data/processed/checkpoints/`。成功后写入 `data/processed/rainfall_admin.json`、`precipitation/output/build_report.json` 和 `status.json`。原始年度 RAR 不随网页发布。

## 打开网页与公网发布

本地直接双击 `index.html`。封面可以进入 `index.html` 降水页、`temperature.html` 气温页或 `climate.html` 水热综合页。三个页面从 `data/web-bundle.js` 读取已打包的真实边界和统计，不需要运行 CMD。移动网页时需一起保留 `data/`、`assets/`、`styles.css`、`climate.css`、`app.js`、`temperature.js` 和 `climate.js`。水热综合页与降水、气温页同步发布。

打包脚本 `scripts/package_web.py` 只读取现成 JSON，不运行原始降水统计。更新 JSON 或照片清单后重新打包。GitHub Pages 使用 `main` 分支的 `/(root)` 目录；网址是网页预览，不是课程作业 Issue。

## 数据与制图口径

- 降水：[彭守璋（2020），中国 1 km 分辨率逐月降水量数据集（1901—2025）](https://doi.org/10.5281/zenodo.3114194)，国家青藏高原科学数据中心。逐月降水累加成年格网总量，按格网中心分配区域，以纬度余弦近似面积权重得到区域平均，单位 mm/年。
- 边界：[阿里云 DataV GeoAtlas](https://help.aliyun.com/zh/datav/datav-6-0/user-guide/datav-geoatlas-widget/)／高德，转换至 WGS84。该来源并不等于带审图号的标准地图。公开发布前须按 `checklist-10.md` 核对全国版图与审图信息。
- 景点照片：本地文件来自 Wikimedia Commons、政务及媒体公开页面；各文件来源、作者和许可状态见清单，部分图片未声明开放许可。详情卡片只显示照片及地点，不提供跳转链接。
- 前端：原生 HTML、CSS、JavaScript 与 SVG；主图采用阿尔伯斯等积投影。缺测区域保持形状，以灰色和文字提示。

## 提交前待办

1. 发布后使用无痕窗口复核网页及手机触控。
2. 课程作业 Issue 由作者另行提交。


地理背景覆盖 34 个省级地区与 475 个市级展示单元。`data/zoning/region-zones.json` 保存背景和口径，`region-zones.js` 供本地网页读取；`climate-sources.json` 保存气候资料依据，`theoretical-adjustments.json` 保存跨区、垂直地带和来源纠错的人工校订。理论自然带按教材气候与自然带的对应关系概括，不表示现实植被覆盖，也不是精确区划图层叠加。直辖市、港澳等小尺度地区采用城市尺度背景时，档案参考资料标明概括范围。运行 `node scripts/build_theoretical_backgrounds.cjs --publish` 可重建，`node scripts/verify_backgrounds.cjs` 检查地区覆盖、地理异常与全部档案渲染。

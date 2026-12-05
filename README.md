# 山河水热｜1901—2025 年中国降水与气温交互图集

> **2026 年《现代地图学》课程作业 · 持续修改、调试和验证中。**
> 搜索到本仓库的同学请独立完成自己的作业，请勿抄袭或直接提交本作品的代码、地图、数据处理结果和文字。

本作品以中国 1 km 逐月降水、逐月平均气温数据为基础，将 1901—2025 年的区域年降水量和年平均气温制作成可交互的全国图集。图集包含**降水、气温、水热综合**三个模块，既能查看空间差异，也能追踪地区的年际变化，并结合教材尺度的地理背景理解水热条件。

[在线打开图集](https://heyuxi2004.github.io/1901-2025-China-Yearly-Precipitation-Dataset/) · [直接进入水热综合](https://heyuxi2004.github.io/1901-2025-China-Yearly-Precipitation-Dataset/climate.html#atlas)

## 三个模块可以做什么

| 模块 | 内容与操作 |
| --- | --- |
| 降水 | 全国与省内市级地图；悬停查看 2025 年区域平均降水；点击省份下钻、点击地区查看逐年曲线；地区和年份独立检索；查看多年平均、单年相对多年平均的差异，导出 CSV。 |
| 气温 | 与降水模块采用一致的操作，展示年平均气温、逐年变化及地区和年份检索结果，单位为 ℃。 |
| 水热综合 | 同一时段联合筛选降水和气温条件；年份、地区可单选或多选；地图突出符合条件的地区，点击后同时展示两项指标、同层级地区对照及地理背景。 |

全国保留 34 个省级地区，市级展示单元共 475 个，包含直辖市区县及港澳分区。台湾省保留省级展示；当前边界来源未提供其市级文件。地区照片按省会或对应城市的景点、文旅风光匹配，支持悬停与选中状态的形状裁切展示，照片来源与署名可折叠查看。

## 项目框架与文件用途

```text
map/
├─ index.html / app.js              降水入口、地图、趋势图与检索交互
├─ temperature.html / temperature.js 气温地图、趋势图与检索交互
├─ climate.html / climate.js        水热联合筛选、地图、对照与地区档案
├─ styles.css                       封面及降水、气温页共用样式
├─ climate.css                      水热综合页样式与手机端适配
├─ data/
│  ├─ processed/                    最终区域统计、质量标记和补充参考值
│  │  ├─ rainfall_admin.json         1901—2025 年降水统计
│  │  ├─ temperature_admin.json      1901—2025 年气温统计
│  │  ├─ supplementary-observations.json 官方站点参考值，独立展示
│  │  └─ status.json                 降水数据可用状态
│  ├─ boundaries/                   省市边界、原始来源与处理说明
│  ├─ zoning/                       地理背景、参考资料及人工校订
│  ├─ web-bundle.js                  网页直接读取的数据包
│  └─ README.md                      数据来源、单位与统计口径
├─ assets/photos/
│  ├─ web/                          509 个地区的 WebP 展示图
│  ├─ manifest.json                 地点、景点、文件、作者、来源与许可
│  └─ 原始照片文件                    展示图重建所需的 482 个不同原件
├─ scripts/                         保留的数据处理、打包与核验脚本
│  └─ RUNME.md                       各脚本用途及运行顺序
├─ precipitation/                   降水的输入检查和输出质量报告（本地）
├─ temperature/                     气温的输入检查和输出质量报告（本地）
├─ reports/                         数据对齐与发布核验报告（本地，不上传）
├─ docs/development-log.md           主要问题与纠正记录
├─ assignment-2026.md               课程作业要求和提交模板
├─ faq-session3.md                  课程代码要求
└─ checklist-10.md                  提交前十项检查要求
```

**数据到网页的关系：**原始逐月格网 → 区域年度统计 JSON → `package_web.py` 打包 → `data/web-bundle.js` → 三个交互页面。水热综合页另外读取 `data/zoning/region-zones.js`；景点图片按素材清单从本地加载。网页没有后端服务，也不在访问时重新处理原始格网。

`data/zoning/region-zones.json` 是独立背景资料，`region-zones.js` 是网页读取版本；`climate-sources.json` 记录选用资料，`climate-overrides.json` 与 `theoretical-adjustments.json` 记录来源纠错、跨区和垂直地带的校订。地区档案覆盖全部 509 个展示单元。

## 打开和更新

- **在线访问：**使用上方 GitHub Pages 链接；不需要下载数据或启动终端。
- **本地查看：**保留仓库文件结构，直接双击 `index.html`，从封面进入三个模块。
- **只修改界面或文字：**编辑对应 HTML、CSS、JavaScript 文件即可。
- **更新统计或照片清单：**先核对独立 JSON 和素材，再运行 `scripts/package_web.py` 重新打包。
- **重建理论背景：**运行 `node scripts/build_theoretical_backgrounds.cjs --publish`，再运行 `node scripts/verify_backgrounds.cjs`。

完整的数据处理与维护说明见 [scripts/RUNME.md](scripts/RUNME.md)。运行原始格网处理前，先确认本机 Python 环境、数据路径和空间；原始年度压缩包不随仓库发布。

## 数据来源与统计口径

| 资料 | 来源与处理 |
| --- | --- |
| 降水 | 彭守璋（2020），[中国 1 km 分辨率逐月降水量数据集（1901—2025）](https://doi.org/10.5281/zenodo.3114194)，国家青藏高原科学数据中心。12 个月降水累加为格网年总量，再按格网中心归属与纬度余弦面积权重求区域平均，单位 **mm/年**。 |
| 气温 | [中国 1 km 分辨率逐月平均气温数据集](https://data.tpdc.ac.cn/zh-hans/data/71ab4677-b66c-4fd1-a004-b2a541c4d5bf/)，本项目使用 1901—2025 年资料。月平均气温按各月实际天数合成年平均，再作区域面积加权，单位 **℃**。 |
| 边界 | [DataV GeoAtlas](https://help.aliyun.com/zh/datav/datav-6-0/user-guide/datav-geoatlas-widget/)／高德 `areas_v3` 行政区边界，经 GCJ-02 近似转换至 WGS84 并作几何核验。来源记录见 [source-provenance.json](data/boundaries/source-provenance.json)。来源平台底图标注 `GS(2025)5996号`，不将其写成本作品独立取得的审图批准号。 |
| 地理背景 | 地区政府、气象部门及期刊等资料，结合教材中的气候—自然带关系，概括温度带、干湿背景、气候类型、理论自然带和三大自然区；各地参考资料列在档案下方。 |
| 景点照片 | Wikimedia Commons、政务及媒体公开页面。逐张来源、作者与许可见 [manifest.json](assets/photos/manifest.json)；部分图片未声明开放许可，公开可浏览不等于可以任意再利用。 |

区域值是格网面积统计，不是气象站观测值的简单平均，也不是各市数值的等权平均。低覆盖地区使用可获取格网估计时保留质量标记，并在相关数值旁提示代表性；缺测保留为空，不按零值处理。官方站点参考值与格网区域统计保持独立，不拼接到年际曲线。

地区背景采用**教材尺度的理论概括**，跨区并列、山地保留垂直差异；理论自然带不等于现实植被覆盖，也不代表已完成精确区划边界叠加。背景不随筛选年份改变。水热条件筛选档位与这些背景分类分别表达，不将年均温或单年降水直接当作正式温度带、干湿区的认定依据。

## 技术与维护

前端使用原生 HTML、CSS、JavaScript 和 SVG，全国主图采用阿尔伯斯等积投影，支持缩放、拖动、省市联动及手机端布局。数据与图片存放在仓库内，GitHub Pages 从 `main` 分支根目录发布。

仓库保留最终成果、来源依据、质量信息和可复建脚本；已清理旧阶段草稿、搜图候选、临时预览、一次性处理脚本及试算副本。课程作业由作者在教师指定入口另行提交，网页发布不等同于作业提交。
# 数据说明

本目录保存三个网页共同使用的年度区域统计、行政区边界、理论地理背景及网页数据包。原始逐月格网为公开数据集的大体积年度压缩包，不放入本仓库。

## 年度统计 `processed/`

| 文件 | 内容 | 单位 |
| --- | --- | --- |
| `rainfall_admin.json` | 1901—2025 年，34 个省级与 475 个市级展示单元的区域平均年降水量 | mm/年 |
| `temperature_admin.json` | 同期、同一行政区框架的区域年平均气温 | ℃ |
| `supplementary-observations.json` | 具备原始链接的官方站点参考资料，独立展示 | 见各条记录 |
| `status.json` | 降水统计可用状态及概况 | — |

降水来源：彭守璋（2020），[中国 1 km 分辨率逐月降水量数据集（1901—2025）](https://doi.org/10.5281/zenodo.3114194)，国家青藏高原科学数据中心。逐月降水先累加为格网年总量，再按格网中心归属及纬度余弦近似面积权重求区域平均。

气温来源：[中国 1 km 分辨率逐月平均气温数据集](https://data.tpdc.ac.cn/zh-hans/data/71ab4677-b66c-4fd1-a004-b2a541c4d5bf/)。本项目使用 1901—2025 年；月平均气温按实际月天数加权，再计算区域均值。

省级统计直接由格网汇总，不是各市等权平均。低覆盖地区依据可获取格网估计时，年度记录保留 `data_quality=grid_sample_estimate` 等质量信息。此类值的代表性受数据覆盖限制；完全缺测保持空值。官方站点参考值不替代区域格网统计，也不拼接到其曲线。

## 边界 `boundaries/`

- `provinces.geojson`、`subregions.geojson`：网页与统计共用的规范化省市边界。
- `raw-datav/`：DataV GeoAtlas／高德原始边界和来源说明，保留作为重建依据。
- `boundary_report.json`：坐标转换、几何修复和边界数量报告。
- `source-provenance.json`：来源平台版本、链接及底图署名证据。

原始边界为 `areas_v3`（2021 年 5 月版本），经 GCJ-02 迭代近似转换至 WGS84。台湾省缺少该来源的市级文件，保留省级展示。来源平台底图标注 `GS(2025)5996号`；这不是本专题图另行获得的审图批准号。版图核查参照[自然资源部标准地图服务](https://bzdt.ch.mnr.gov.cn/)。

## 地理背景 `zoning/`

- `region-zones.json`：509 个地区的地理背景、参考资料与口径。
- `region-zones.js`：网页直接读取的静态版本。
- `climate-sources.json`：选用的地区气候资料依据。
- `climate-overrides.json`、`theoretical-adjustments.json`：来源纠错及跨区、垂直地带校订。

这些资料按教材尺度概括，理论自然带不表示实际植被覆盖，也不是精确区划边界叠加。未用项目逐年温雨值作背景分类。

## 网页数据包

`web-bundle.js` 由 `scripts/package_web.py` 读取已完成的统计、边界和照片清单生成，支持直接打开 HTML；打包不重新计算原始格网。独立 JSON 是更新依据，请勿只改数据包而留下不一致的源文件。

照片位于 `assets/photos/`，文件级来源、作者和许可见该目录的 `manifest.json`。数据和素材的使用条件以原发布方规定为准。
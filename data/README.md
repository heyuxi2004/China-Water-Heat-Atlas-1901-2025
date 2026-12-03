# 数据来源与使用口径

本目录保存网页实际使用的降水统计、行政区边界、补充参考观测及离线网页数据包。照片作为媒体素材保存在 `assets/photos/`，其文件级来源、作者与许可另见照片清单。

## 降水统计

- 作者提供的原始资料：`China_Pre_1901_2025_from_CRUv4.10`，1901—2025 年逐月降水格网；原始年度压缩包体积较大，不纳入网页仓库。
- 引用：彭守璋（2020），《中国1km分辨率逐月降水量数据集（1901—2025）》，国家青藏高原科学数据中心。Peng, S. (2020). *1-km monthly precipitation dataset for China (1901–2025).* National Tibetan Plateau / Third Pole Environment Data Center. <https://doi.org/10.5281/zenodo.3114194>。2020 是用户提供的文献年份，文件时间范围以本次原始数据和检查报告为准；不把文件年份误写成论文发表年份。
- 输出：`processed/rainfall_admin.json`，34 个省级、475 个下一级地区，各含 1901—2025 年序列。
- 原始 `pre` 数值按 0.1 mm 解码，屏蔽缺测标志后按月累加成年降水量，再按格网中心归属和纬度余弦面积权重求行政区平均。单位：mm/年。这是格网数据的区域统计，不能称为各地区实测雨量站平均。
- 有效格网覆盖率低于 90% 时保留 `null`；缺测不作零、不插补、不用其他口径的数值拼接曲线。处理入口为 `scripts/build_data.py`，由数据持有者运行。
- `processed/supplementary-observations.json` 单独记录香港天文台站和澳门年鉴的 2025 年公开参考值，包含原文链接。其统计口径与上述格网面积均值不同，网页单独说明，不替换缺测序列。

## 行政区边界

- 原文件：`boundaries/raw-datav/`，来自阿里云 DataV GeoAtlas 的高德边界接口。官方说明：<https://help.aliyun.com/zh/datav/datav-6-0/user-guide/datav-geoatlas-widget/>；文件级接口和下载记录见该目录 README。
- 处理后：`boundaries/provinces.geojson`、`boundaries/subregions.geojson`。由原文件 GCJ-02 迭代近似转换至 WGS84，记录几何修复与缺失边界情况。来源平台标注 `areas_v3`，更新于 2021 年 5 月；这是边界版本，与降水序列最近年份 2025 不同。
- 来源平台底图标注审图号 `GS(2025)5996号`，调查证据与适用范围见 `boundaries/source-provenance.json` 和 `reports/map-source-verification.md`。该号目前仅确认为平台底图署名，不能写成本作品另行取得的审核批准号。
- DataV 来源不代表已经通过国家版图审核。最终全国图必须对照自然资源部标准地图，核查藏南、阿克赛钦、台湾省与台北、南海诸岛和断续线、钓鱼岛与赤尾屿。当前版图检查尚未通过，不能借用其他地图审图号。
- 自然资源部标准地图服务：<https://bzdt.ch.mnr.gov.cn/>。核查规范原文：《公开地图内容表示规范》（自然资规〔2023〕2号），外交部网站公开文本：<https://www.fmprc.gov.cn/web/wjb_673085/zzjg_673183/bjhysws_674671/bhflfg/dtdmxgfl/202303/P020230313585504979937.pdf>。

## 数据包和核验

`web-bundle.js` 由 `scripts/package_web.py` 打包上述现有数据，支持双击 HTML 打开；打包不重新计算降水。`scripts/verify_release_data.py` 只读检查统计结构、值域、缺测表示和数据文件 SHA-256，并写入 `reports/data-integrity-audit.json`。校验值用于复核文件一致性，不等同于对原始资料科学质量或版图合规的认证。

不纳入涉密资料、个人轨迹、密码或私密密钥。公开发布前按 `../docs/project/submission-audit.md` 检查实际待发布文件；原始数据的公开来源不等于获得任意再分发许可，原始格网继续从原作者数据平台取得。

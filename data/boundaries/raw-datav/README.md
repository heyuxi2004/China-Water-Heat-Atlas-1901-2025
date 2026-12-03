# 阿里云 DataV GeoAtlas 原始边界（2026-12-02 获取）

来源：`https://geo.datav.aliyun.com/areas_v3/bound/{adcode}_full.json`，全国轮廓与台湾省轮廓分别为 `100000.json`、`710000.json`。阿里云[官方文档](https://help.aliyun.com/zh/datav/datav-6-0/user-guide/datav-geoatlas-widget/)说明 GeoAtlas 的行政范围数据来自高德，可导出 GeoJSON，供学习交流。保留此目录中的原始文件，不直接改写。

已核对：目录内 36 个 GeoJSON，合计 4,607,903 字节；`100000_full.json` 有 34 个省级区域及一个 `100000_JD` 南海要素；33 个省级下钻文件合计 475 个下一级区域，所有已下载下一级要素的父级代码与文件名匹配。`710000_full.json` 接口返回 404，故只有台湾省轮廓 `710000.json`，暂无台湾省下一级区域。此处“34 个省级区域”不包括单独的南海制图要素。

这些文件是作业原始边界候选，不是已审定的最终公开地图。全国图仍须对照课程要求检查藏南、阿克赛钦、台湾、钓鱼岛、南海诸岛及界线，并保留所采用底图的审图信息。数据来自高德，坐标与降水 NC 格网不可直接混用；同一 `scripts/build_data.py` 的 `prepare-boundaries` 命令会在用户运行时另存近似 WGS84 版本，原始文件保持不动。

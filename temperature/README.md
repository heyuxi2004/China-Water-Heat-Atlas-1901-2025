# 气温处理材料

- `input/`：原始资料说明或输入检查材料。
- `output/`：完整年度构建和元数据检查的质量报告；早期 2025 年试算副本已清理。
- 原始资料为 `China_Tmp_1901_2025_from_CRUv4.10`，不复制到公开仓库。
- 网页读取的最终统计位于 `../data/processed/temperature_admin.json`，共用边界位于 `../data/boundaries/`。
- 处理入口为 `../scripts/build_temperature.py`，元数据核查入口为 `../scripts/inspect_temperature.py`；本地年度检查点不上传。
# 气温处理

- `input/`：原始数据说明或输入检查材料。原始逐年 RAR 位于 `D:\China_Tmp_1901_2025_from_CRUv4.10`，不复制到仓库。
- `output/`：2025 年试算、元数据检查和完整构建的质量报告。
- 未来网页联动使用的年度气温统计位于 `../data/processed/temperature_admin.json`；共用边界位于 `../data/boundaries/`。
- 处理代码位于 `../scripts/inspect_temperature.py`、`../scripts/build_temperature.py`；逐年检查点位于 `../data/processed/checkpoints/temperature/`。

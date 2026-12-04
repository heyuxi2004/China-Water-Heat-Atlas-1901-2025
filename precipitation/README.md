# 降水处理

- `input/`：降水原始资料检查报告。原始逐年 RAR 位于 `D:\China_Pre_1901_2025_from_CRUv4.10`，不复制到仓库。
- `output/`：构建报告及缺值补算报告。
- 网页共用的最终统计和边界分别位于 `../data/processed/rainfall_admin.json` 与 `../data/boundaries/`。
- 处理代码位于 `../scripts/build_data.py`、`../scripts/fill_missing_regions.py`；逐年检查点位于 `../data/processed/checkpoints/`。

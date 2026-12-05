# 数据处理与维护脚本

这里只保留可复建最终结果、维护网页或执行核验的脚本。原始格网运算由数据持有者在确认过的 Python GIS 环境运行；网页浏览不需要运行这些脚本。

## 文件用途

| 文件 | 用途 |
| --- | --- |
| `build_data.py` | 降水统一入口：检查原始资料、准备边界、按年统计省市降水；支持年度检查点。 |
| `build_temperature.py` | 将逐月平均气温按实际月天数汇总，再计算同一边界框架的区域年平均气温。 |
| `inspect_temperature.py` | 检查气温变量、单位、坐标，并与降水格网比较。 |
| `audit_grid_alignment.py` | 只读核查格网行方向、格网中心和边界对齐。 |
| `fill_missing_regions.py` | 为原有空值地区重算可获取格网统计，保留原有非空值和低覆盖质量标记。 |
| `package_web.py` | 读取现成 JSON 和照片清单，生成 `data/web-bundle.js` 及两页照片署名；不运行原始格网统计。 |
| `optimize_web_photos.py` | 从素材清单中的照片原件重建较小的 WebP 展示图。 |
| `build_theoretical_backgrounds.cjs` | 根据已整理资料与校订生成独立地理背景和网页版本。 |
| `verify_backgrounds.cjs` | 检查 509 个地区的背景字段、来源、典型地理误分及单年/多年档案渲染。 |
| `verify_release_data.py` | 只读检查降水数据结构、值域、质量标记及文件校验值。 |

## 常用维护操作

从仓库根目录运行。下文的 `python` 应指向你已确认可用的环境，不要求使用某台电脑的固定安装路径。

更新已完成的统计 JSON 或照片清单后：

```powershell
python .\scripts\package_web.py
```

重建地理背景并核验：

```powershell
node .\scripts\build_theoretical_backgrounds.cjs --publish
node .\scripts\verify_backgrounds.cjs
```

更新照片展示副本后重新打包：

```powershell
python .\scripts\optimize_web_photos.py
python .\scripts\package_web.py
```

## 从原始格网重建

先确认 Python 环境、原始资料路径、解压工具和临时空间。原始 RAR 不放进仓库；请用对应脚本的 `--help` 查看本机可配置路径，不要直接沿用其他电脑的路径。

```powershell
python .\scripts\build_data.py --help
python .\scripts\build_temperature.py --help
python .\scripts\fill_missing_regions.py --help
```

降水边界与统计的处理顺序为 `inspect` → `prepare-boundaries` → `build`；气温先检查变量、单位及格网，再运行年度构建。已完成统计不必为修改页面而重新计算。

最终年度统计放在 `data/processed/`，供三个模块共同读取。降水输入检查、输出质量报告分别放在 `precipitation/input/`、`precipitation/output/`；气温相应材料放在 `temperature/`。对齐核查及发布核验报告放在 `reports/`，不上传公网。年度检查点是本地断点续算资料，不随网页发布。

## 地理背景的适用范围

背景构建读取 `data/zoning/climate-sources.json` 等已整理依据，不依赖搜图或搜索候选缓存。分类采用教材尺度的区域概括：跨区并列，山地保留垂直差异；理论自然带不表示实际植被覆盖。未用本项目逐年温雨值推断正式区划归属。
# 降水数据脚本：由你在本机运行

当前 `build_data.py` 有三个命令：`inspect` 检查一个年度 NC 的元数据；`prepare-boundaries` 将下载的 DataV GeoJSON 转成用于降水格网统计的边界文件；`build` 逐年计算省级和下一级行政单元的降水统计。用户已成功运行三个命令，`build` 输出覆盖 1901—2025 年，省级 34、下一级 475。后续如需重建，仍只由用户执行。

已在本机确认 `E:\anaconda3\envs\python_gis\python.exe` 存在，且该环境目录中有 `xarray` 和 `scipy`。是否能打开此数据的实际 NetCDF 格式，仍须由本次用户运行结果确认。

在 PowerShell 中进入本作业目录，然后运行：

```powershell
& "E:\anaconda3\envs\python_gis\python.exe" ".\scripts\build_data.py" inspect --year 2025
```

默认读取 `D:\China_Pre_1901_2025_from_CRUv4.10\pre_2025.rar`，报告写到 `reports\source-inspection.json`。样本 NC 的临时占用预计接近 1 GiB；脚本要求临时目录至少有 2 GiB 空闲空间。如果系统临时目录空间不足，可先自行建立有空间的临时目录，再加 `--scratch "D:\你的临时目录"`。不要把临时目录放在 WPS 同步文件夹中。

2025 年报告已收到并核对：`pre(time,lat,lon)`、12 个月、原始 `int16`，`unit=0.1 mm`、`missing_value=-32768.0`。`build` 会先屏蔽缺测值，再按 0.1 倍解码为 mm/月，累加成每年降水量。

## build 的输入与当前状态

已从阿里云 DataV GeoAtlas 公共接口下载 36 个原始 GeoJSON 到 `data/boundaries/raw-datav/`：全国 34 个省级区域和南海要素、33 份省级下钻文件（共 475 个下一级区域）、全国轮廓与台湾省轮廓。台湾省的 `_full` 下钻文件在该接口返回 404，因此全国层仍能悬停台湾省，但点击后应提示下一级边界暂缺。原始 DataV 数据不能直接交给 `build`：它采用高德边界口径，坐标与降水 NC 格网需要对齐；脚本的 `prepare-boundaries` 用迭代近似法将 GCJ-02 坐标转为 WGS84，并统一属性字段。转换结果仍应人工与合规底图目视核对。

边界准备步骤已完成，先前使用的命令如下，无须为本次构建重复运行：

```powershell
& "E:\anaconda3\envs\python_gis\python.exe" ".\scripts\build_data.py" prepare-boundaries
```

已生成 `data/boundaries/provinces.geojson`、`data/boundaries/subregions.geojson` 和 `data/boundaries/boundary_report.json`；只读核查显示 509 个输出面的几何均有效。台湾省保留省级形状，但此来源没有其下一级文件。`build` 会拒绝无效面；不要直接用 `data/boundaries/raw-datav/` 下的原始文件运行。

默认处理 1901—2025 年，比较 1961—1990 与 1991—2020 两个等长时段。脚本逐年临时解压一个 NC、分块计算、检查格网和单位，输出到 `data/processed/rainfall_admin.json`，另写 `precipitation/output/build_report.json` 与 `data/processed/status.json`。省市统计采用格网中心归属和按纬度余弦加权；覆盖率指源栅格范围内行政区域采样格网的有效比例，不能代表国界外或栅格范围外岛礁的完整覆盖。

## 完整构建命令（已由用户运行）

以下命令已由用户在 PowerShell 中执行。它读取 `D:\China_Pre_1901_2025_from_CRUv4.10` 的年度压缩包，逐年写检查点，可中断后继续。我没有替用户运行降水计算。

```powershell
& "E:\anaconda3\envs\python_gis\python.exe" ".\scripts\build_data.py" build --provinces ".\data\boundaries\provinces.geojson" --subregions ".\data\boundaries\subregions.geojson"
```

运行前脚本会核验 1901—2025 年的压缩包、临时目录空闲空间、边界几何和比较时段。若你的系统临时目录空间不足，可加 `--scratch "D:\你选定的临时目录"`。临时目录不要设在 WPS 同步文件夹内。

长时间处理会在 `data/processed/checkpoints/` 为完成的年度写检查点；同一边界和覆盖阈值下中断后可继续，已完成的后续年份无需重复计算。首年仍会重新读取，以核对格网并重建分区栅格。不要手动修改检查点。

DataV GeoAtlas 的[官方说明](https://help.aliyun.com/zh/datav/datav-6-0/user-guide/datav-geoatlas-widget/)指出边界来自高德，可在线导出，供学习交流。原始文件接口是 `https://geo.datav.aliyun.com/areas_v3/bound/{adcode}_full.json`。页面公开展示地图时，还需单独核对底图审图号、版图要素与数据使用范围；DataV 原始矢量并不自动成为已审定的最终地图。处理脚本始终只由你运行。
# 仅补被覆盖门槛拦下的地区

已核查 2025 年原始格网与行政边界的行方向、格网中心和抽样区域，见 `reports/grid-alignment-audit.json`。现有数据中 39 个地区的全部年份为空，但都存在有效格网。补值脚本只计算这些空值，保留所有原有非空数值，并在低覆盖结果上记录 `data_quality=grid_sample_estimate`；此值仅代表有数据格网，不能解释为完整行政区均值。三沙市等极低覆盖区域在网页显示覆盖率与代表性提示。

先看计划（不处理原始数据）：

```powershell
$map = (Get-Location).Path
& 'E:\anaconda3\envs\python_gis\python.exe' "$map\scripts\fill_missing_regions.py" --plan
```

由数据持有者运行补值（会读取 1901—2025 年原始压缩包，完成后自动更新网页离线数据包）：

```powershell
$map = (Get-Location).Path
& 'E:\anaconda3\envs\python_gis\python.exe' "$map\scripts\fill_missing_regions.py"
```

脚本可从逐年检查点续跑。完成时备份旧结果为 `data/processed/rainfall_admin.before_missing_fill.json`，报告在 `precipitation/output/missing_fill_report.json`。原始 RAR 不修改。


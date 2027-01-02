# 更新记录

中文 | [English](changelog.md)

`swant --version` 显示版本号。修正错误时末位加一，增加功能时中间一位加一，旧版的配置文件不能再用时首位加一。

## 1.0.0（2027-01-02）

从这一版起重新编号，它的上一版是 4.2.0。4.2.0 的配置和结果仍可使用。

**安装**

- 用 `pip install swant` 从 PyPI 安装，GMT 由 conda-forge 提供（[安装](installation.zh.md)），不再需要下载仓库。
- 支持 Python 3.12 及以上版本，系统为 Linux、macOS 或带 WSL 2 的 Windows。
- 删去旧命令 `lant`。

**新功能**

- `swant example`：按已知模型合成虚构台阵的噪声记录，供试用（[算例](examples/basin_fault.zh.md)）。
- `swant twostep`：由速度图逐点反演 Vs（[两步法反演](guide/inversion.zh.md#两步法反演)）。
- `swant azimuthal`：区域台网的 Vsv 和方位各向异性（[方位各向异性](guide/azimuthal_anisotropy.zh.md)）。
- `swant clock`：由互相关检查台站时钟误差（[台站时钟](guide/correlation.zh.md#台站时钟)）。
- `swant checker --only`、`--without` 和 `--recover`：检验模型中的单个异常（[单个异常](guide/resolution.zh.md#单个异常)）。
- 可读入已测好的台对频散，单独使用或与 SWANT 的测量合并（[现成的频散](guide/data.zh.md#现成的频散)）。
- 面阵可分区取参考曲线，也可用 ZR、RZ 互相关取（[分区参考](guide/dispersion.zh.md#分区参考)）。
- `disp.exclude_pairs` 去掉个别台对，`inv.min_pairs` 设置每个周期至少需要的台对数。
- 模型另存为 NetCDF 文件（[文件](files.zh.md#4_inv)），逐日互相关可导出为 SAC 文件（`swant export-sac --daily`）。

**对结果的检查**

- `swant cc` 比较每个台各天的互相关，列出与其余各天不同的日期（`station_days.csv`）。
- `swant disp` 把台对的走时与经过中间台的两段之和比较，相差半周的超过 10 % 时给出提示；参考曲线被速度范围切断或离开清楚的脊时也会提示。
- `swant disp` 画出测线各处的参考曲线（`fj_reference_local.png`）。
- `swant inv` 说明数据是否支持起始模型中的低速层。
- `swant maps` 给出速度的随机误差（`sigma_kms`）。
- `swant clean` 列出每个台的噪声水平（`station_noise.csv`）。

**结果有变化的地方**

- **`swant inv` 的起始模型。** 求各周期的平均曲线时，扣除了参与台对随周期变化的影响。模型会改变，长周期台对少时变化最大。
- **模型深度。** 没有给出 `inv.depths_km` 时，固定半空间放在数据最长波长的深度。
- `swant init` 对测线建议更低的采样率，对区域台网建议的周期最长为 150 秒。
- 相速度的空间检查只用有合格值的台对，约千分之几的值会变。
- `disp.higher_mode_model` 改由互相关判断高阶从哪个频率开始出现。用了这项设置的结果在最低的几个频率上会变。

**其他改动**

- 所有图重新绘制，剖面沿台阵最长的方向和与之垂直的方向。
- 处理大台阵时，预处理、叠加、频散和反演所需的时间或内存减少。
- 数据中心限制请求时，`swant download` 不再继续请求，再次运行时接着下载。

## 更早的版本

- **4.2.0**（2026-12-26）：改用 GMT 画图；`swant starts`。
- **4.1.0**（2026-12-25）：按波计算的走时、地形、`swant orient`、第一高阶的改正、衰减。
- **4.0.0**（2026-12-24）：程序由 `lant` 改名为 SWANT；Love 波、联合反演、速度图、噪声源、Python 函数。
- **3.11**（2026-12-22）：`swant download`、`swant resolution`，以及沿测线变化的参考曲线。
- **3.9**（2026-12-20）：剔除与同频率平滑速度图不符的速度。
- **3.7**（2026-12-19）：平滑不再随网格间距变化。

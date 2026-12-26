# 测频散

中文 | [English](3_dispersion.md)

```bash
swant disp -c my.yaml
```

频率低的面波穿透更深，通常也更快。这一步在各个频率上测量每个台对的相速度和群速度。

## 核对参考曲线

波的相位每过一周重复一次，需要一条参考曲线来确定是哪一周。SWANT 在整个台阵的频率–贝塞尔（F-J）谱上拾取它。在 `figures/fj_reference.png` 上，黑线应当沿着基阶的脊走，通常就是最下面那条连续的脊。

![F-J 谱和参考曲线](../figures/tutorial/fj_reference.png)

走得不对时，有两项设置可以改：

![F-J 谱上的引导点和频带上限](../figures/fj_guide.png)

- **黑线走到了别的脊上**（图 a）。在正确的脊上给一个或几个点 `[频率, 速度]`：

  ```yaml
  disp:
    fj_points: [[0.45, 2.6], [2.0, 1.4]]
  ```

  如果高阶模式在较长一段频率上都更强，就在这一段的两侧各给一个点。

- **脊在频带中间就断了**（图 b）。限制参考曲线的频带：

  ```yaml
  disp:
    fj_band_hz: [0.3, 2.0]
  ```

完全看不到可用的脊时，可以[自己给模型或曲线](../howto/reference.zh.md)。`figures/reference_check.png` 把参考曲线与测得的群速度作比较，不一致的频率会在日志里给出警告。

## 看频散曲线

`figures/phase_curves.png` 和 `group_curves.png` 画出所有台对被接受的曲线、它们的中位数，以及每个频率的台对数。

![所有台对的相速度](../figures/tutorial/phase_curves.png)

好的曲线是平滑的，围绕参考曲线成一束；地下横向变化大的地方，这一束会宽一些。如果上方或下方另有一束，说明整周数可能错了，要核对那里的参考曲线。记下台对较多的频率范围，反演时要用。

## 看单个台对

`figures/pair_*.png` 显示几个台对是怎样测的：波形、沿能量脊拾取的群速度、沿波峰拾取的相速度。

![一个台对的测量](../figures/tutorial/pair.png)

## 剔除的值很多时

`figures/rejections.png` 显示各个频率上值被剔除的原因。

| 原因 | 怎么办 |
|---|---|
| `path_short` | 不用管，相对这个波长台间距太短 |
| `snr`、`no_arrival` | 增加天数，或者把频带收窄到 `ccf_sections.png` 上看得到波的范围 |
| `no_reference` | 把参考曲线延伸到这些频率 |
| `cycle_ambiguous`、`phase_slip`、`tomographic_residual` | 核对参考曲线 |
| `jackknife` | 测量值随时间变化，看 `ccf_time_*.png` |

全部原因见[文件](../files.zh.md#值被剔除的原因)。

测量方法见[方法 4](../methods/4_reference.zh.md)和[方法 5](../methods/5_dispersion.zh.md)。下一步：反演 Vs（[瑞雷波](rayleigh.zh.md#5-反演-vs)）或 Vsh（[Love 波](love.zh.md#5-从瑞雷波的模型开始)），或者不求深度，直接[画速度分布图](velocity_maps.zh.md#3-反演分布图)。

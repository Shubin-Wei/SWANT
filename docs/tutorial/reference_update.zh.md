# 更新参考曲线（选做）

中文 | [English](reference_update.md)

若 F-J 谱只在部分频段清晰，可先限制参考频段并完成首轮反演。为扩展测量频带，将 `output/4_inv/data/start_model.csv` 保存一份副本到配置文件旁（`output_dir` 之外），并设置：

```yaml
disp:
  reference: model
  reference_file: reference_model.csv
```

也可使用可信的外部一维 Vs 模型，或通过 `reference: file` 提供人工拾取曲线，文件格式见[输入与输出文件](../files.zh.md#swant-disp-的参考文件)。当横向变化强、一维参考在部分台对上不适用时，可用三维 `vs_model.csv` 的副本作一次参考。参考模型与反演使用一致的 `inv.vp_vs_ratio` 设置（[方法第 4 节](../methods/4_reference.zh.md)）。重新测量、检查频散结果，再反演并检验分辨率。

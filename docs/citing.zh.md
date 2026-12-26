# 怎样引用

中文 | [English](citing.md)

引用用到的方法，以及这个程序。

**程序。** 条目在 [CITATION.cff](../CITATION.cff)；在 GitHub 上点 “Cite this repository” 可得到 BibTeX 或 APA 格式。请写明版本（`swant --version`；每个 `params.yaml` 里也有记录）。

**方法。** 几乎每个结果都用到的：

| 用到什么 | 引用 |
|---|---|
| 互相关和两台法测量 | Bensen et al.（2007）；Lin et al.（2008） |
| 用 F-J 谱取参考曲线（`disp.reference: fj`） | Wang et al.（2019）；默认的 `disp.fj_method: mfj` 另加 Xi et al.（2021） |
| 三维反演 | Fang et al.（2015）；走时计算 Rawlinson & Sambridge（2005）；频散计算 Herrmann（2013） |
| 由 Vs 求 Vp 和密度（没有设 `inv.vp_vs_ratio` 时） | Brocher（2005） |

其他功能的文献，从[各方法的页面](tutorial.zh.md)进入对应的原理页查看。全部文献及其 DOI 见[参考文献](references.zh.md)。

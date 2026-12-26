# How to cite

[中文](citing.zh.md) | English

Cite the methods you used, and the program.

**The program.** The entry is in [CITATION.cff](../CITATION.cff); on GitHub, "Cite this repository" gives it as BibTeX or APA. State the version (`swant --version`; every `params.yaml` records it too).

**The methods.** Those that nearly every result rests on:

| What you used | Cite |
|---|---|
| Correlation and two-station measurement | Bensen et al. (2007); Lin et al. (2008) |
| Reference curve from the F-J spectrum (`disp.reference: fj`) | Wang et al. (2019); Xi et al. (2021) for `disp.fj_method: mfj`, the default |
| 3-D inversion | Fang et al. (2015); Rawlinson & Sambridge (2005) for the travel times; Herrmann (2013) for the dispersion calculation |
| Vp and density from Vs (unless `inv.vp_vs_ratio` is set) | Brocher (2005) |

The [page of each method](tutorial.md) links to its principle, which names the papers of the other functions. All publications with their DOI are in the [References](references.md).

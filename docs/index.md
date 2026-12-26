# SWANT

[中文](index.zh.md) | English

**SWANT** (*Surface-Wave Ambient Noise Tomography*) images the ground with the surface waves in ambient seismic noise. It takes continuous records or existing correlations through cross-correlation and dispersion measurement to velocity maps, 3-D shear-velocity models and radial anisotropy, with one command per step. It works for areal arrays and lines, from dense local arrays to regional networks.

## What you get

::::{grid} 2 2 4 4
:gutter: 4
:class-container: gallery

:::{grid-item-card} Velocity maps
:img-top: figures/gallery/maps.png
:img-alt: Phase-velocity maps
:link: tutorial/velocity_maps
:link-type: doc

One map of phase or group velocity for each period, without depth
:::

:::{grid-item-card} 3-D Vs
:img-top: figures/gallery/quick.png
:img-alt: Vs map
:link: tutorial/rayleigh
:link-type: doc

From Rayleigh waves, vertical records
:::

:::{grid-item-card} 3-D Vsh
:img-top: figures/gallery/love.png
:img-alt: Vsh map
:link: tutorial/love
:link-type: doc

From Love waves, two horizontal channels
:::

:::{grid-item-card} Radial anisotropy
:img-top: figures/gallery/joint.png
:img-alt: Recovered Vsh/Vsv
:link: tutorial/joint
:link-type: doc

Vsv and Vsh/Vsv from both waves together
:::
::::

Each result has a tutorial that can be followed on its own, with a comparison against the known answer; [Results compared](comparison.md) collects these comparisons and those with published models. Further pages cover [areal arrays, lines and regional networks](tutorial.md#kinds-of-array), [corrections](tutorial.md#corrections) such as those for noise from one side and for topography, [options of the inversion](tutorial.md#options-of-the-inversion) (group velocities, travel times of waves), and [tests of the model](tutorial.md#choose-and-test-the-model).

## From records to a model

Each box is one command, with the files it writes; click it for its page. The solid line is the way from records to a model, dashed steps are optional. Results are in `output/<step>/data`.

```{raw} html
:file: figures/flowchart.html
```

## Where to start

| You want to | Start with |
|---|---|
| see what the program gives | the [gallery](gallery.md) and the [comparisons](comparison.md) |
| try it | [installation](installation.md), then the [quick start](quickstart.md): a model in two minutes from synthetic records |
| process your own data | the [tutorials](tutorial.md), by the result you want |
| look up a setting or a formula | [parameters](parameters.md) and [methods](methods.md) |
| learn about noise and surface waves | the [background](basics.md), seven short chapters |

## Install

Linux, with [conda](https://docs.conda.io/projects/conda/en/latest/user-guide/index.html) and git:

```bash
git clone https://github.com/Shubin-Wei/SWANT.git
cd SWANT
conda env create -f environment.yml
conda activate swant
swant check
```

## Help and citation

Look in [Troubleshooting](troubleshooting.md) first. For questions and bug reports, [open an issue](https://github.com/Shubin-Wei/SWANT/issues) on GitHub. If SWANT contributes to a publication, please cite the software and the methods you used: see [How to cite](citing.md).

```{toctree}
:hidden:

Get started <installation>
Tutorials <tutorial>
Gallery <gallery>
Results compared <comparison>
Methods and parameters <reference>
Help <help>
```

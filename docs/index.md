# SWANT

[中文](index.zh.md) | English

**SWANT** (*Surface-Wave Ambient Noise Tomography*) images the ground with the surface waves in ambient seismic noise. It takes continuous records or existing correlations through cross-correlation and dispersion measurement to velocity maps, 3-D shear-velocity models and radial anisotropy, with one command per step. It works for areal arrays and lines, from dense local arrays to regional networks.

## Imaging methods

::::{grid} 2 2 3 3
:gutter: 4
:class-container: gallery

:::{grid-item-card} Rayleigh waves: Vs
:img-top: figures/gallery/quick.png
:img-alt: Vs map
:link: tutorial/rayleigh
:link-type: doc

3-D shear velocity from vertical records
:::

:::{grid-item-card} Love waves: Vsh
:img-top: figures/gallery/love.png
:img-alt: Vsh map
:link: tutorial/love
:link-type: doc

3-D Vsh from two horizontal channels
:::

:::{grid-item-card} Joint inversion: Vsv and Vsh/Vsv
:img-top: figures/gallery/joint.png
:img-alt: Recovered Vsh/Vsv
:link: tutorial/joint
:link-type: doc

Radial anisotropy from both waves
:::

:::{grid-item-card} Phase and group velocity maps
:img-top: figures/gallery/maps.png
:img-alt: Phase-velocity maps
:link: tutorial/velocity_maps
:link-type: doc

One map for each period, without depth
:::

:::{grid-item-card} Inversion of group velocities
:img-top: figures/gallery/group_velocity.png
:img-alt: Models from phase and group velocities
:link: tutorial/group_velocity
:link-type: doc

Vs from group velocities, alone or with phase velocities
:::

:::{grid-item-card} Inversion with wave travel times
:img-top: figures/gallery/waves.png
:img-alt: Models with rays and with waves
:link: tutorial/wave_travel_times
:link-type: doc

For bodies about as small as the wavelength
:::
::::

Each method has a tutorial that can be followed on its own, with a comparison against the known answer. [Results compared](comparison.md) collects these comparisons and those with published models. Further pages cover [areal arrays, lines and regional networks](tutorial.md#data-and-arrays), and [corrections](tutorial.md#corrections-and-tests) such as those for noise from one side and for topography.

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

Install <installation>
Tutorials <tutorial>
Gallery <gallery>
Results compared <comparison>
Methods and parameters <reference>
```

'''
=========================
= Author:   HAN Zexu    =
= Version:  2.2         =
= Date:     2026/11/22  =
=========================
Layout, fonts and line widths matched to Axx.pdf (PowerPoint, 878.76 x 853.2 pt).
Requires LuaLaTeX + fontspec/unicode-math, fonts: Times New Roman, Cambria Math.
'''

import numpy as np
import matplotlib
import matplotlib.pyplot as plt
from matplotlib.transforms import offset_copy
from matplotlib.backends.backend_pgf import FigureCanvasPgf
from pivdataprocessor.L01_base import PIVDataProcessorBase as pBase
from Q01_Plot.L02_cloud_plot import CloudFigure
from Q01_Plot.L00_tools import quickset, getplotpath
from Z01_VelocityDistribution.G01_fitted_slope import FittedSlope

# PDF 由 pgf + LuaLaTeX 输出，以便直接使用 Times New Roman / Cambria Math
matplotlib.backend_bases.register_backend('pdf', FigureCanvasPgf)

# -------------------------------
# region initialization
fig_path = getplotpath()
pBase.rm_and_create_directory(fig_path)
quickset()

FS = 20  # 全图统一字号 (pt)
plt.rcParams.update({
    # 字体：正文 Times New Roman，数学 Cambria Math（与 Axx.pdf 相同）
    "text.usetex": False,
    "pgf.texsystem": "lualatex",
    "pgf.rcfonts": False,
    "pgf.preamble": "\n".join([
        r"\usepackage{fontspec}",
        r"\usepackage[mathrm=sym]{unicode-math}",
        r"\setmainfont{Times New Roman}",
        r"\setmathfont{Cambria Math}",
    ]),
    "font.family": "serif",
    "font.size": FS,
    "axes.labelsize": FS,
    "xtick.labelsize": FS,
    "ytick.labelsize": FS,
    "legend.fontsize": FS,
    # 刻度数字用正文字体 + 连字符 "-4"，与参考图一致
    "axes.formatter.use_mathtext": False,
    "axes.unicode_minus": True,
    # 线宽 / 刻度 (pt)
    "axes.linewidth": 2.0,
    "xtick.major.width": 2.0, "ytick.major.width": 2.0,
    "xtick.major.size": 9.0,  "ytick.major.size": 9.0,
    "xtick.minor.width": 1.2, "ytick.minor.width": 1.2,
    "xtick.minor.size": 6.0,  "ytick.minor.size": 6.0,
    "xtick.major.pad": 7.5,   "xtick.minor.pad": 7.5,
    "ytick.major.pad": 5.5,   "ytick.minor.pad": 5.5,
})
# endregion
# -------------------------------

figformat = ".pdf"
cases = ['Case01', 'Case02', 'Case03', 'Case04', 'Case05', 'Case06']
d_array_nozzle = 12  # mm  (坐标按此归一化，轴标题写作 M)

figtitles = ['Axx', 'Ayy']
colorbarlabels = [r'$|A_{xx}|/|A_{xx}|_{\mathrm{max}}$',
                  r'$|A_{yy}|/|A_{yy}|_{\mathrm{max}}$']
fig_number = len(figtitles)

vmin, vmax = 0, 1
contour_levels = [0.4, 0.6, 0.8]
contour_lw = 1.5
clabel_fontsize = 16
panel_labels = ['a', 'b', 'c', 'd', 'e', 'f']

# ---------------------------------------------------------------
# 版面几何：全部取自 Axx.pdf 实测值 (pt，原点在左上角)
# ---------------------------------------------------------------
PAGE_W, PAGE_H = 878.76, 853.2
AX_W, AX_H = 323.8, 186.2                  # 8 x 4.6 数据单位，等比例
AX_LEFT = [75.9, 517.8]                    # 两列
AX_TOP = [33.1, 273.4, 510.7]              # 三行
CBAR_BOX = (182.2, 769.4, 587.7, 21.25)    # left, top, width, height
YLABEL_X = (51.4 - 75.9) / AX_W            # y/M 右缘（axes 坐标）
XLABEL_Y = -37.8 / AX_H                    # x/M 上缘（axes 坐标）
CBAR_LABEL_Y = -(828.3 - 790.65) / 21.25   # 色条标题上缘（cax 坐标）
PANEL_DX, PANEL_DY = -51.1, -1.0           # (a) 左缘 / 基线相对子图左上角 (pt)


def pt_box(left, top, w, h):
    '''pt (top-left origin) -> figure fraction [l, b, w, h].'''
    return [left/PAGE_W, 1 - (top + h)/PAGE_H, w/PAGE_W, h/PAGE_H]


def get_ax(CF, i):
    '''Return the i-th panel axes of a CloudFigure.'''
    for name in ('axes', 'axs', 'ax'):
        axs = getattr(CF, name, None)
        if axs is not None:
            return np.ravel(axs)[i]
    fig = getattr(CF, 'fig', None) or plt.gcf()
    return fig.axes[i]


def add_labeled_contour(CF, i, X, Y, Z):
    '''Contour lines with value labels; X, Y, Z in the same (nx, ny) layout as add_cloud.'''
    ax = get_ax(CF, i)
    cs = ax.contour(X.T, Y.T, Z.T, levels=contour_levels,
                    colors='k', linestyles='-', linewidths=contour_lw)
    ax.clabel(cs, fmt='%.1f', fontsize=clabel_fontsize,
              inline=True, inline_spacing=2)
    return cs


CFs = [
    CloudFigure(
        nrows=3, ncols=2,
        figsize=(PAGE_W/72*2.54, PAGE_H/72*2.54),
        figsize_unit='cm',
        cmap="turbo",
        panel_fontsize=FS,
        wspace=0.3,
        hspace=0.25,
    )
    for _ in range(fig_number)
]

max_values = np.zeros(shape=(fig_number, len(cases)))
min_values = np.zeros(shape=(fig_number, len(cases)))

for case_number, case in enumerate(cases):
    pBase.load_case(case)
    fs = FittedSlope(case)
    fs.load_fitted()
    print(case)

    left, right = pBase.CaseInfo.Effective_Range[0]
    bottom, up = pBase.CaseInfo.Effective_Range[1]
    X = pBase.X[0][left:right, bottom:up]/d_array_nozzle
    Y = pBase.X[1][left:right, bottom:up]/d_array_nozzle

    # fig 0: |S11| normalized
    S11 = -fs.fit_avg_dUdX[0][0][left:right, bottom:up]
    N_S11 = S11/np.nanmax(S11)
    # fig 1: S22 normalized
    S22 = fs.fit_avg_dUdX[1][1][left:right, bottom:up]
    N_S22 = S22/np.nanmax(S22)

    for fig_id, field in enumerate([N_S11, N_S22]):
        max_values[fig_id, case_number] = np.nanmax(field)
        min_values[fig_id, case_number] = np.nanmin(field)
        CF = CFs[fig_id]
        CF.add_cloud(case_number, X, Y, field, vmin=vmin, vmax=vmax, interpolation="none")
        add_labeled_contour(CF, case_number, X, Y, field)

'End'
for fig_id, CF in enumerate(CFs):
    print(f'fig_id={fig_id}')
    print(np.nanmin(min_values[fig_id]))
    print(np.nanmax(max_values[fig_id]))

    for i in range(len(cases)):
        CF.set_equal_axis(i)
        CF.set_axis(i, xlim=(-4, 4), ylim=(-2.3, 2.3),
                    xlabel=r'$x/M$' if i >= 4 else None,       # 只在最后一行
                    ylabel=r'$y/M$' if i % 2 == 0 else None,   # 只在第一列
                    xticks=[-4, -2, 0, 2, 4], yticks=[-2, 0, 2])

    CF.add_colorbar(
        label=colorbarlabels[fig_id],
        position=pt_box(*CBAR_BOX),
        ticks=[0, 0.2, 0.4, 0.6, 0.8, 1.0],
        fontsize=FS,
    )
    CF.set_margins(left=0.07, right=0.93, top=0.95, bottom=0.25)

    # ---- 以下覆盖 CF 的版面，逐项对齐 Axx.pdf ----
    fig = get_ax(CF, 0).figure
    for i in range(len(cases)):
        ax = get_ax(CF, i)
        r, c = divmod(i, 2)
        ax.set_position(pt_box(AX_LEFT[c], AX_TOP[r], AX_W, AX_H))
        ax.minorticks_on()
        ax.tick_params(which='both', direction='in', top=True, right=True, labelsize=FS)
        ax.set_xticks([-4, -2, 0, 2, 4])
        ax.set_yticks([-2, 0, 2])
        ax.set_xticks(np.arange(-3, 4, 2), minor=True)
        ax.set_yticks([-1, 1], minor=True)
        if ax.get_ylabel():
            ax.set_ylabel(ax.get_ylabel(), fontsize=FS)
            ax.yaxis.set_label_coords(YLABEL_X, 0.5)
        if ax.get_xlabel():
            ax.set_xlabel(ax.get_xlabel(), fontsize=FS)
            ax.xaxis.set_label_coords(0.5, XLABEL_Y)
        # 子图标号 (a)：括号正体、字母斜体，Times New Roman
        ax.text(0, 1, rf'(\textit{{{panel_labels[i]}}})', fontsize=FS,
                ha='left', va='baseline',
                transform=offset_copy(ax.transAxes, fig=fig,
                                      x=PANEL_DX, y=PANEL_DY, units='points'))

    # 色条：贯穿全高的刻度线，无副刻度
    cax = fig.axes[-1]
    cax.set_position(pt_box(*CBAR_BOX))
    cax.minorticks_off()
    cax.tick_params(axis='x', which='major', direction='in', length=CBAR_BOX[3],
                    width=2.0, pad=5.5, labelsize=FS, top=False, bottom=True)
    for sp in cax.spines.values():
        sp.set_linewidth(2.0)
    cax.set_xlabel(colorbarlabels[fig_id], fontsize=FS)
    cax.xaxis.set_label_coords(0.5, CBAR_LABEL_Y)

    CF.save(f"{fig_path}/{figtitles[fig_id]}{figformat}")
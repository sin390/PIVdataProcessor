'''
=========================
= Author:   HAN Zexu    =
= Version:  2.0         =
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
from pivdataprocessor.A01_toolbox import nanmean_filter2d
from Z02_Reynolds_Stress.G01_reynolds_stress import ReynoldsStress as RS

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
    # 刻度数字用正文字体 (Times New Roman)，负号用 U+2212 "−"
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

figtitles = ['urms', 'vrms']
# 与 urms.pdf / vrms.pdf 一致：相对平均值的偏差，单位 %
colorbarlabels = [r'$\Delta u_{\mathrm{rms}}$ (\%)',
                  r'$\Delta v_{\mathrm{rms}}$ (\%)']
fig_number = len(figtitles)

filter_size = 8
cmap = 'bwr'
vmin, vmax = -25, 25                       # %
contour_levels = [-10, -5, 5, 10]          # %
cbar_ticks = [-25, -15, -5, 5, 15, 25]     # %
contour_lw = 1.5
clabel_fontsize = 16
# 等值线数值：整数，负号用 U+2212（与刻度一致）
clabel_fmt = lambda v: f'{v:.0f}'.replace('-', '\N{MINUS SIGN}')
# 等值线数值的去重：标注中心间距 < CLABEL_MIN_DIST，或离数据边界 < CLABEL_EDGE_MARGIN 的删去 (pt)
CLABEL_MIN_DIST = 2.2*clabel_fontsize
CLABEL_EDGE_MARGIN = 0.7*clabel_fontsize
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
    '''Contour lines with value labels; X, Y, Z in the same (nx, ny) layout as add_cloud.
    Labels that crowd each other or sit on the data boundary are dropped.'''
    ax = get_ax(CF, i)
    cs = ax.contour(X.T, Y.T, Z.T, levels=contour_levels,
                    colors='k', linestyles='-', linewidths=contour_lw)

    # 1) 先取 clabel 自动给出的候选位置（不断线）
    tmp = ax.clabel(cs, fmt=clabel_fmt, fontsize=clabel_fontsize, inline=False)
    cand = [t.get_position() for t in tmp]
    for t in tmp:
        t.remove()

    # 2) 在 pt 尺度上筛选（最终版面 1 数据单位 = AX_W/8 pt）
    pt = 8/AX_W                                   # 1 pt 对应的数据单位
    xlo, xhi = max(np.nanmin(X), -4), min(np.nanmax(X), 4)
    ylo, yhi = max(np.nanmin(Y), -2.3), min(np.nanmax(Y), 2.3)
    def edge_dist(p):
        return min(p[0] - xlo, xhi - p[0], p[1] - ylo, yhi - p[1])
    cand = [p for p in cand if edge_dist(p) >= CLABEL_EDGE_MARGIN*pt]
    cand.sort(key=edge_dist, reverse=True)        # 离边界远的优先保留
    kept = []
    for p in cand:
        if all(np.hypot(p[0]-q[0], p[1]-q[1]) >= CLABEL_MIN_DIST*pt for q in kept):
            kept.append(p)

    # 3) 只在保留的位置重新加标注（断线）
    if kept:
        ax.clabel(cs, fmt=clabel_fmt, fontsize=clabel_fontsize,
                  inline=True, inline_spacing=3.5, manual=kept)
    return cs


CFs = [
    CloudFigure(
        nrows=3, ncols=2,
        figsize=(PAGE_W/72*2.54, PAGE_H/72*2.54),
        figsize_unit='cm',
        cmap=cmap,
        panel_fontsize=FS,
        wspace=0.3,
        hspace=0.25,
    )
    for _ in range(fig_number)
]

max_values = np.zeros(shape=(fig_number, len(cases)))
min_values = np.zeros(shape=(fig_number, len(cases)))

for case_number, case in enumerate(cases):
    rs = RS(case)
    rs.load()
    print(case)

    left, right = pBase.CaseInfo.Effective_Range[0]
    bottom, up = pBase.CaseInfo.Effective_Range[1]
    X = pBase.X[0][left:right, bottom:up]/d_array_nozzle
    Y = pBase.X[1][left:right, bottom:up]/d_array_nozzle

    fields = []
    for name, rr in (('u', rs.uu), ('v', rs.vv)):
        rms_avg = np.mean(np.sqrt(rr[left:right, bottom:up]))
        rms = nanmean_filter2d(np.sqrt(rr), filter_size)[left:right, bottom:up]
        fields.append(100*(rms - rms_avg)/rms_avg)          # %
        print(f'case_number={case_number}, {name}_rms_avg={rms_avg}')
    print(f'case_number={case_number}, ratio={np.mean(np.sqrt(rs.uu[left:right, bottom:up]))/np.mean(np.sqrt(rs.vv[left:right, bottom:up]))}')

    for fig_id, field in enumerate(fields):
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
        ticks=cbar_ticks,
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
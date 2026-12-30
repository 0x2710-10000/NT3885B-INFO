# -*- coding: utf-8 -*-
"""
NT3885B  WDFN5x6-14L  (14 side pins + 3 exposed pads = 17 pads)
封装生成脚本 —— 所有尺寸集中在 P 里，改一个数重跑即可。

尺寸来源:
  参考图 C:\\Users\\Administrator\\Desktop\\NT3885B引脚布局封装参考.png
  像素测量 -> 以本体外形 5.00mm(引脚排列方向) x 6.00mm(两排间距) 定标 -> 等比例反算
  15/16/17 号焊盘宽高/间距按用户卡尺实测修正
"""
import os, csv

OUT = os.path.dirname(os.path.abspath(__file__))

# ============================ 参数区 ============================
P = dict(
    # ---- 本体 ----
    body_x      = 6.00,     # X 方向外形（两排引脚之间的距离方向）
    body_y      = 5.00,     # Y 方向外形（引脚排列方向）
    body_h      = 0.75,     # 总高（WDFN: <=0.80）
    standoff    = 0.05,     # 站高 A1

    # ---- 侧边引脚 1..14 ----
    n_side      = 7,        # 每排引脚数
    pitch       = 0.70,     # 引脚间距（参考图反算 0.6997）
    term_w      = 0.30,     # 器件端子宽 b（实测 0.297）
    term_l      = 0.63,     # 器件端子长 L（实测 0.634）
    land_w      = 0.30,     # PCB 焊盘宽
    land_toe    = 0.15,     # 焊盘伸出本体外的 toe
    land_heel   = -0.02,    # 焊盘向本体内的追加量（取负=比端子短 0.02，
                            # 把 LX 到 2/6 脚的铜箔间隙从 0.30 拉到 0.35）

    # ---- 底部功率焊盘: 15 LX / 16 VIN / 17 GND ----
    p15 = dict(num="15", name="LX",  x=-1.29, y= 0.00, w=1.50, h=3.85),
    p16 = dict(num="16", name="VIN", x= 0.96, y=-1.39, w=2.00, h=1.05),
    p17 = dict(num="17", name="GND", x= 0.96, y= 0.73, w=2.00, h=2.45),

    # ---- 其它 ----
    silk_w      = 0.12,
    silk_clear  = 0.06,     # 丝印与本体边缘间隙
    court       = 0.35,     # courtyard 外扩
    fab_w       = 0.10,
    roundratio  = 0.25,     # 引脚焊盘圆角比例

    # ---- 焊接裕量（防短路）----
    # 铜箔保持与器件端子等宽(0.30)，靠"锡膏开窗"控制锡量：
    # 侧脚锡膏缩窄 0.02 / 缩短 0.08；底面大焊盘分格开窗，覆盖率 ~55~63%
    window_paste  = True,
    paste_side_w  = 0.28,   # 侧脚锡膏宽
    paste_side_l  = 0.68,   # 侧脚锡膏长
    paste_margin  = 0.15,   # 大焊盘：锡膏窗口距焊盘边缘的留边
    paste_rib     = 0.15,   # 大焊盘：窗口之间的网格筋宽
    paste_grid    = {"p15": (2, 4), "p16": (2, 1), "p17": (2, 2)},  # (列, 行)
)

# 引脚名（1..17）。pin8 在参考图中被水印遮挡，标 TBD，确认后改这里重跑。
PIN_NAMES = {
    1: "PGND",  2: "PGND",  3: "LG2",  4: "BST",  5: "VCC",  6: "VDD5",
    7: "LG1",   8: "COMP",  9: "CSP", 10: "VOUT", 11: "DM",  12: "DP",
    13: "CC1", 14: "CC2",  15: "LX",  16: "VIN",  17: "GND",
}
PIN_TYPES = {  # KiCad 电气类型
    1: "power_in", 2: "power_in", 3: "output", 4: "passive", 5: "power_in",
    6: "power_out", 7: "output", 8: "passive", 9: "input", 10: "input",
    11: "bidirectional", 12: "bidirectional", 13: "bidirectional",
    14: "bidirectional", 15: "passive", 16: "power_in", 17: "power_in",
}

MODEL_FILE = "NT3885B_WDFN5x6-14L.step"


# ======================= 坐标计算 =======================
def side_pads(p):
    """返回 ([(num, x, y)], land_len, x_left, x_right)，KiCad 坐标 +Y 向下"""
    half_span = (p["n_side"] - 1) * p["pitch"] / 2.0
    land_len = p["land_toe"] + p["term_l"] + p["land_heel"]
    x_left = -(p["body_x"] / 2) - p["land_toe"] + land_len / 2
    x_right = +(p["body_x"] / 2) + p["land_toe"] - land_len / 2
    out = []
    for i in range(p["n_side"]):                       # 1..7 左列 自上而下
        out.append((i + 1, x_left, -half_span + i * p["pitch"]))
    for i in range(p["n_side"]):                       # 8..14 右列 自下而上
        out.append((8 + i, x_right, half_span - i * p["pitch"]))
    return out, land_len, x_left, x_right


PADS, LAND_LEN, XL, XR = side_pads(P)
PAD_HALF_SPAN = (P["n_side"] - 1) * P["pitch"] / 2.0


# ======================= 锡膏开窗helper =======================
def _paste_rect(x, y, w, h, stamp):
    """侧脚锡膏：单个居中矩形"""
    return ('  (fp_rect (start %.3f %.3f) (end %.3f %.3f)'
            ' (stroke (width 0) (type solid)) (fill solid) (layer "F.Paste") (tstamp %s))'
            % (x - w / 2, y - h / 2, x + w / 2, y + h / 2, stamp))


def paste_windows(d, nx, ny, margin, rib):
    """把一个大焊盘分成 nx*ny 个锡膏窗口，返回 [(x1,y1,x2,y2)]（绝对坐标）"""
    aw = d["w"] - 2 * margin
    ah = d["h"] - 2 * margin
    cw = (aw - (nx - 1) * rib) / nx
    ch = (ah - (ny - 1) * rib) / ny
    x0 = d["x"] - aw / 2
    y0 = d["y"] - ah / 2
    out = []
    for iy in range(ny):
        for ix in range(nx):
            x1 = x0 + ix * (cw + rib)
            y1 = y0 + iy * (ch + rib)
            out.append((x1, y1, x1 + cw, y1 + ch))
    return out


def paste_ratio(d, nx, ny, margin, rib):
    return (nx * ny * ((d["w"] - 2 * margin - (nx - 1) * rib) / nx)
            * ((d["h"] - 2 * margin - (ny - 1) * rib) / ny)) / (d["w"] * d["h"])


# ======================= KiCad footprint =======================
def kicad_footprint(p):
    L = []
    a = L.append
    uid = [0]

    def ts():
        uid[0] += 1
        return "%08x-0000-4000-8000-%012x" % (uid[0], uid[0])

    a('(footprint "NT3885B_WDFN5x6-14L"')
    a('  (version 20221018)')
    a('  (generator pcbnew)')
    a('  (layer "F.Cu")')
    a('  (descr "EOSMEM NT3885B QC3.0 sync buck, WDFN5x6-14L: body 6.0x5.0mm, '
      '14 pins pitch %.2fmm + 3 exposed pads (15 LX / 16 VIN / 17 GND). '
      'Generated from datasheet pinout screenshot scaled by 5x6mm body, '
      'power pads refined by caliper measurement.")' % p["pitch"])
    a('  (tags "DFN WDFN 5x6 14L NT3885B EOSMEM QC3.0 buck")')
    a('  (attr smd)')

    a('  (fp_text reference "REF**" (at 0 %.2f) (layer "F.SilkS")'
      ' (effects (font (size 0.8 0.8) (thickness 0.12))) (tstamp %s))'
      % (-(p["body_y"] / 2 + 1.15), ts()))
    a('  (fp_text value "NT3885B" (at 0 %.2f) (layer "F.Fab")'
      ' (effects (font (size 0.8 0.8) (thickness 0.12))) (tstamp %s))'
      % ((p["body_y"] / 2 + 1.15), ts()))

    bx, by = p["body_x"] / 2, p["body_y"] / 2

    # ---- F.Fab: 本体外形 + pin1 圆点 ----
    fab = [(-bx, -by), (bx, -by), (bx, by), (-bx, by)]
    for i in range(4):
        x1, y1 = fab[i]
        x2, y2 = fab[(i + 1) % 4]
        a('  (fp_line (start %.3f %.3f) (end %.3f %.3f) (stroke (width %.2f) (type solid))'
          ' (layer "F.Fab") (tstamp %s))' % (x1, y1, x2, y2, p["fab_w"], ts()))
    a('  (fp_circle (center %.3f %.3f) (end %.3f %.3f) (stroke (width 0.1) (type solid))'
      ' (fill none) (layer "F.Fab") (tstamp %s))'
      % (-bx + 0.45, -by + 0.45, -bx + 0.75, -by + 0.45, ts()))

    # ---- F.SilkS: 上下两条边 + 四角短竖线，避开焊盘；左上角竖线加长 = pin1 标记 ----
    sy = by + p["silk_clear"] + p["silk_w"] / 2
    sx = bx + p["silk_clear"] + p["silk_w"] / 2
    for yy in (-sy, sy):
        a('  (fp_line (start %.3f %.3f) (end %.3f %.3f) (stroke (width %.2f) (type solid))'
          ' (layer "F.SilkS") (tstamp %s))' % (-sx, yy, sx, yy, p["silk_w"], ts()))
    for xx in (-sx, sx):
        for yy in (-sy, sy):
            s_len = 0.60 if (xx < 0 and yy < 0) else 0.30
            y2 = yy - s_len if yy < 0 else yy + s_len
            a('  (fp_line (start %.3f %.3f) (end %.3f %.3f) (stroke (width %.2f) (type solid))'
              ' (layer "F.SilkS") (tstamp %s))' % (xx, yy, xx, y2, p["silk_w"], ts()))

    # ---- F.CrtYd ----
    cx, cy = bx + p["court"], by + p["court"]
    for (x1, y1, x2, y2) in [(-cx, -cy, cx, -cy), (cx, -cy, cx, cy),
                             (cx, cy, -cx, cy), (-cx, cy, -cx, -cy)]:
        a('  (fp_line (start %.3f %.3f) (end %.3f %.3f) (stroke (width 0.05) (type solid))'
          ' (layer "F.CrtYd") (tstamp %s))' % (x1, y1, x2, y2, ts()))

    # ---- 侧边焊盘 1..14 ----
    for num, x, y in PADS:
        if p["window_paste"]:
            a('  (pad "%d" smd roundrect (at %.3f %.3f) (size %.3f %.3f)'
              ' (layers "F.Cu" "F.Mask") (roundrect_rratio %.2f) (tstamp %s))'
              % (num, x, y, LAND_LEN, p["land_w"], p["roundratio"], ts()))
            a(_paste_rect(x, y, p["paste_side_l"], p["paste_side_w"], ts()))
        else:
            a('  (pad "%d" smd roundrect (at %.3f %.3f) (size %.3f %.3f)'
              ' (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio %.2f) (tstamp %s))'
              % (num, x, y, LAND_LEN, p["land_w"], p["roundratio"], ts()))

    # ---- 底部功率焊盘 15/16/17 ----
    for key in ("p15", "p16", "p17"):
        d = p[key]
        if p["window_paste"]:
            a('  (pad "%s" smd roundrect (at %.3f %.3f) (size %.3f %.3f)'
              ' (layers "F.Cu" "F.Mask") (roundrect_rratio 0.08) (tstamp %s))'
              % (d["num"], d["x"], d["y"], d["w"], d["h"], ts()))
            nx, ny = p["paste_grid"][key]
            for (x1, y1, x2, y2) in paste_windows(d, nx, ny, p["paste_margin"], p["paste_rib"]):
                a('  (fp_rect (start %.3f %.3f) (end %.3f %.3f)'
                  ' (stroke (width 0) (type solid)) (fill solid) (layer "F.Paste") (tstamp %s))'
                  % (x1, y1, x2, y2, ts()))
        else:
            a('  (pad "%s" smd roundrect (at %.3f %.3f) (size %.3f %.3f)'
              ' (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.08) (tstamp %s))'
              % (d["num"], d["x"], d["y"], d["w"], d["h"], ts()))

    a('  (model "%s" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))'
      % MODEL_FILE)
    a(')')
    return "\n".join(L) + "\n"


# ======================= KiCad symbol =======================
def kicad_symbol(p):
    L = []
    a = L.append
    a('(kicad_symbol_lib (version 20220914) (generator kicad_symbol_editor)')
    a('  (symbol "NT3885B"')
    a('    (pin_names (offset 1.016))')
    a('    (in_bom yes) (on_board yes)')
    a('    (property "Reference" "U" (at 0 14.605 0) (effects (font (size 1.27 1.27))))')
    a('    (property "Value" "NT3885B" (at 0 -15.875 0) (effects (font (size 1.27 1.27))))')
    a('    (property "Footprint" "NT3885B:NT3885B_WDFN5x6-14L" (at 0 -18.415 0)'
      ' (effects (font (size 1.27 1.27)) hide))')
    a('    (property "Datasheet" "EOSMEM NT3885B (not public, contact vendor)" (at 0 0 0)'
      ' (effects (font (size 1.27 1.27)) hide))')
    a('    (property "Description" "QC2.0/QC3.0 + Type-C 5V3A synchronous buck, '
      '9-30V in, 3A out, 125kHz" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))')
    a('    (symbol "NT3885B_0_1"')
    a('      (rectangle (start -10.16 11.43) (end 10.16 -11.43)'
      ' (stroke (width 0.254) (type default)) (fill (type background)))')
    a('    )')
    a('    (symbol "NT3885B_1_1"')

    ys = [7.62, 5.08, 2.54, 0, -2.54, -5.08, -7.62]
    for i, y in enumerate(ys):                       # 左列 1..7
        n = i + 1
        a('      (pin %s line (at -12.7 %.2f 0) (length 2.54)'
          ' (name "%s" (effects (font (size 1.27 1.27))))'
          ' (number "%d" (effects (font (size 1.27 1.27)))))'
          % (PIN_TYPES[n], y, PIN_NAMES[n], n))
    for i, y in enumerate(ys):                       # 右列 14..8
        n = 14 - i
        a('      (pin %s line (at 12.7 %.2f 180) (length 2.54)'
          ' (name "%s" (effects (font (size 1.27 1.27))))'
          ' (number "%d" (effects (font (size 1.27 1.27)))))'
          % (PIN_TYPES[n], y, PIN_NAMES[n], n))
    for n, x in ((15, -5.08), (16, 0.0), (17, 5.08)):  # 底部功率脚
        a('      (pin %s line (at %.2f -13.97 90) (length 2.54)'
          ' (name "%s" (effects (font (size 1.27 1.27))))'
          ' (number "%d" (effects (font (size 1.27 1.27)))))'
          % (PIN_TYPES[n], x, PIN_NAMES[n], n))
    a('    )')
    a('  )')
    a(')')
    return "\n".join(L) + "\n"


# ======================= pads.csv =======================
def write_csv(p):
    rows = []
    pw, pl = (p["paste_side_w"], p["paste_side_l"]) if p["window_paste"] else (p["land_w"], LAND_LEN)
    for num, x, y in PADS:
        rows.append(dict(pad=num, name=PIN_NAMES[num], type="side-pin",
                         x_mm=round(x, 3), y_mm=round(y, 3),
                         w_mm=round(LAND_LEN, 3), h_mm=round(p["land_w"], 3),
                         paste_w_mm=round(pl, 3), paste_h_mm=round(pw, 3),
                         paste_pct=100 if not p["window_paste"] else
                         round(100 * pl * pw / (LAND_LEN * p["land_w"])),
                         shape="roundrect", layer="F.Cu"))
    for key in ("p15", "p16", "p17"):
        d = p[key]
        if p["window_paste"]:
            nx, ny = p["paste_grid"][key]
            pct = round(100 * paste_ratio(d, nx, ny, p["paste_margin"], p["paste_rib"]))
            note = "%dx%d windows" % (nx, ny)
        else:
            pct, note = 100, "1:1"
        rows.append(dict(pad=d["num"], name=d["name"], type="exposed-pad",
                         x_mm=d["x"], y_mm=d["y"], w_mm=d["w"], h_mm=d["h"],
                         paste_w_mm="", paste_h_mm="", paste_pct=pct,
                         shape="roundrect", layer="F.Cu"))
    path = os.path.join(OUT, "pads.csv")
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["pad", "name", "type", "x_mm", "y_mm",
                                          "w_mm", "h_mm", "paste_w_mm", "paste_h_mm",
                                          "paste_pct", "shape", "layer"])
        w.writeheader()
        w.writerows(rows)
    return path


# ======================= DXF =======================
def write_dxf(p):
    import ezdxf
    doc = ezdxf.new("R2010", setup=False)
    for name, color in (("PADS", 1), ("BODY", 3), ("COURTYARD", 5), ("SILK", 4)):
        doc.layers.add(name, color=color)
    msp = doc.modelspace()

    def rect(cx, cy, w, h, layer):
        pts = [(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2),
               (cx + w / 2, cy + h / 2), (cx - w / 2, cy + h / 2)]
        msp.add_lwpolyline(pts, close=True, dxfattribs={"layer": layer})

    for num, x, y in PADS:
        rect(x, -y, LAND_LEN, p["land_w"], "PADS")      # DXF Y 轴向上，取反
        msp.add_text(str(num), height=0.25,
                     dxfattribs={"layer": "PADS"}).set_placement((x + 0.20, -y + 0.20))
    for key in ("p15", "p16", "p17"):
        d = p[key]
        rect(d["x"], -d["y"], d["w"], d["h"], "PADS")
        msp.add_text(d["name"], height=0.3,
                     dxfattribs={"layer": "PADS"}).set_placement((d["x"] - 0.3, -d["y"] - 0.1))
    rect(0, 0, p["body_x"], p["body_y"], "BODY")
    rect(0, 0, p["body_x"] + 2 * p["court"], p["body_y"] + 2 * p["court"], "COURTYARD")
    path = os.path.join(OUT, "footprint.dxf")
    doc.saveas(path)
    return path


# ======================= 预览图 =======================
def write_preview(p):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch, Rectangle

    fig, ax = plt.subplots(figsize=(9.5, 8.0), dpi=200)
    bx, by = p["body_x"] / 2, p["body_y"] / 2

    ax.add_patch(Rectangle((-bx, -by), p["body_x"], p["body_y"],
                           fill=False, ec="0.35", lw=1.0, ls="--"))
    for num, x, y in PADS:
        ax.add_patch(FancyBboxPatch((x - LAND_LEN / 2, y - p["land_w"] / 2),
                                    LAND_LEN, p["land_w"],
                                    boxstyle="round,pad=0,rounding_size=0.06",
                                    fc="#c0392b", ec="#7b241c", lw=0.5))
        lbl_x = x - LAND_LEN / 2 - 0.42 if x < 0 else x + LAND_LEN / 2 + 0.16
        ax.text(lbl_x, y, str(num), fontsize=7, va="center",
                ha="right" if x < 0 else "left", color="#7b241c")
    for key in ("p15", "p16", "p17"):
        d = p[key]
        ax.add_patch(FancyBboxPatch((d["x"] - d["w"] / 2, d["y"] - d["h"] / 2),
                                    d["w"], d["h"],
                                    boxstyle="round,pad=0,rounding_size=0.08",
                                    fc="#2e86c1", ec="#1b4f72", lw=0.7, alpha=0.85))
        ax.text(d["x"], d["y"], "%s  %s\n%.2f x %.2f" % (d["num"], d["name"], d["w"], d["h"]),
                fontsize=7, color="white", ha="center", va="center", weight="bold")
    ax.add_patch(Rectangle((-bx - p["court"], -by - p["court"]),
                           p["body_x"] + 2 * p["court"], p["body_y"] + 2 * p["court"],
                           fill=False, ec="#8e44ad", lw=0.7, ls=":"))

    # ---- 锡膏开窗（白框 = F.Paste）----
    if p["window_paste"]:
        for num, x, y in PADS:
            ax.add_patch(Rectangle((x - p["paste_side_l"] / 2, y - p["paste_side_w"] / 2),
                                   p["paste_side_l"], p["paste_side_w"],
                                   fill=False, ec="white", lw=0.6))
        for key in ("p15", "p16", "p17"):
            d = p[key]
            nx, ny = p["paste_grid"][key]
            for (x1, y1, x2, y2) in paste_windows(d, nx, ny, p["paste_margin"], p["paste_rib"]):
                ax.add_patch(Rectangle((x1, y1), x2 - x1, y2 - y1,
                                       fill=True, fc="white", alpha=0.45,
                                       ec="white", lw=0.6))

    def dim(y, x1, x2, txt, dy=-0.28):
        ax.annotate("", xy=(x1, y), xytext=(x2, y),
                    arrowprops=dict(arrowstyle="<->", lw=0.7, color="0.2"))
        ax.text((x1 + x2) / 2, y + dy, txt, ha="center", va="top", fontsize=7.5, color="0.2")

    dim(-by - 0.30, -bx, bx, "6.00 (body)")
    dim(by + 0.30, -bx, bx, "land %.2f   pitch %.2f" % (LAND_LEN, p["pitch"]), dy=0.10)
    ax.annotate("", xy=(-bx - 0.35, -PAD_HALF_SPAN), xytext=(-bx - 0.35, PAD_HALF_SPAN),
                arrowprops=dict(arrowstyle="<->", lw=0.7, color="0.2"))
    ax.text(-bx - 0.48, 0, "span %.2f\n7 x %.2f" % (2 * PAD_HALF_SPAN, p["pitch"]),
            rotation=90, fontsize=7, va="center", ha="right", color="0.2")
    ax.annotate("", xy=(bx + 0.50, -by), xytext=(bx + 0.50, by),
                arrowprops=dict(arrowstyle="<->", lw=0.7, color="0.2"))
    ax.text(bx + 0.70, 0, "5.00 (body)", rotation=90, fontsize=7.5,
            va="center", ha="center", color="0.2")

    ax.set_aspect("equal")
    ax.set_xlim(-bx - 1.5, bx + 1.5)
    ax.set_ylim(-by - 1.0, by + 1.0)
    ax.invert_yaxis()   # KiCad 顶视图 +Y 向下；Matplotlib 默认 +Y 向上，需翻转
    ax.grid(True, ls=":", lw=0.3, color="0.85")
    ax.set_xticks([i * 0.5 for i in range(-6, 7)])
    ax.set_yticks([i * 0.5 for i in range(-5, 6)])
    ax.tick_params(labelsize=6)
    ax.set_title("NT3885B  WDFN5x6-14L  land pattern (mm, top view)\n"
                 "14 pins @ %.2f mm pitch + pads 15 / 16 / 17 = LX / VIN / GND" % p["pitch"],
                 fontsize=9)
    fig.tight_layout()
    path = os.path.join(OUT, "preview_landpattern.png")
    fig.savefig(path)
    plt.close(fig)
    return path


# ======================= VRML 3D =======================
def write_wrl(p):
    txt = """#VRML V2.0 utf8
# NT3885B WDFN5x6-14L simple body model (mm)
Transform {
  children [
    Shape {
      appearance Appearance {
        material Material { diffuseColor 0.12 0.12 0.14 shininess 0.25 }
      }
      geometry DEF BODY Box { size %.3f %.3f %.3f }
    }
  ]
  translation 0 0 %.3f
}
""" % (p["body_x"], p["body_h"] - p["standoff"], p["body_y"],
       (p["standoff"] + p["body_h"]) / 2)
    path = os.path.join(OUT, "NT3885B_WDFN5x6-14L.wrl")
    with open(path, "w", encoding="utf-8") as f:
        f.write(txt)
    return path


# ============================ main ============================
def main():
    with open(os.path.join(OUT, "NT3885B_WDFN5x6-14L.kicad_mod"), "w", encoding="utf-8") as f:
        f.write(kicad_footprint(P))
    with open(os.path.join(OUT, "NT3885B.kicad_sym"), "w", encoding="utf-8") as f:
        f.write(kicad_symbol(P))

    write_csv(P)
    write_dxf(P)
    write_preview(P)
    write_wrl(P)

    print("land pad      %.3f x %.3f mm, centre x = +/-%.3f"
          % (LAND_LEN, P["land_w"], abs(XL)))
    print("pitch         %.3f mm, span %.3f mm, top margin %.2f mm"
          % (P["pitch"], 2 * PAD_HALF_SPAN, P["body_y"] / 2 - PAD_HALF_SPAN))
    for key in ("p15", "p16", "p17"):
        d = P[key]
        print("pad %-3s %-4s %5.2f x %5.2f @ (%+.2f, %+.2f)"
              % (d["num"], d["name"], d["w"], d["h"], d["x"], d["y"]))
    print("LX -> VIN/GND gap %.3f mm" % ((P["p16"]["x"] - P["p16"]["w"] / 2)
                                        - (P["p15"]["x"] + P["p15"]["w"] / 2)))
    print("VIN -> GND  gap   %.3f mm" % ((P["p17"]["y"] - P["p17"]["h"] / 2)
                                        - (P["p16"]["y"] + P["p16"]["h"] / 2)))

    print("\n--- 焊接裕量评估 ---")
    gap_cu = P["pitch"] - P["land_w"]
    print("侧脚铜箔间隙      %.3f mm (= pitch %.2f - 焊盘宽 %.2f)"
          % (gap_cu, P["pitch"], P["land_w"]))
    print("  蚀刻公差 -0.04   -> %.3f mm  (贴片整体平移不改变相对间隙)" % (gap_cu - 0.04))
    print("  端子边缘到相邻焊盘 %.3f mm（含贴片偏移 ±0.05 仍 ≥ 0.30）" % gap_cu)
    if P["window_paste"]:
        print("侧脚锡膏          %.2f x %.2f mm -> 面积 %.0f%%（缩窄缩长，减小桥连概率）"
              % (P["paste_side_l"], P["paste_side_w"],
                 100 * P["paste_side_l"] * P["paste_side_w"] / (LAND_LEN * P["land_w"])))
        for key in ("p15", "p16", "p17"):
            d = P[key]
            nx, ny = P["paste_grid"][key]
            print("pad %-3s 锡膏 %dx%d 分格 -> 覆盖率 %.0f%%，网格筋 %.2f mm"
                  % (d["num"], nx, ny,
                     100 * paste_ratio(d, nx, ny, P["paste_margin"], P["paste_rib"]),
                     P["paste_rib"]))
        print("阻焊坝(铜箔间隙)  LX-VIN 0.50 / VIN-GND 0.37 mm，均 > 0.10 mm 工艺下限")
        print("建议钢网厚度      0.10 ~ 0.12 mm（不建议 0.15）")


if __name__ == "__main__":
    main()

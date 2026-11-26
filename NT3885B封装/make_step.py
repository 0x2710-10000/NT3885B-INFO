# -*- coding: utf-8 -*-
"""生成 NT3885B WDFN5x6-14L 的简化 3D 模型（STEP AP214），供 KiCad 3D 查看/装配干涉检查。"""
import os
import cadquery as cq

OUT = os.path.dirname(os.path.abspath(__file__))
BX, BY = 6.00, 5.00      # 本体 X / Y
A1, A = 0.05, 0.75       # 站高 / 总高

# 本体：圆角 R0.15，坐落在 z=A1 到 z=A
body = (
    cq.Workplane("XY")
    .rect(BX, BY)
    .extrude(A - A1)
    .translate((0, 0, A1))
    .edges("|Z").fillet(0.15)
)

# 底部三个露出焊盘：往板内侧凸出 0.02，做视觉区分（可选）
pads = []
for (x, y, w, h) in [(-1.29, 0.00, 1.50, 3.85),
                     (0.96, -1.39, 2.00, 1.05),
                     (0.96, 0.73, 2.00, 2.45)]:
    pads.append(
        cq.Workplane("XY").rect(w, h).extrude(0.01).translate((x, y, A1 - 0.01))
    )

model = body
for p in pads:
    model = model.union(p)

path = os.path.join(OUT, "NT3885B_WDFN5x6-14L.step")
cq.exporters.export(model, path, exportType="STEP")
print("wrote", path, os.path.getsize(path), "bytes")
print("volume mm3 =", round(model.val().Volume(), 2))

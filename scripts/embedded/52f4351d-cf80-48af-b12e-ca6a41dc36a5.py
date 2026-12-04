import Rhino.Geometry as rg  # 用于曲线类型，确保兼容

# 逻辑：如果 curve1 不为空（列表长度 > 0），输出 curve1；否则输出 curve2
if curve1:
    curve = curve1
else:
    curve = curve2
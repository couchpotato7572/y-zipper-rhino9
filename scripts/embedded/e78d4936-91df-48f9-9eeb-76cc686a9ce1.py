import Rhino
import Grasshopper as gh
import System

# 假设输入为一个 DataTree，路径为 {0;i}，每个分支包含一对曲线：
# 索引 0 为长曲线，索引 1 为短曲线
# 输入变量为 tree (DataTree<Curve>)
# 输出调整后的曲线树（长曲线和短曲线，可能反转方向以确保法向向量正确）

# 输出数据树
adjusted_curves_long = gh.DataTree[Rhino.Geometry.Curve]()  # 调整后的长曲线
adjusted_curves_short = gh.DataTree[Rhino.Geometry.Curve]()  # 调整后的短曲线

# 遍历输入树的所有分支
for branch_index in range(tree.BranchCount):
    # 获取当前分支的曲线对
    branch = tree.Branch(branch_index)
    if len(branch) < 2:  # 确保分支包含至少两条曲线（长+短）
        continue
    
    long_curve = branch[0].DuplicateCurve() if branch[0] else None  # 长曲线
    short_curve = branch[1].DuplicateCurve() if branch[1] else None  # 短曲线
    
    if not long_curve or not short_curve:
        continue  # 跳过无效曲线
    
    # 获取长曲线的起始点和切线
    long_start = long_curve.PointAtStart
    long_tangent = long_curve.TangentAtStart
    long_tangent.Unitize()  # 标准化切线
    
    # 计算长曲线的起始法向向量（2D，顺时针旋转90度）
    long_normal = Rhino.Geometry.Vector3d(long_tangent.Y, -long_tangent.X, 0)
    long_normal.Unitize()  # 标准化
    
    # 获取短曲线的起始点
    short_start = short_curve.PointAtStart
    
    # 计算从长起始点到短起始点的方向向量
    direction_to_short = short_start - long_start
    direction_to_short.Unitize()  # 标准化
    
    # 检查长曲线的法向向量是否指向短曲线（点积 > 0 表示同向）
    dot_product = long_normal * direction_to_short
    if dot_product < 0:
        # 法向向量方向错误，反转长曲线
        long_curve.Reverse()
    
    # 为短曲线计算法向向量（指向长曲线）
    short_tangent = short_curve.TangentAtStart
    short_tangent.Unitize()
    short_normal = Rhino.Geometry.Vector3d(short_tangent.Y, -short_tangent.X, 0)
    short_normal.Unitize()
    
    direction_to_long = long_start - short_start
    direction_to_long.Unitize()
    
    # 检查短曲线的法向向量是否指向长曲线
    dot_product_short = short_normal * direction_to_long
    if dot_product_short < 0:
        # 法向向量方向错误，反转短曲线
        short_curve.Reverse()
    
    # 添加调整后的曲线到输出树（分支路径为 {0;branch_index}）
    path = gh.Kernel.Data.GH_Path(0, branch_index)
    adjusted_curves_long.Add(long_curve, path)
    adjusted_curves_short.Add(short_curve, path)

# 输出
a = adjusted_curves_long  # 调整后的长曲线树
b = adjusted_curves_short  # 调整后的短曲线树
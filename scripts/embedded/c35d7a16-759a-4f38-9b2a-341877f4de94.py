import Grasshopper as gh
import Rhino.Geometry as rg
from collections import defaultdict

def find_most_frequent_y(curves_tree):
    """从曲线数据树中提取所有曲线的起点和终点 Y 坐标，进行聚类（容差 ±0.1），
    找出拥有最多点的簇，并返回该簇的平均 Y 值作为最频繁最集中的 Y。
    假设输入树结构为 {0}[2] {1}[2] {2}[2]，总 6 条曲线。
    """
    
    # 展平数据树，获取所有曲线
    all_curves = []
    for branch in range(curves_tree.BranchCount):
        branch_curves = curves_tree.Branch(branch)
        if len(branch_curves) != 2:
            ghenv.Component.AddRuntimeMessage(
                gh.Kernel.GH_RuntimeMessageLevel.Warning,
                f"分支 {branch} 不包含 2 条曲线，实际有 {len(branch_curves)} 条"
            )
        all_curves.extend(branch_curves)
    
    if len(all_curves) != 6:
        ghenv.Component.AddRuntimeMessage(
            gh.Kernel.GH_RuntimeMessageLevel.Error,
            f"预期 6 条曲线，实际有 {len(all_curves)} 条"
        )
        return None
    
    # 收集所有起点和终点的 Y 坐标
    y_coords = []
    for curve in all_curves:
        if not isinstance(curve, rg.Curve):
            ghenv.Component.AddRuntimeMessage(
                gh.Kernel.GH_RuntimeMessageLevel.Warning,
                f"输入包含非曲线对象: {curve}"
            )
            continue
        y_coords.append(curve.PointAtStart.Y)
        y_coords.append(curve.PointAtEnd.Y)
    
    if not y_coords:
        return None
    
    # 使用容差 ±0.1 进行聚类，使用 defaultdict 收集每个簇的 Y 列表
    clusters = defaultdict(list)
    for y in y_coords:
        matched = False
        for cluster_key in list(clusters.keys()):
            if abs(y - cluster_key) <= 0.1:
                clusters[cluster_key].append(y)
                matched = True
                break
        if not matched:
            clusters[y].append(y)
    
    if not clusters:
        ghenv.Component.AddRuntimeMessage(
            gh.Kernel.GH_RuntimeMessageLevel.Warning,
            "无法找到任何 Y 坐标"
        )
        return None
    
    # 找出拥有最多点的簇
    max_cluster_key = max(clusters, key=lambda k: len(clusters[k]))
    max_count = len(clusters[max_cluster_key])
    if max_count < 1:
        return None
    
    # 计算该簇的平均 Y 值，作为最集中的 Y
    ys = clusters[max_cluster_key]
    common_y = sum(ys) / len(ys)
    
    return common_y

def reverse_curves_if_start_y_deviates(curves_tree, y_deviation_threshold=0.2):
    """计算最频繁 Y 值，然后遍历树中每条曲线，如果起点 Y 偏离 common_y > y_deviation_threshold，则反转曲线。
    返回反转后的曲线树和 common_y。
    """
    
    # 查找共同 Y 坐标
    common_y = find_most_frequent_y(curves_tree)
    if common_y is None:
        # 如果没有找到，返回原始树
        return curves_tree, None
    
    # 创建输出数据树
    result = gh.DataTree[rg.Curve]()
    
    # 遍历每个分支
    for branch_idx in range(curves_tree.BranchCount):
        branch_curves = curves_tree.Branch(branch_idx)
        output_branch = []
        
        for curve in branch_curves:
            if not isinstance(curve, rg.Curve):
                output_branch.append(curve)
                continue
            
            try:
                start_point = curve.PointAtStart
                if start_point is None:
                    output_branch.append(curve)
                    continue
                
                # 检查起点 Y 是否偏离
                if abs(start_point.Y - common_y) > y_deviation_threshold:
                    reversed_curve = curve.Duplicate()
                    reversed_curve.Reverse()
                    output_branch.append(reversed_curve)
                    print(f"曲线在分支 {branch_idx} 已翻转 (起点 Y={start_point.Y:.3f}, 共同 Y={common_y:.3f})")
                else:
                    output_branch.append(curve)
                    print(f"曲线在分支 {branch_idx} 未翻转 (起点 Y={start_point.Y:.3f}, 共同 Y={common_y:.3f})")
            
            except Exception as e:
                ghenv.Component.AddRuntimeMessage(
                    gh.Kernel.GH_RuntimeMessageLevel.Warning,
                    f"处理曲线时出错: {str(e)}"
                )
                output_branch.append(curve)
        
        # 添加到输出树，使用相同路径
        result.AddRange(output_branch, gh.Kernel.Data.GH_Path(branch_idx))
    
    return result, common_y

def reverse_curves_to_minimize_max_x_distance(curves_tree, x_distance_threshold=95.0, max_iterations=10):
    """在给定的曲线树（假设已Y反转）上迭代反转曲线，直到所有起点 X 的最远距离 (max - min) < x_distance_threshold。
    每次识别 X 最远（最大或最小）的曲线并反转它。防止无限循环通过 max_iterations。
    返回更新后的曲线树。
    """
    
    # 展平树以获取所有曲线
    all_curves = []
    branch_lengths = []
    for branch_idx in range(curves_tree.BranchCount):
        branch_curves = curves_tree.Branch(branch_idx)
        branch_lengths.append(len(branch_curves))
        all_curves.extend(branch_curves)
    
    # 初始检查
    def get_start_xs():
        return [curve.PointAtStart.X if isinstance(curve, rg.Curve) else None for curve in all_curves]
    
    def calculate_max_distance(start_xs):
        valid_xs = [x for x in start_xs if x is not None]
        if not valid_xs or len(valid_xs) < 2:
            return 0
        return max(valid_xs) - min(valid_xs)
    
    iteration = 0
    while iteration < max_iterations:
        start_xs = get_start_xs()
        max_dist = calculate_max_distance(start_xs)
        if max_dist < x_distance_threshold:
            print(f"已满足条件: 最远距离 {max_dist:.3f} < {x_distance_threshold}")
            break
        
        print(f"迭代 {iteration}: 当前最远距离 {max_dist:.3f} >= {x_distance_threshold}，需要调整")
        
        # 找到 X 最大和最小的索引
        valid_xs = [(i, x) for i, x in enumerate(start_xs) if x is not None]
        if not valid_xs:
            break
        
        min_idx, min_x = min(valid_xs, key=lambda item: item[1])
        max_idx, max_x = max(valid_xs, key=lambda item: item[1])
        
        # 选择距离更远的那个（与群中心比较），或简单交替/优先最大
        # 这里简单选择 max_x 的曲线反转（假设反转可能拉近）
        target_idx = max_idx  # 或 min_idx，根据需要；可以交替
        # 也可以计算群中位数，选偏离最多的
        
        median_x = sorted([x for x in start_xs if x is not None])[len(valid_xs) // 2]
        dev_min = abs(min_x - median_x)
        dev_max = abs(max_x - median_x)
        if dev_min > dev_max:
            target_idx = min_idx
        else:
            target_idx = max_idx
        
        # 反转目标曲线
        if isinstance(all_curves[target_idx], rg.Curve):
            reversed_curve = all_curves[target_idx].Duplicate()
            reversed_curve.Reverse()
            old_start_x = all_curves[target_idx].PointAtStart.X
            all_curves[target_idx] = reversed_curve
            new_start_x = reversed_curve.PointAtStart.X
            print(f"曲线 {target_idx} 已翻转以减少最远距离 (原 X={old_start_x:.3f}, 新 X={new_start_x:.3f})")
        
        iteration += 1
    
    # 最终检查
    final_start_xs = get_start_xs()
    final_max_dist = calculate_max_distance(final_start_xs)
    if final_max_dist >= x_distance_threshold:
        ghenv.Component.AddRuntimeMessage(
            gh.Kernel.GH_RuntimeMessageLevel.Warning,
            f"达到最大迭代，仍未满足: 最远距离 {final_max_dist:.3f} >= {x_distance_threshold}"
        )
    else:
        print(f"最终最远距离 {final_max_dist:.3f} < {x_distance_threshold}")
    
    # 重建数据树
    result = gh.DataTree[rg.Curve]()
    idx = 0
    for branch_idx, length in enumerate(branch_lengths):
        branch_group = all_curves[idx:idx + length]
        result.AddRange(branch_group, gh.Kernel.Data.GH_Path(branch_idx))
        idx += length
    
    return result

# 主执行：先 Y 反转，然后迭代 X 调整
y_reversed_tree, common_y = reverse_curves_if_start_y_deviates(curves_tree)
x_adjusted_tree = reverse_curves_to_minimize_max_x_distance(y_reversed_tree)

# 输出：最终树和 common_y（如果需要）
a = x_adjusted_tree
b = common_y
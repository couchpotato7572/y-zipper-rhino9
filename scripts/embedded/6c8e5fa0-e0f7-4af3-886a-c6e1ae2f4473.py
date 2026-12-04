import rhinoscriptsyntax as rs
import Rhino.Geometry as rg
import Grasshopper as gh
import System.Drawing as sd

def get_face_area(face):
    """获取面的面积"""
    try:
        mass_props = rg.AreaMassProperties.Compute(face)
        return mass_props.Area if mass_props else 0.0
    except:
        return 0.0

def get_edge_length(edge):
    """获取边的长度"""
    try:
        curve = edge.EdgeCurve
        return curve.GetLength() if curve else 0.0
    except:
        return 0.0

def generate_face_colors(count):
    """生成面的颜色（非常淡的颜色用于背景，避免边线冲突）"""
    colors = [
        sd.Color.FromArgb(80, 255, 200, 200),   # 非常淡红
        sd.Color.FromArgb(80, 200, 200, 255),   # 非常淡蓝
        sd.Color.FromArgb(80, 200, 255, 200),   # 非常淡绿
        sd.Color.FromArgb(80, 255, 255, 200),   # 非常淡黄
        sd.Color.FromArgb(80, 255, 220, 200),   # 非常淡橙
        sd.Color.FromArgb(80, 220, 200, 255),   # 非常淡紫
        sd.Color.FromArgb(80, 200, 255, 255),   # 非常淡青
        sd.Color.FromArgb(80, 255, 200, 255),   # 非常淡品红
    ]
    
    result = []
    for i in range(count):
        result.append(colors[i % len(colors)])
    return result

def generate_edge_colors(count):
    """生成边的颜色（鲜艳的颜色用于突出显示）"""
    colors = [
        sd.Color.FromArgb(255, 255, 0, 0),    # 鲜红
        sd.Color.FromArgb(255, 0, 0, 255),    # 鲜蓝
        sd.Color.FromArgb(255, 0, 200, 0),    # 鲜绿
        sd.Color.FromArgb(255, 255, 165, 0),  # 橙色
        sd.Color.FromArgb(255, 128, 0, 128),  # 紫色
        sd.Color.FromArgb(255, 0, 255, 255),  # 青色
        sd.Color.FromArgb(255, 255, 0, 255),  # 品红
        sd.Color.FromArgb(255, 165, 42, 42),  # 棕色
    ]
    
    result = []
    for i in range(count):
        result.append(colors[i % len(colors)])
    return result

def find_longest_edges(brep, num_edges=3):
    """找到Brep中最长的几条边"""
    edge_info = []
    
    print(f"分析Brep的 {brep.Edges.Count} 条边...")
    
    for i in range(brep.Edges.Count):
        edge = brep.Edges[i]
        length = get_edge_length(edge)
        edge_info.append((i, edge, length))
        print(f"边 {i}: 长度 = {length:.6f}")
    
    # 按长度排序，取最长的几条
    edge_info.sort(key=lambda x: x[2], reverse=True)
    longest_edges = edge_info[:num_edges]
    
    print(f"选择的最长 {num_edges} 条边:")
    for i, (idx, edge, length) in enumerate(longest_edges):
        print(f"  第{i+1}长边: 索引{idx}, 长度{length:.6f}")
    
    return longest_edges

def match_edges_by_length(orig_edges, unroll_edges, tolerance=0.01):
    """通过长度匹配原始边和展开边（考虑展开后边数量翻倍）"""
    matches = []
    used_unroll = set()
    
    print("开始匹配边（考虑展开后边数量翻倍）...")
    print(f"原始边数: {len(orig_edges)}, 展开边数: {unroll_edges.Count}")
    
    for orig_idx, orig_edge, orig_length in orig_edges:
        print(f"匹配原始边 {orig_idx} (长度: {orig_length:.6f})")
        
        # 为每条原始边找到所有匹配的展开边
        matching_unroll_edges = []
        
        for i in range(unroll_edges.Count):
            if i in used_unroll:
                continue
            
            unroll_edge = unroll_edges[i]
            unroll_length = get_edge_length(unroll_edge)
            
            # 计算相对误差
            if orig_length > 0:
                relative_diff = abs(orig_length - unroll_length) / orig_length
            else:
                relative_diff = abs(unroll_length)
            
            if relative_diff < tolerance:
                matching_unroll_edges.append((i, unroll_edge, unroll_length, relative_diff))
        
        # 按误差排序，选择最佳匹配
        matching_unroll_edges.sort(key=lambda x: x[3])
        
        if matching_unroll_edges:
            # 选择第一个（误差最小的）匹配
            best_idx, best_edge, best_length, best_diff = matching_unroll_edges[0]
            matches.append((orig_idx, best_idx))
            used_unroll.add(best_idx)
            
            print(f"  匹配到展开边 {best_idx} (长度: {best_length:.6f}), 误差: {best_diff:.6f}")
            
            # 如果有多个匹配（说明原始边在展开后分裂了），记录额外信息
            if len(matching_unroll_edges) > 1:
                print(f"  注意: 找到 {len(matching_unroll_edges)} 个相似长度的展开边")
                for j, (idx, edge, length, diff) in enumerate(matching_unroll_edges[1:3], 1):  # 只显示前3个
                    if idx not in used_unroll:
                        print(f"    备选{j}: 边{idx} (长度: {length:.6f}), 误差: {diff:.6f}")
        else:
            print(f"  未找到匹配的展开边")
    
    print(f"边匹配完成，共匹配 {len(matches)} 对边")
    return matches

def find_all_matching_edges(orig_edges, unroll_edges, tolerance=0.01):
    """找到所有匹配的边（包括展开后分裂的边）"""
    all_matches = []
    
    print("寻找所有匹配的边...")
    
    for orig_idx, orig_edge, orig_length in orig_edges:
        matching_edges = []
        
        for i in range(unroll_edges.Count):
            unroll_edge = unroll_edges[i]
            unroll_length = get_edge_length(unroll_edge)
            
            if orig_length > 0:
                relative_diff = abs(orig_length - unroll_length) / orig_length
            else:
                relative_diff = abs(unroll_length)
            
            if relative_diff < tolerance:
                matching_edges.append((i, unroll_edge, unroll_length, relative_diff))
        
        # 按误差排序
        matching_edges.sort(key=lambda x: x[3])
        
        # 记录所有匹配
        for match in matching_edges:
            all_matches.append((orig_idx, match[0], match[3]))  # (原始索引, 展开索引, 误差)
        
        print(f"原始边 {orig_idx}: 找到 {len(matching_edges)} 个匹配的展开边")
    
    return all_matches

def create_face_only_brep(face):
    """
    创建只有面、没有边线显示的Brep
    
    参数:
    face: 原始面
    
    返回:
    face_brep: 只用于显示面的Brep
    """
    try:
        # 创建面的副本
        face_brep = face.ToBrep()
        return face_brep
    except:
        return face

def create_visualization_objects(orig_brep, unroll_brep, show_all_edges=False):
    """
    创建完整的可视化对象（分离面和边的显示）
    
    参数:
    show_all_edges: 是否显示所有匹配的边（包括分裂的边）
    """
    
    # 存储结果
    results = {
        'original_faces': [],      # 用于面着色的Brep（无边线干扰）
        'unrolled_faces': [],      # 用于面着色的Brep（无边线干扰）
        'face_colors': [],
        'original_edges': [],      # 独立的边线（用于边着色）
        'unrolled_edges': [],      # 独立的边线（用于边着色）
        'edge_colors': [],
        'all_original_edges': [],  # 所有匹配的原始边
        'all_unrolled_edges': [],  # 所有匹配的展开边
        'all_edge_colors': [],     # 所有边的颜色
        'face_match_info': [],
        'edge_match_info': [],
        'all_edge_match_info': [], # 所有边匹配信息
        'original_wireframe': [],  # 新增：原始Brep的线框（用于参考）
        'unrolled_wireframe': []   # 新增：展开Brep的线框（用于参考）
    }
    
    print("=== 开始创建可视化对象 ===")
    
    # 1. 处理面的匹配和着色
    print("\n1. 处理面的匹配...")
    orig_areas = []
    unroll_areas = []
    
    for i in range(orig_brep.Faces.Count):
        area = get_face_area(orig_brep.Faces[i])
        orig_areas.append(area)
    
    for i in range(unroll_brep.Faces.Count):
        area = get_face_area(unroll_brep.Faces[i])
        unroll_areas.append(area)
    
    # 按面积匹配面
    orig_face_sorted = sorted(enumerate(orig_areas), key=lambda x: x[1])
    unroll_face_sorted = sorted(enumerate(unroll_areas), key=lambda x: x[1])
    
    num_faces = min(len(orig_face_sorted), len(unroll_face_sorted))
    face_colors = generate_face_colors(num_faces)
    
    for i in range(num_faces):
        orig_idx = orig_face_sorted[i][0]
        unroll_idx = unroll_face_sorted[i][0]
        color = face_colors[i]
        
        # 提取面（创建用于纯面显示的Brep，避免边线干扰）
        orig_face = create_face_only_brep(orig_brep.Faces[orig_idx])
        unroll_face = create_face_only_brep(unroll_brep.Faces[unroll_idx])
        
        results['original_faces'].append(orig_face)
        results['unrolled_faces'].append(unroll_face)
        results['face_colors'].append(color)
        
        info = f"面{i}: 原始{orig_idx}({orig_areas[orig_idx]:.3f}) <-> 展开{unroll_idx}({unroll_areas[unroll_idx]:.3f})"
        results['face_match_info'].append(info)
        print(f"  {info}")
    
    # 1.1 创建参考线框（淡色，用于结构参考）
    print("\n1.1 创建参考线框...")
    wireframe_color = sd.Color.FromArgb(50, 128, 128, 128)  # 非常淡的灰色
    
    # 提取所有边作为参考线框
    for i in range(orig_brep.Edges.Count):
        edge_curve = orig_brep.Edges[i].EdgeCurve
        if edge_curve:
            results['original_wireframe'].append(edge_curve)
    
    for i in range(unroll_brep.Edges.Count):
        edge_curve = unroll_brep.Edges[i].EdgeCurve
        if edge_curve:
            results['unrolled_wireframe'].append(edge_curve)
    
    print(f"  原始线框: {len(results['original_wireframe'])} 条边")
    print(f"  展开线框: {len(results['unrolled_wireframe'])} 条边")
    
    # 2. 处理边的匹配和着色
    print("\n2. 处理边的匹配...")
    
    # 找到原始Brep中最长的3条边
    longest_orig_edges = find_longest_edges(orig_brep, 3)
    
    if show_all_edges:
        print("\n使用全边匹配模式（显示所有分裂的边）...")
        # 找到所有匹配的边
        all_edge_matches = find_all_matching_edges(longest_orig_edges, unroll_brep.Edges)
        
        # 为所有匹配生成颜色
        edge_color_map = {}  # 原始边索引 -> 颜色
        base_colors = generate_edge_colors(len(longest_orig_edges))
        
        for i, (orig_idx, _, _) in enumerate(longest_orig_edges):
            edge_color_map[orig_idx] = base_colors[i]
        
        # 处理所有匹配
        for orig_idx, unroll_idx, error in all_edge_matches:
            color = edge_color_map[orig_idx]
            
            # 提取边的曲线
            orig_edge_curve = orig_brep.Edges[orig_idx].EdgeCurve
            unroll_edge_curve = unroll_brep.Edges[unroll_idx].EdgeCurve
            
            results['all_original_edges'].append(orig_edge_curve)
            results['all_unrolled_edges'].append(unroll_edge_curve)
            results['all_edge_colors'].append(color)
            
            orig_length = get_edge_length(orig_brep.Edges[orig_idx])
            unroll_length = get_edge_length(unroll_brep.Edges[unroll_idx])
            
            info = f"原始边{orig_idx}({orig_length:.3f}) <-> 展开边{unroll_idx}({unroll_length:.3f}), 误差:{error:.4f}"
            results['all_edge_match_info'].append(info)
            print(f"  {info}")
    
    else:
        print("\n使用单边匹配模式（每条原始边匹配一条展开边）...")
        # 匹配展开Brep中的对应边（传统模式）
        edge_matches = match_edges_by_length(longest_orig_edges, unroll_brep.Edges)
        
        # 生成边的颜色
        edge_colors = generate_edge_colors(len(edge_matches))
        
        for i, (orig_idx, unroll_idx) in enumerate(edge_matches):
            color = edge_colors[i]
            
            # 提取边的曲线
            orig_edge_curve = orig_brep.Edges[orig_idx].EdgeCurve
            unroll_edge_curve = unroll_brep.Edges[unroll_idx].EdgeCurve
            
            results['original_edges'].append(orig_edge_curve)
            results['unrolled_edges'].append(unroll_edge_curve)
            results['edge_colors'].append(color)
            
            orig_length = get_edge_length(orig_brep.Edges[orig_idx])
            unroll_length = get_edge_length(unroll_brep.Edges[unroll_idx])
            
            info = f"边{i}: 原始{orig_idx}({orig_length:.3f}) <-> 展开{unroll_idx}({unroll_length:.3f})"
            results['edge_match_info'].append(info)
            print(f"  {info}")
    
    print("\n可视化对象创建完成!")
    print(f"  面对象: {len(results['original_faces'])} 对")
    print(f"  边对象: {len(results['original_edges'])} 对")
    
    return results

# 主程序
visualization_data = {}

if x and y:  # x=原始三棱锥Brep, y=展开Brep, z=是否显示所有边（可选）
    try:
        print("=== 综合Brep可视化 ===")
        
        # 获取Brep
        orig_brep = x.Geometry if hasattr(x, 'Geometry') else x
        unroll_brep = y.Geometry if hasattr(y, 'Geometry') else y
        
        # 获取显示模式参数（z输入，默认False）
        show_all_edges = z if z is not None else False
        
        print(f"原始Brep: {orig_brep.Faces.Count} 个面, {orig_brep.Edges.Count} 条边")
        print(f"展开Brep: {unroll_brep.Faces.Count} 个面, {unroll_brep.Edges.Count} 条边")
        print(f"显示所有边模式: {show_all_edges}")
        
        # 创建可视化对象
        visualization_data = create_visualization_objects(orig_brep, unroll_brep, show_all_edges)
        
    except Exception as e:
        print(f"错误: {e}")
        import traceback
        traceback.print_exc()

# Grasshopper输出
a = visualization_data.get('original_faces', [])      # 原始面（纯面显示，无边线干扰）
b = visualization_data.get('unrolled_faces', [])      # 展开面（纯面显示，无边线干扰）
c = visualization_data.get('face_colors', [])         # 面的颜色
d = visualization_data.get('original_edges', [])      # 原始边（最长的3条，单边模式）
e = visualization_data.get('unrolled_edges', [])      # 展开边（对应的3条，单边模式）
f = visualization_data.get('edge_colors', [])         # 边的颜色（单边模式）
g = visualization_data.get('face_match_info', [])     # 面匹配信息
h = visualization_data.get('edge_match_info', [])     # 边匹配信息（单边模式）

# 扩展输出（全边模式）
i = visualization_data.get('all_original_edges', [])  # 所有匹配的原始边
j = visualization_data.get('all_unrolled_edges', [])  # 所有匹配的展开边  
k = visualization_data.get('all_edge_colors', [])     # 所有边的颜色
l = visualization_data.get('all_edge_match_info', []) # 所有边匹配信息

# 参考线框（新增）
m = visualization_data.get('original_wireframe', [])  # 原始Brep的线框（淡灰色参考）
n = visualization_data.get('unrolled_wireframe', [])  # 展开Brep的线框（淡灰色参考）

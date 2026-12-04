import Rhino.Geometry as rg  # 可选，如果需要几何相关
import time
# 定义一个类来维护状态（GH 会持久化实例）
class ToggleSwitch:
    def __init__(self):
        self.current_state = False  # 初始状态：False
        self.last_btn1 = False      # 上次 btn1 值
        self.last_btn2 = False      # 上次 btn2 值
    
    def update(self, btn1, btn2):
        # 边缘检测：btn1 从 False -> True 时，反转状态
        if btn1 and not self.last_btn1:
            self.current_state = not self.current_state  # Toggle: True/False 反转
        
        # # 边缘检测：btn2 从 False -> True 时，设置为 False
        # if btn2 and not self.last_btn2:
        #     self.current_state = False
        
        # 更新上次值
        self.last_btn1 = btn1
        self.last_btn2 = btn2
        
        return self.current_state

# 全局实例（只初始化一次）
if 'switch' not in globals():
    switch = ToggleSwitch()

# 更新状态（输入来自 GH）
a = switch.update(btn1, btn2)  # a 是临时变量，用于输出

# 输出
state = a
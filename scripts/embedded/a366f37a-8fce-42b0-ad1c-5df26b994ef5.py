# GH Python Script for Persistent Radio Button Effect (Single Selection with Latch)
# Inputs: btn0 (Boolean), btn1 (Boolean), btn2 (Boolean), btn3 (Boolean), reset (Boolean - optional)
# Output: selected (DataTree<bool> - {0},{1},{2},{3}; selected branch stays True after trigger)
# Logic: Edge-detect buttons; latch first active to True (persistent); reset clears all.

import Grasshopper as gh
from Grasshopper.Kernel.Data import GH_Path
from Grasshopper import DataTree

# Safe defaults for inputs
btn0 = btn0 if 'btn0' in globals() else False
btn1 = btn1 if 'btn1' in globals() else False
btn2 = btn2 if 'btn2' in globals() else False
btn3 = btn3 if 'btn3' in globals() else False
reset = reset if 'reset' in globals() else False

# List of buttons for easy iteration
buttons = [btn0, btn1, btn2, btn3]

# Persistent state: current selected index (-1 = none)
if 'selected_index' not in globals():
    selected_index = -1

# Track last button states for edge detection
if 'last_buttons' not in globals():
    last_buttons = [False, False, False, False]

# Check for reset (edge: True -> False, but simple if reset: clear)
if reset and not (reset == last_buttons[4] if len(last_buttons) > 4 else False):  # Edge for reset if needed
    selected_index = -1
    print("Selection reset to none.")

# Edge detection for buttons: only trigger on rising edge (False -> True)
active_index = -1
for i, btn in enumerate(buttons):
    if btn and not last_buttons[i]:
        active_index = i
        break  # First active only (mutual exclusive)

# Update selected if new active detected
if active_index >= 0:
    selected_index = active_index
    print(f"Selected index {selected_index} (latched True).")

# Update last states (append reset if used)
last_buttons = buttons[:]
if 'reset' in globals():
    last_buttons.append(reset)

# Create output DataTree<bool>
selected = DataTree[bool]()

# Build tree: True only for selected_index
for i in range(4):
    path = GH_Path(i)
    value = (i == selected_index)
    selected.Add(value, path)

# Optional: Print current state for debug
print(f"Current selection: {selected_index if selected_index >= 0 else 'None'}")
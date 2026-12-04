# GH Python Script for Baking a Single Named Curve (Prevents Multiple Runs)
# Inputs: line (Curve - single item), bake_trigger (Boolean), name (Integer - will be converted to string)
# Output: a (None), b (Boolean - baked status, True after bake)
# Note: Use 'b' output with 'If' component to prevent re-baking on reference update

import Rhino
import System

# Use global variable for persistent state (avoids gh.env issues)
if 'baked_status' not in globals():
    baked_status = False
else:
    baked_status = globals()['baked_status']

# Safe defaults
line = line if 'line' in globals() and line is not None else None
bake_trigger = bake_trigger if 'bake_trigger' in globals() and bake_trigger is not None else False
name_int = int(name) if 'name' in globals() and name is not None else 1  # Default integer name: 1
name = str(name_int)  # Convert integer to string for object name
reset_trigger = reset_trigger if 'reset_trigger' in globals() and reset_trigger is not None else False


# Only bake if not already baked and trigger is active
if bake_trigger and line and not baked_status:
    # Ensure only a single curve is processed (take first if list/tree)
    if hasattr(line, '__iter__') and len(line) > 0:
        line = line[0]  # Flatten to single curve if multiple provided
    
    # Validate and bake only this one curve
    doc = Rhino.RhinoDoc.ActiveDoc
    nurbs_curve = line.ToNurbsCurve()  # Ensure it's a NURBS curve
    
    if nurbs_curve.IsValid:
        curve_id = doc.Objects.AddCurve(nurbs_curve)  # Add single curve to document, get GUID
        
        if curve_id != System.Guid.Empty:  # Check if GUID is valid (not empty)
            # Use RhinoCommon to set object name (avoids rs.ObjectName issues)
            rhino_object = doc.Objects.FindId(curve_id)
            if rhino_object:
                attributes = rhino_object.Attributes
                attributes.Name = name
                doc.Objects.ModifyAttributes(curve_id, attributes, True)
                print(f"Single curve baked successfully with name: {name}! GUID: {str(curve_id)}")  # Optional console feedback
                baked_status = True  # Set flag to prevent re-baking
            else:
                print("Failed to find baked object.")
        else:
            print("Failed to bake curve: Invalid GUID returned.")
    else:
        print("Invalid NURBS curve provided.")

# Update global for persistence
globals()['baked_status'] = baked_status

# Reset if trigger is active
if reset_trigger:
    baked_status = False  # Reset to initial state
    print("Baked status reset to False. Ready for new bake.")  # Optional console feedback

# Update global for persistence
globals()['baked_status'] = baked_status

# Output the baked status
a = None  # Default output (or curve if needed)
b = baked_status  # Boolean output for external control
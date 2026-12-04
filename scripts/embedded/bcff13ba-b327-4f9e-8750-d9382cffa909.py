# GH Python Script for Baking a Brep List (Prevents Multiple Runs)
# Inputs: brep (Brep - list of Breps), bake_trigger (Boolean), reset_trigger (Boolean)
# Output: a (None), b (Boolean - baked status, True after bake)
# Note: Use 'b' output with 'If' component to prevent re-baking on reference update
# Bakes entire Brep list when triggered, handles list structure only

import Rhino  # For RhinoDoc and geometry
import System  # For System.Guid.Empty
import scriptcontext as sc  # For document context switching

# Use global variable for persistent state (avoids gh.env issues)
if 'baked_status' not in globals():
    baked_status = False
else:
    baked_status = globals()['baked_status']

# Safe defaults
brep_input = brep if 'brep' in globals() and brep is not None else None
bake_trigger = bake_trigger if 'bake_trigger' in globals() and bake_trigger is not None else False
reset_trigger = reset_trigger if 'reset_trigger' in globals() and reset_trigger is not None else False

# Only bake if not already baked and trigger is active
if bake_trigger and brep_input and not baked_status:
    baked_count = 0  # Track number of successful bakes
    
    # Use predefined ghdoc (no need to assign)
    
    # Switch to Rhino document context
    rhino_doc = Rhino.RhinoDoc.ActiveDoc
    original_doc = sc.doc  # Save original (usually ghdoc)
    sc.doc = rhino_doc  # Set context to Rhino doc for baking
    
    try:
        # Handle list input (assume brep is a list of Breps)
        if isinstance(brep_input, list):
            print(f"Processing list of {len(brep_input)} items.")  # Debug: list size
            for i, item in enumerate(brep_input):
                print(f"Item {i}: type {type(item)}")  # Debug: each item type
                if isinstance(item, Rhino.Geometry.Brep):
                    if item.IsValid:
                        print(f"Attempting to bake valid Brep {i}")  # Debug before Bake
                        # Use RhinoCommon to add Brep (returns GUID)
                        brep_guid = rhino_doc.Objects.AddBrep(item)
                        
                        if brep_guid != System.Guid.Empty:  # Check if GUID is valid (fixed: System.Guid.Empty)
                            baked_count += 1
                            print(f"Baked Brep {i} with GUID: {brep_guid}")  # Debug: print each GUID
                        else:
                            print(f"Failed to bake Brep {i}: Invalid GUID returned.")
                    else:
                        print(f"Item {i}: Invalid Brep (not valid geometry).")
                else:
                    print(f"Item {i}: Non-Brep type {type(item)}, skipping.")  # Enhanced: print type
        else:
            # Single item (treat as list of one)
            print(f"Processing single item: type {type(brep_input)}")  # Debug: single type
            if isinstance(brep_input, Rhino.Geometry.Brep) and brep_input.IsValid:
                print("Attempting to bake valid single Brep")  # Debug
                brep_guid = rhino_doc.Objects.AddBrep(brep_input)
                
                if brep_guid != System.Guid.Empty:  # Fixed: System.Guid.Empty
                    baked_count += 1
                    print(f"Baked single Brep with GUID: {brep_guid}")
                else:
                    print("Failed to bake single Brep: Invalid GUID returned.")
            else:
                print(f"Invalid single input: type {type(brep_input)}, not a valid Brep.")  # Enhanced
        
        # Switch back to original document context
        sc.doc = original_doc
        
        if baked_count > 0:
            baked_status = True  # Set flag only if at least one baked successfully
            print(f"Successfully baked {baked_count} Breps to Rhino document.")
        else:
            print("No valid Breps to bake. Check input validity and Out panel for details.")
    
    except Exception as e:
        # Switch back in case of error
        sc.doc = original_doc
        print(f"Baking error type: {type(e).__name__}, message: {e}")  # Enhanced: full exception details
        print(f"Error occurred with input type: {type(brep_input)}")  # Extra debug

# Reset if trigger is active
if reset_trigger:
    baked_status = False  # Reset to initial state
    print("Baked status reset to False. Ready for new bake.")  # Optional console feedback

# Update global for persistence
globals()['baked_status'] = baked_status

# Output the baked status
a = None  # Default output (or curve if needed)
b = baked_status  # Boolean output for external control
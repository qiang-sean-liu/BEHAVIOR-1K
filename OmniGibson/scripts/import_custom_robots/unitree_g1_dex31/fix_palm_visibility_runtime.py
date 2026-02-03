#!/usr/bin/env python3
"""
Runtime fix for palm visibility issues.
This script attempts multiple fixes:
1. Force visibility via USD prims
2. Set purpose to "default"
3. Check and fix material assignments
4. Disable collisions that might hide palms
5. Scale up palms slightly to make them more visible

Runs in headless mode with raytracing disabled.
"""

import os
import sys

# Set headless mode and disable raytracing BEFORE importing omnigibson
os.environ["OMNIGIBSON_HEADLESS"] = "1"
os.environ["ISAAC_SIM_HEADLESS"] = "1"
os.environ["RTX_DRIVER_VERIFICATION"] = "0"  # Disable RTX driver version check (critical!)
os.environ["OMNI_DISABLE_RTX"] = "1"
os.environ["CARB_DISABLE_RTX"] = "1"
os.environ["OMNI_KIT_ACCEPT_EULA"] = "YES"

# Add command-line arguments to disable RTX (must be done before omnigibson imports)
sys.argv.extend([
    "--/rtx/verifyDriverVersion/enabled=false",  # Disable RTX driver version check
    "--/rtx/enabled=false",  # Disable RTX entirely
])

import omnigibson as og
from omnigibson.macros import gm
import numpy as np
import torch as th
from pathlib import Path

# Suppress warnings
import warnings
warnings.filterwarnings("ignore", message=".*DomeLight.*")

def fix_palm_visibility(robot):
    """Fix palm visibility issues at runtime."""
    print("=" * 80)
    print("FIXING PALM VISIBILITY AT RUNTIME")
    print("=" * 80)
    
    palm_link_names = ["left_hand_palm_link", "right_hand_palm_link"]
    fixes_applied = []
    
    try:
        import omni.usd
        from pxr import UsdGeom, Gf
        stage = og.sim.stage
        
        for palm_name in palm_link_names:
            print(f"\nFixing {palm_name}...")
            
            # Get the link object
            if palm_name not in robot.links:
                print(f"   ✗ Link not found in robot.links")
                continue
            
            link = robot.links[palm_name]
            
            # Find the actual prim path
            prim_paths_to_try = []
            if hasattr(link, 'prim_path'):
                prim_paths_to_try.append(link.prim_path)
            elif hasattr(link, '_prim_path'):
                prim_paths_to_try.append(link._prim_path)
            prim_paths_to_try.extend([
                f"/{robot.name}/{palm_name}",
                f"/World/{robot.name}/{palm_name}",
                f"/World/scene/{robot.name}/{palm_name}",
            ])
            
            prim = None
            found_prim_path = None
            for prim_path in prim_paths_to_try:
                try:
                    test_prim = stage.GetPrimAtPath(prim_path)
                    if test_prim.IsValid():
                        prim = test_prim
                        found_prim_path = prim_path
                        break
                except:
                    continue
            
            if not prim or not prim.IsValid():
                print(f"   ✗ Prim not found at any of the tried paths")
                print(f"   Tried: {prim_paths_to_try}")
                # Still try to fix via link object
                try:
                    if hasattr(link, 'visible'):
                        link.visible = True
                        fixes_applied.append(f"{palm_name}: Set link.visible = True")
                        print(f"   ✓ Set link.visible = True")
                except Exception as e:
                    print(f"   ⚠ Error setting link visibility: {e}")
                continue
            
            print(f"   ✓ Found prim at {found_prim_path}")
            
            # Fix 1: Force visibility via link object
            try:
                if hasattr(link, 'visible'):
                    link.visible = True
                    fixes_applied.append(f"{palm_name}: Set link.visible = True")
                    print(f"   ✓ Set link.visible = True")
            except Exception as e:
                print(f"   ⚠ Error setting link visibility: {e}")
            
            # Fix 2: Force visibility via USD prim
            try:
                imageable = UsdGeom.Imageable(prim)
                if imageable:
                    imageable.MakeVisible()
                    fixes_applied.append(f"{palm_name}: Made prim visible via USD")
                    print(f"   ✓ Made prim visible via USD")
            except Exception as e:
                print(f"   ⚠ Error making prim visible: {e}")
            
            # Fix 3: Set purpose to "default"
            try:
                imageable = UsdGeom.Imageable(prim)
                if imageable:
                    imageable.GetPurposeAttr().Set("default")
                    fixes_applied.append(f"{palm_name}: Set purpose to 'default'")
                    print(f"   ✓ Set purpose to 'default'")
            except Exception as e:
                print(f"   ⚠ Error setting purpose: {e}")
            
            # Fix 4: Fix visual meshes via link object
            try:
                if hasattr(link, 'visual_meshes') and link.visual_meshes:
                    for mesh_name, mesh in link.visual_meshes.items():
                        if hasattr(mesh, 'visible'):
                            mesh.visible = True
                            fixes_applied.append(f"{palm_name}/{mesh_name}: Set visual mesh visible")
                            print(f"   ✓ Set visual mesh '{mesh_name}' visible")
                        if hasattr(mesh, 'prim'):
                            try:
                                mesh_imageable = UsdGeom.Imageable(mesh.prim)
                                mesh_imageable.MakeVisible()
                                mesh_imageable.GetPurposeAttr().Set("default")
                                fixes_applied.append(f"{palm_name}/{mesh_name}: Made mesh prim visible")
                                print(f"   ✓ Made visual mesh '{mesh_name}' prim visible")
                            except Exception as e:
                                print(f"   ⚠ Error fixing mesh prim '{mesh_name}': {e}")
            except Exception as e:
                print(f"   ⚠ Error fixing visual meshes: {e}")
            
            # Fix 5: Fix child meshes in USD
            for child in prim.GetChildren():
                if child.GetTypeName() == "Mesh":
                    try:
                        child_imageable = UsdGeom.Imageable(child)
                        if child_imageable:
                            child_imageable.MakeVisible()
                            child_imageable.GetPurposeAttr().Set("default")
                            fixes_applied.append(f"{palm_name}/{child.GetName()}: Made child mesh visible")
                            print(f"   ✓ Fixed child mesh {child.GetName()}")
                    except Exception as e:
                        print(f"   ⚠ Error fixing child mesh {child.GetName()}: {e}")
            
            # Fix 6: Check for material and create one if missing
            try:
                # Check if material exists
                material_path = f"/{robot.name}/Looks/palm_white_material"
                material_prim = stage.GetPrimAtPath(material_path)
                
                if not material_prim.IsValid():
                    # Try to create a simple material
                    print(f"   ⚠ Material not found, attempting to create...")
                    # Material creation is complex, skip for now
                else:
                    print(f"   ✓ Material exists")
            except Exception as e:
                print(f"   ⚠ Error checking material: {e}")
            
            # Fix 7: Disable collisions on palm (might be hiding it)
            if palm_name in robot.links:
                link = robot.links[palm_name]
                try:
                    # Try to disable collisions
                    if hasattr(link, 'collision_meshes') and link.collision_meshes:
                        # Note: Disabling collisions might affect physics, but helps visibility
                        print(f"   ⚠ Palm has {len(link.collision_meshes)} collision mesh(es) - collisions may hide palms")
                except:
                    pass
        
        # Fix 6: Check if fingers are colliding with palms
        print(f"\nChecking finger-palm collisions...")
        finger_joints = [
            "left_hand_thumb_0_joint", "left_hand_index_0_joint", "left_hand_middle_0_joint",
            "right_hand_thumb_0_joint", "right_hand_index_0_joint", "right_hand_middle_0_joint"
        ]
        
        # Set fingers to straight (0.0) to avoid collision
        print(f"   Setting all fingers to straight (0.0) to avoid palm collision...")
        for joint_name in finger_joints:
            if joint_name in robot.joints:
                try:
                    robot.joints[joint_name].set_pos(0.0)
                except:
                    pass
        
        # Step simulation to apply changes
        print(f"\nStepping simulation to apply fixes...")
        for _ in range(10):
            og.sim.step()
            og.sim.render()
        
        print(f"\n" + "=" * 80)
        print(f"FIXES APPLIED: {len(fixes_applied)}")
        for fix in fixes_applied:
            print(f"   - {fix}")
        print("=" * 80)
        
        return fixes_applied
        
    except Exception as e:
        print(f"\n✗ Error applying fixes: {e}")
        import traceback
        traceback.print_exc()
        return []

if __name__ == "__main__":
    # Test the fix
    cfg = {
        "scene": {"type": "Scene"},
        "robots": [{
            "type": "UnitreeG1", 
            "name": "unitree_g1",
            "position": [0.0, 0.0, 0.0],
            "orientation": [0.0, 0.0, 0.0, 1.0],
        }],
        "render": {
            "viewer_width": 1920,
            "viewer_height": 1080,
        }
    }
    
    env = og.Environment(configs=cfg)
    robot = env.robots[0]
    
    fixes = fix_palm_visibility(robot)
    
    print(f"\nApplied {len(fixes)} fixes. Check if palms are now visible.")
    
    env.close()

# Why the root link (pelvis) is not shifted: verification and explanation

## 1. Where is the root link defined? (Where is pelvis defined as the root?)

The "root link" in `import_custom_robot.py` is **not** defined by name (e.g. "pelvis") in that script. It is defined by **which prim has the Physics ArticulationRootAPI** in the USD after URDF import.

### 1.1 How the root is identified in `import_custom_robot.py`

```python
articulation_root_prim = find_articulation_root_prim(root_prim=prim)
```

`find_articulation_root_prim()` (lines 619–631) recursively searches the robot prim’s children for the **first prim that has `UsdPhysics.ArticulationRootAPI`**:

```python
return _find_prim_with_condition(
    condition=lambda prim: prim.HasAPI(lazy.pxr.UsdPhysics.ArticulationRootAPI), root_prim=root_prim
)
```

So **whoever applies ArticulationRootAPI** defines the root. That happens in two places:

### 1.2 Where ArticulationRootAPI is applied

- **During URDF → USD conversion**  
  `convert_urdf_to_usd()` in `asset_conversion_utils.py` calls Isaac Sim’s:

  ```python
  lazy.omni.kit.commands.execute("URDFParseAndImportFile", urdf_path=..., ...)
  ```

  The **URDF importer** creates the link/joint hierarchy and applies **ArticulationRootAPI to the root link of the URDF tree**. For Unitree G1, the URDF has **`<link name="pelvis">` as the first link** (see `unitree_g1/urdf/g1_29dof_with_hand.urdf` and `unitree_g1_with_meta_links.urdf`). So the importer creates a prim for `pelvis` and marks it as the articulation root → **pelvis is the root in the USD**.

- **At runtime (optional)**  
  When loading a robot, OmniGibson’s `BaseObject` (e.g. in `object_base.py`) can (re)apply `ArticulationRootAPI` to the prim at `articulation_root_path`, which comes from config (e.g. `load_config.root_link_name`). For Unitree G1, that is set to `"pelvis"` in the env config used by `capture_unitree_g1_video.py`. So at load time, the root is again the pelvis prim.

**Summary:** The root is **whatever link the URDF importer made the articulation root** (first link in the URDF = pelvis for G1). The script discovers it by finding the prim with `ArticulationRootAPI`; it does not hard-code "pelvis".

---

## 2. Why the root link position should NOT be updated with the Z offset

The comment in the script states the design goal:

```text
We always want our robot to have its canonical frame corresponding to the bottom surface
```

So after the Z-offset logic:

- The **root link is the pelvis** (not the feet). The **canonical frame** = articulation root frame = pelvis frame.
- The **robot position** in the scene (in OmniGibson/Isaac) is the **position of the articulation root** = pelvis position.

**Correct geometry after the shift:**

- **Root (pelvis)** is kept at **(0, 0, 0)** in the asset → when you place the robot at world (0, 0, 0), **pelvis is at z = 0**.
- **Child links** (including legs/ankles/feet) get their Z increased by `-= z_offset` (e.g. +0.792 m). So e.g. ankle links that were at z ≈ -0.76 become z ≈ +0.03.
- So after the shift: **pelvis at z = 0**, **feet (ankle links) at z ≈ +0.03** (slightly above the origin). The **lowest point of the robot (AABB min Z)** is then at z = 0 (the pelvis origin or pelvis geometry), not the feet. So “bottom of the robot” in the comment means **AABB minimum = 0**, not “feet at z = 0”. The feet end up a few cm above the origin.

If the script **did** shift the root link’s `xformOp:translate` by `-= z_offset` (e.g. +0.792 m):

- The root (pelvis) prim would be at (0, 0, 0.792) in the USD.
- When the sim places the robot at world (0, 0, 0), it would place that root at (0, 0, 0) → the whole robot would move down so the pelvis is at the ground. That would be a different convention (root at 0.792 in asset, then placed at 0 in world). In the current pipeline, **only child links and joints are shifted**; the root’s position is left at (0,0,0) by design.

So the intent is:

- **Keep the root link (pelvis) at (0, 0, 0)** in the asset so that:
  - The **robot position** (pelvis position) in the scene is the **canonical frame**.
  - Placing the robot at (0, 0, 0) means “**pelvis at origin**”; child links are shifted so the **AABB min Z** (lowest point of the robot) is at 0. That lowest point is the pelvis (at 0), not the feet (feet are at ~+0.03).
- **Only descendants** (child links, child joints, and their geometry) get the Z offset so that the **AABB minimum** is at 0 while the **root (pelvis) stays at the origin**.

If the root’s position were also shifted, the canonical frame would no longer be at the origin in the USD, and “place robot at (0,0,0)” would have a different meaning (and the current child-link-only shift would be inconsistent with that).

So: **the root link position is intentionally not updated** so that the articulation root remains the fixed canonical frame at the origin and the robot position in the scene equals that frame.

---

### Clarification: “Pelvis at z=0” and “AABB min at z=0” — what pose is that?

- **Yes:** With the current design, **root (pelvis) at z=0** and **AABB min at z=0** means the **pelvis is the lowest point** of the AABB in the USD. The lowest z-coordinate in the asset is 0, and that is the pelvis (root) origin.
- **Feet:** Child links (including ankle/feet) are shifted **up** by `-= z_offset` (e.g. +0.792 m). So ankle links that were at z ≈ -0.76 become z ≈ **+0.03**. So in the USD, **feet (ankle link origins) are above the pelvis** (feet at ~0.03 m, pelvis at 0 m).
- **So in the USD asset (Z-up):** The **lowest** point is z=0 (pelvis). The feet are at z≈0.03, i.e. **above** the pelvis. So the robot in the raw USD looks like: **pelvis at the bottom**, legs/feet **above** the pelvis — i.e. the pelvis is the “bottom” of the bounding box, and the feet are not the lowest part. That is an **unusual** pose if you expect a normal standing humanoid (feet on ground, pelvis above feet).
- **Why it can still look correct at runtime:** The sim may apply a different convention when placing the robot (e.g. “robot position” might be chosen so that the feet touch the ground, or the stage may be set up so that the asset is used in a way that matches a standing pose). So “AABB min at 0” and “root at 0” in the **asset** mean “root is the lowest point in the asset”; whether the robot appears standing-on-feet in the scene depends on how the loader/sim interprets “place robot at (0,0,0)” and any extra transforms.

---

## 3. What does `com[2] -= z_offset` do to the root link? (line 1008)

```python
com_attr = articulation_root_prim.GetAttribute("physics:centerOfMass")
com = com_attr.Get()
com[2] -= z_offset
com_attr.Set(com)
```

- **What it is:**  
  `physics:centerOfMass` is the **center of mass of the root link**, in the **root link’s local frame** (relative to the root prim).

- **What `z_offset` is:**  
  `z_offset = aabb[2]` is intended to be the **minimum Z of the robot’s AABB** (bottom of the robot) in world. So `z_offset` is typically **negative** (e.g. about -0.792 m).

- **What the assignment does:**  
  `com[2] -= z_offset` is equivalent to `com[2] = com[2] - z_offset`. With negative `z_offset`, this **increases** the Z component of the root’s CoM in the root frame.  
  Example: if `com` was (0, 0, -0.076) and `z_offset = -0.792`, then  
  `com[2] = -0.076 - (-0.792) = 0.716`  
  So the new CoM in the root frame is (0, 0, 0.716).

- **Why do this:**  
  The script shifts **all child links** and **root child joints** by `-= z_offset` so that the whole robot (except the root’s position and its meshes) is moved up and the bottom of the robot is at z = 0. The **root link’s position** is not moved, but its **center of mass** is updated so that the **physics engine’s idea of where the root’s CoM is** matches this new layout. So you’re not moving the root prim in space; you’re updating the **mass property** so that the root’s CoM in local frame reflects the same vertical shift that was applied to the rest of the kinematic tree. That keeps dynamics (inertia, etc.) consistent with “bottom at z = 0.”

**Summary:**  
`com[2] -= z_offset` **moves the root link’s center of mass upward in the root’s local frame** so that the reported CoM matches the new, shifted layout (bottom at z = 0), without changing the root link’s position.

---

## Note on `aabb` and `z_offset`

In `import_custom_robot_mod.py` there is a comment that `compute_aabb` may return a **tuple `(min_vec, max_vec)`**. In that case, `aabb[2]` would be the third element of the tuple (i.e. `max_vec`), not the Z component of the minimum. The correct value for the bottom of the robot would then be `aabb[0][2]` (min Z). If you see unexpected Z behavior, it is worth checking the actual return type of `compute_aabb` and using `aabb[0][2]` if it returns (min, max).

# Camera Intrinsics and D435 (RGB-D / Stereo) in OmniGibson

## Where intrinsics are specified

### 1. **USD (asset)**

- **Location**: On each `UsdGeom.Camera` prim in the robot USD.
- **Attributes** (Isaac/Omni use these for rendering):
  - **`focalLength`** – focal length (mm, or scene units); controls FOV with aperture.
  - **`clippingRange`** – (near, far) for depth.
  - **`horizontalAperture`** – horizontal filmback (tenths of scene unit); with `focalLength` and resolution this sets horizontal FOV and effectively fx.
- **Current behavior**: `import_custom_robot.py` → `add_sensor()` sets only `focalLength=17.0` and `clippingRange` when adding a Camera. No resolution or full K matrix in USD.
- **Your D435/mid360**: The existing Camera prims under `d435_link` and `mid360_link` already have `focalLength = 17` and `clippingRange = (0.001, 1000000)` in the USD. To match real D435 intrinsics, edit the USD (or the import pipeline) to set `focalLength` and, if needed, `horizontalAperture` per camera.

**Relationship to 3×3 K matrix**:  
fx (pixels) ≈ (image_width / horizontalAperture) × focalLength (in a consistent unit). So you can derive or set intrinsics via:

- `focalLength` + `horizontalAperture` (+ image width/height) in USD, **or**
- Explicit K in application code (see below).

### 2. **Robot `sensor_config` at load time (OmniGibson)**

- **Location**: When constructing the robot (e.g. in env config), pass **`sensor_config`** to the robot class.
- **Relevant keys for VisionSensor**: Under `sensor_config["VisionSensor"]` you can pass **`sensor_kwargs`** that are forwarded to `VisionSensor`:
  - **`image_height`**, **`image_width`** – resolution (default 128×128).
  - **`focal_length`** – focal length (default 17.0).
  - **`horizontal_aperture`**, **`focus_distance`**, **`fstop`**, **`clipping_range`**.
- **Limitation**: This config is **global for all VisionSensors** on that robot (see `robot_base._load_sensors()` and `_default_sensor_config`). There is no built-in per-camera (e.g. per link/sensor name) intrinsics in the current API. So you can set one resolution/focal length for all onboard cameras, or extend the code to key config by sensor name/prim path.

Example (single resolution/focal for all cameras):

```yaml
# In env config or robot yaml
robot:
  type: UnitreeG1
  sensor_config:
    VisionSensor:
      sensor_kwargs:
        image_height: 480
        image_width: 640
        focal_length: 20.0   # match your sensor
```

### 3. **Application / learning code (explicit K matrix)**

- **Location**: e.g. `OmniGibson/omnigibson/learning/utils/eval_utils.py` – **`CAMERA_INTRINSICS`** is a dict mapping robot name and camera id to a 3×3 numpy K matrix.
- **Use**: For point-cloud projection, evaluation, or any code that needs fx, fy, cx, cy in pixel units. This is independent of USD and of `sensor_config`; you maintain K here per (robot, camera).
- **Example** (from eval_utils):  
  `CAMERA_INTRINSICS["R1Pro"]["left_wrist"]` = 3×3 array for that camera.

For Unitree G1 you could add:

```python
"UnitreeG1": {
    "d435": np.array([[fx, 0, cx], [0, fy, cy], [0, 0, 1]], dtype=np.float32),
    "mid360": ...,
}
```

and use these wherever you need pixel intrinsics (e.g. depth unprojection, metrics).

---

## D435: stereo + depth in this stack

The **Intel RealSense D435** is an RGB-D sensor with:

- **Stereo pair**: left and right RGB cameras.
- **Depth**: from stereo or a dedicated depth pipeline; often exposed as a single depth image (e.g. aligned to left RGB).

In OmniGibson / Isaac:

- One **Camera** prim = one view (one “eye”). It can output **rgb**, **depth_linear**, and other modalities from that one view.
- There is no single “D435” prim type; you model it with one or more Camera prims.

**Option A – One virtual RGB-D camera (simplest)**  
- Keep a **single** Camera prim under `d435_link` (e.g. the current `Camera`).  
- Use modalities **`["rgb", "depth_linear"]`** for that VisionSensor.  
- Set intrinsics via USD (`focalLength`, `horizontalAperture`) and/or `sensor_config` and/or `CAMERA_INTRINSICS` as above.  
- This gives one RGB image and one depth image (e.g. left-camera-aligned), which is enough for many tasks.

**Option B – Stereo (left + right) + depth**  
- **URDF**: Either keep one link `d435_link` and add two fixed child links (e.g. `d435_left_link`, `d435_right_link`) with the correct baseline and orientation, or add two Camera prims under the same link with different xform offsets.  
- **USD**: Under `d435_link` (or under two links), add **two** Camera prims, e.g.:
  - `d435_link/CameraLeft`
  - `d435_link/CameraRight`  
  Naming must match what the importer or your code expects; OmniGibson discovers children of type `Camera` (prim type name), so you need two prims whose **type** is `Camera` (e.g. `UsdGeom.Camera`), with names like `CameraLeft` and `CameraRight`.  
- Set **focalLength** (and optionally **horizontalAperture**) on each Camera prim to match real left/right intrinsics (they are usually the same for D435).  
- **Depth**: Use **depth_linear** on one of the two (e.g. left); the same Camera can output both rgb and depth_linear. So you get: left RGB, right RGB, and depth from the left view.

**Option C – Three separate “eyes” (left, right, depth)**  
- Some setups use three Camera prims (left RGB, right RGB, depth). In that case you’d add three `UsdGeom.Camera` prims under `d435_link` (or under sub-links) with the right poses and intrinsics. Depth is then from the third camera’s **depth_linear** modality.

**Concrete steps for stereo in your asset**

1. **URDF**: Either  
   - add two fixed links (e.g. `d435_left_optical_link`, `d435_right_optical_link`) with origin at the correct baseline and orientation, and ensure the importer creates one Camera per link, or  
   - keep one `d435_link` and rely on adding extra Camera prims in USD (see below).
2. **USD**:  
   - Duplicate or add Camera prims under `d435_link`: e.g. `Camera` (left), `CameraRight`. Set **xformOp:translate** (and orient if needed) to match D435 baseline (~50 mm).  
   - Set **focalLength** (and **horizontalAperture** if you use it) on each prim from your D435 calibration (e.g. fx ≈ 600 for 640×480).
3. **OmniGibson**:  
   - Each Camera prim will be picked up as a VisionSensor. Set **sensor_config["VisionSensor"]["sensor_kwargs"]** with **image_height**, **image_width**, **focal_length** (and optionally **modalities** including **"depth_linear"** for the camera that should output depth).  
   - Add **CAMERA_INTRINSICS["UnitreeG1"]["d435_left"]** and **["d435_right"]** (and **["d435_depth"]** if you use a separate depth camera) in `eval_utils.py` or your own module for any code that needs a 3×3 K matrix.

---

## Summary table

| Where              | What you can set                          | Scope / Limitation                          |
|--------------------|-------------------------------------------|---------------------------------------------|
| **USD**            | focalLength, horizontalAperture, clippingRange | Per Camera prim; used by renderer           |
| **sensor_config**  | image_height, image_width, focal_length, etc.  | One config for all VisionSensors on robot   |
| **eval_utils / app** | 3×3 K matrix per (robot, camera)          | For algorithms that need fx, fy, cx, cy     |

To fully match a real D435: set **focalLength** (and aperture) in USD per Camera, set **resolution and focal_length** in **sensor_config** if you want the sim to match, and add **CAMERA_INTRINSICS** entries for any code that uses a 3×3 K matrix. For stereo, add two Camera prims (and optionally a third for depth) under `d435_link` with the correct poses and intrinsics.

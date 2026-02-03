# XR Error Fix

## Problem
When running OmniGibson, you may see this error:
```
[Error] [omni.kit.xr.core.plugin] An XRError occurred (setupGpuTools, ../../../source/extensions/omni.kit.xr.core/plugins/omni.kit.xr.core/XRCore.cpp, 2747): failed to find gpu foundation devices
```

## Root Cause
The XR (Extended Reality/Virtual Reality) extension is enabled by default in the OmniGibson kit file (`omnigibson_4_5_0.kit`), but it tries to initialize GPU foundation devices that may not be available or properly configured. This causes the error even when XR is not needed.

## Solution Applied
1. **Removed XR dependency from kit file**: Removed `"omni.kit.xr.profile.vr"` from the dependencies in `omnigibson_4_5_0.kit` to prevent it from loading automatically
2. **Added explicit disable settings**: Added settings in the kit file to explicitly disable XR extensions
3. **Updated simulator.py**: Modified `OmniGibson/omnigibson/simulator.py` to **always disable XR extensions by default** via command line arguments as a backup

### Changes Made
- Modified `simulator.py` to disable XR extensions by default
- Added environment variable `OMNIGIBSON_ENABLE_XR` to allow explicit enabling if needed
- XR extensions are now disabled unless explicitly enabled via `OMNIGIBSON_ENABLE_XR=1`

### How to Use

**Default behavior (XR disabled):**
```bash
# Just run your script normally - XR will be disabled automatically
python your_script.py
```

**If you need XR (e.g., for VR support):**
```bash
# Explicitly enable XR
OMNIGIBSON_ENABLE_XR=1 python your_script.py
```

## Impact
- ✅ XR error will no longer appear in logs
- ✅ Faster startup (XR extension won't try to initialize)
- ✅ No functional impact (XR is rarely needed for most use cases)
- ✅ Can still enable XR if needed via environment variable

## Verification
After this fix, you should no longer see the "failed to find gpu foundation devices" error when starting OmniGibson.

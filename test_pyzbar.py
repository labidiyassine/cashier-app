"""Diagnostic: does pyzbar work at all on this machine?"""
import sys

print("Python:", sys.version)
print("Platform:", sys.platform)

# 1. Can we import pyzbar?
try:
    from pyzbar import pyzbar
    print("[OK] pyzbar imported")
except Exception as e:
    print("[FAIL] pyzbar import:", e)
    sys.exit(1)

# 2. Where is pyzbar looking for the zbar DLL?
try:
    from pyzbar import zbar_library
    print("zbar_library module:", zbar_library.__file__)
except Exception as e:
    print("[FAIL] zbar_library:", e)

# 3. Try to explicitly load the DLLs the way pyzbar does
import ctypes
for dll_name in ["libzbar-64.dll", "libzbar-0.dll", "libiconv.dll"]:
    try:
        ctypes.CDLL(dll_name)
        print(f"[OK] loaded {dll_name} via default search")
    except Exception as e:
        print(f"[?] could not default-load {dll_name}: {e}")

# 4. Can we actually call pyzbar.decode on an image?
import numpy as np
# Create a dummy image (just to see if the function CALL works, not detection)
dummy = np.zeros((100, 100, 3), dtype=np.uint8)
try:
    results = pyzbar.decode(dummy)
    print("[OK] pyzbar.decode() ran without crashing. results:", results)
except Exception as e:
    print("[FAIL] pyzbar.decode crashed:", repr(e))

print("\nDiagnostic complete.")

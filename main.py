import sys

if sys.platform == "win32":
    # ctranslate2 (faster-whisper's backend) bundles its own, incomplete cudnn64_9.dll.
    # Windows resolves DLLs by name, so whichever of ctranslate2/torch loads cudnn64_9.dll
    # first "wins" process-wide. Pinning torch's complete copy before anything else avoids
    # ctranslate2's copy shadowing it and breaking the TTS model's cuDNN convolutions.
    import ctypes
    import os
    import torch
    _cudnn_dll = os.path.join(os.path.dirname(torch.__file__), "lib", "cudnn64_9.dll")
    if os.path.exists(_cudnn_dll):
        ctypes.WinDLL(_cudnn_dll)

from glados.app import run

if __name__ == "__main__":
    run()

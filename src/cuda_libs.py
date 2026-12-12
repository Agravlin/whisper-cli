import ctypes
import importlib.util
import os
import sys


def find_package_dir(package):
    try:
        spec = importlib.util.find_spec(package)
    except ModuleNotFoundError:
        return None

    if spec is None or not spec.submodule_search_locations:
        return None
    return list(spec.submodule_search_locations)[0]


def load_cuda_libs():
    # The system can't find CUDA libraries that were installed with pip,
    # so we load them ourselves. Saves you from setting LD_LIBRARY_PATH
    for package, linux_lib in (
        ("nvidia.cublas", "libcublas.so.12"),
        ("nvidia.cudnn", "libcudnn.so.9"),
    ):
        package_dir = find_package_dir(package)
        if package_dir is None:
            continue

        if sys.platform == "win32":
            # I didn't test this on Windows, but it should work
            bin_dir = os.path.join(package_dir, "bin")
            os.environ["PATH"] = bin_dir + os.pathsep + os.environ["PATH"]
        else:
            try:
                ctypes.CDLL(
                    os.path.join(package_dir, "lib", linux_lib),
                    mode=ctypes.RTLD_GLOBAL,
                )
            except OSError:
                # CTranslate2 gives a clear error if it really can't find them
                pass

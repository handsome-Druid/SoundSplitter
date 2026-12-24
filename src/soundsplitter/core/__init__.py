from sys import platform

if platform == "win32":
    import comtypes  # noqa: F401

    from .windows import *
elif platform == "linux":
    from .linux import *
else:
    raise NotImplementedError(f"Platform {platform!r} is not supported.")

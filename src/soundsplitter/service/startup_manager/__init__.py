from sys import platform

if platform == "win32":
    from .windows import StartupManager
elif platform == "linux":
    from .linux import StartupManager

__all__: list[str] = ["StartupManager"]

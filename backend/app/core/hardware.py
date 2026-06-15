from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
from dataclasses import dataclass

try:
    import psutil
except ModuleNotFoundError:
    psutil = None


@dataclass(frozen=True)
class DetectedGpu:
    name: str
    vram_gb: float | None
    vendor: str | None


@dataclass(frozen=True)
class DetectedHardware:
    cpu: str
    ram_gb: float
    gpus: list[DetectedGpu]
    disk_free_gb: float
    os: str
    is_apple_silicon: bool
    unified_memory_gb: float | None


def detect_hardware() -> DetectedHardware:
    system = platform.system()
    ram_gb = _detect_ram_gb(system)
    disk_free_gb = round(shutil.disk_usage(".").free / 1024**3, 1)

    return DetectedHardware(
        cpu=_detect_cpu_name(system),
        ram_gb=ram_gb,
        gpus=_detect_gpus(system),
        disk_free_gb=disk_free_gb,
        os=f"{platform.system()} {platform.release()} ({platform.machine()})",
        is_apple_silicon=_is_apple_silicon(),
        unified_memory_gb=ram_gb if _is_apple_silicon() else None,
    )


def _detect_ram_gb(system: str) -> float:
    if psutil is not None:
        return round(psutil.virtual_memory().total / 1024**3, 1)

    if system == "Windows":
        output = _run_powershell_json(
            "Get-CimInstance Win32_ComputerSystem | "
            "Select-Object TotalPhysicalMemory | ConvertTo-Json -Compress"
        )
        if isinstance(output, dict) and output.get("TotalPhysicalMemory"):
            return round(int(output["TotalPhysicalMemory"]) / 1024**3, 1)

        dotnet_memory = _run_command(
            [
                "powershell.exe",
                "-NoProfile",
                "-Command",
                "Add-Type -AssemblyName Microsoft.VisualBasic; "
                "[Microsoft.VisualBasic.Devices.ComputerInfo]::new().TotalPhysicalMemory",
            ]
        )
        if dotnet_memory.isdigit():
            return round(int(dotnet_memory) / 1024**3, 1)

    if system == "Darwin":
        raw = _run_command(["sysctl", "-n", "hw.memsize"])
        if raw.isdigit():
            return round(int(raw) / 1024**3, 1)

    return 0


def _detect_cpu_name(system: str) -> str:
    if system == "Windows":
        output = _run_powershell_json(
            "Get-CimInstance Win32_Processor | "
            "Select-Object -First 1 -Property Name | ConvertTo-Json -Compress"
        )
        if isinstance(output, dict) and output.get("Name"):
            return str(output["Name"]).strip()

    if system == "Darwin":
        name = _run_command(["sysctl", "-n", "machdep.cpu.brand_string"])
        if name:
            return name

    return (
        os.environ.get("PROCESSOR_IDENTIFIER")
        or platform.processor()
        or platform.machine()
        or "Unknown CPU"
    )


def _detect_gpus(system: str) -> list[DetectedGpu]:
    nvidia_gpus = _detect_nvidia_gpus()
    if nvidia_gpus:
        return nvidia_gpus

    if system == "Windows":
        gpus = _detect_windows_gpus()
        if gpus:
            return gpus

    if system == "Darwin":
        chip = _run_command(["sysctl", "-n", "machdep.cpu.brand_string"])
        if "Apple" in chip:
            return [DetectedGpu(name=chip, vram_gb=None, vendor="Apple")]

    return []


def _detect_nvidia_gpus() -> list[DetectedGpu]:
    raw = _run_command(
        [
            "nvidia-smi",
            "--query-gpu=name,memory.total",
            "--format=csv,noheader,nounits",
        ]
    )
    if not raw:
        return []

    gpus: list[DetectedGpu] = []
    for line in raw.splitlines():
        parts = [part.strip() for part in line.split(",")]
        if len(parts) < 2:
            continue
        name = parts[0]
        try:
            vram_gb = round(float(parts[1]) / 1024, 1)
        except ValueError:
            vram_gb = None
        gpus.append(DetectedGpu(name=name, vram_gb=vram_gb, vendor="NVIDIA"))
    return gpus


def _detect_windows_gpus() -> list[DetectedGpu]:
    data = _run_powershell_json(
        "Get-CimInstance Win32_VideoController | "
        "Select-Object Name,AdapterRAM | ConvertTo-Json -Compress"
    )
    if not data:
        return []

    rows = data if isinstance(data, list) else [data]
    gpus: list[DetectedGpu] = []

    for row in rows:
        name = str(row.get("Name") or "Unknown GPU").strip()
        adapter_ram = row.get("AdapterRAM")
        vram_gb = None
        if isinstance(adapter_ram, int) and adapter_ram > 0:
            vram_gb = round(adapter_ram / 1024**3, 1)
        gpus.append(DetectedGpu(name=name, vram_gb=vram_gb, vendor=_guess_vendor(name)))

    return gpus


def _guess_vendor(name: str) -> str | None:
    lowered = name.lower()
    if "nvidia" in lowered or "rtx" in lowered or "gtx" in lowered:
        return "NVIDIA"
    if "amd" in lowered or "radeon" in lowered:
        return "AMD"
    if "intel" in lowered or "arc" in lowered or "iris" in lowered:
        return "Intel"
    if "apple" in lowered:
        return "Apple"
    return None


def _is_apple_silicon() -> bool:
    return platform.system() == "Darwin" and platform.machine() == "arm64"


def _run_powershell_json(command: str) -> object | None:
    raw = _run_command(["powershell.exe", "-NoProfile", "-Command", command])
    if not raw:
        return None
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return None


def _run_command(args: list[str]) -> str:
    try:
        completed = subprocess.run(
            args,
            check=False,
            capture_output=True,
            text=True,
            timeout=5,
        )
    except (OSError, subprocess.TimeoutExpired):
        return ""

    if completed.returncode != 0:
        return ""
    return completed.stdout.strip()

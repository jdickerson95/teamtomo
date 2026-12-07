#!/usr/bin/env python3
"""Report whether this Python environment can run TeamTomo workflows.

Stdlib-only (PyTorch is imported if present), so any Python 3.8+ can run it. It
reports on the interpreter that runs it: run it with an environment's own Python to
check that environment.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from importlib import metadata
from pathlib import Path

# packages each workflow skill needs; keep in step with the skills' setup checks
WORKFLOWS = {
    "movies-to-micrographs": [
        "torch-motion-correction",
        "torch-fourier-filter",
    ],
    "ctf-estimation": [
        "torch-ctf-estimation",
        "torch-ctf",
    ],
    "tilt-series-to-tomogram": [
        "torch-tiltxcorr",
        "torch-tsa-fiducial-tracking",
        "torch-tsa-fit-to-tracks",
        "torch-tsa-projection-matching",
        "torch-refine-tilt-axis-angle",
        "torch-reconstruct-tomogram",
        "torch-ctf-estimation",
    ],
    "template-matching-2d": [
        "torch-calculate-electrostatic-potential",
        "torch-2dtm",
        "torch-ctf",
        "torch-fourier-filter",
    ],
    "validate-map": [
        "torch-fourier-shell-correlation",
        "torch-local-resolution",
        "torch-fit-in-map",
    ],
    "simulate-volume": [
        "torch-calculate-electrostatic-potential",
        "torch-structure-manipulation",
        "mmdf",
    ],
    "simulate-images": [
        "torch-simulate-image",
        "torch-scattering",
        "torch-ctf",
        "torch-transform-image",
    ],
}

CONFIG_ENV = "TEAMTOMO_PLUGINS_CONFIG"
DEFAULT_CONFIG = Path("~/.config/teamtomo/config.toml")


def package_versions() -> dict:
    names = {"teamtomo", *(p for pkgs in WORKFLOWS.values() for p in pkgs)}
    versions = {}
    for name in sorted(names):
        try:
            versions[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            versions[name] = None
    return versions


def torch_info() -> dict:
    try:
        import torch
    except ImportError:
        return {"installed": False}
    available = torch.cuda.is_available()
    devices = []
    if available:
        devices = [
            torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())
        ]
    return {
        "installed": True,
        "version": torch.__version__,
        "cuda_build": torch.version.cuda,
        "cuda_available": available,
        "devices": devices,
    }


def nvidia_smi_info() -> dict:
    exe = shutil.which("nvidia-smi")
    if exe is None:
        return {"found": False}
    try:
        out = subprocess.run(
            [exe], capture_output=True, text=True, timeout=30, check=True
        ).stdout
    except (subprocess.SubprocessError, OSError) as err:
        return {"found": True, "error": str(err)}
    match = re.search(r"CUDA Version:\s*([\d.]+)", out)
    return {"found": True, "driver_cuda": match.group(1) if match else None}


def scheduler_info() -> dict:
    return {
        "sbatch": shutil.which("sbatch"),
        "in_slurm_job": "SLURM_JOB_ID" in os.environ,
    }


def config_info() -> dict:
    path = Path(os.environ.get(CONFIG_ENV, DEFAULT_CONFIG)).expanduser()
    return {"path": str(path), "exists": path.is_file()}


def workflow_status(versions: dict) -> dict:
    status = {}
    for workflow, needed in WORKFLOWS.items():
        missing = [name for name in needed if versions.get(name) is None]
        status[workflow] = {"ready": not missing, "missing": missing}
    return status


def collect() -> dict:
    versions = package_versions()
    return {
        "python": {"version": platform.python_version(), "executable": sys.executable},
        "platform": platform.platform(),
        "torch": torch_info(),
        "nvidia_smi": nvidia_smi_info(),
        "scheduler": scheduler_info(),
        "config": config_info(),
        "packages": versions,
        "workflows": workflow_status(versions),
    }


def print_summary(report: dict) -> None:
    py = report["python"]
    print(f"Python {py['version']} ({py['executable']})")
    t = report["torch"]
    if not t["installed"]:
        print("PyTorch: not installed")
    else:
        gpus = ", ".join(t["devices"]) or "no GPU visible"
        print(f"PyTorch {t['version']} (CUDA build {t['cuda_build']}): {gpus}")
    smi = report["nvidia_smi"]
    if smi["found"]:
        print(f"nvidia-smi: driver supports CUDA {smi.get('driver_cuda')}")
    else:
        print("nvidia-smi: not found")
    sched = report["scheduler"]
    print(
        f"Slurm: {'sbatch at ' + sched['sbatch'] if sched['sbatch'] else 'not found'}"
    )
    cfg = report["config"]
    print(f"Config: {cfg['path']} ({'exists' if cfg['exists'] else 'missing'})")
    print("Workflows:")
    for name, status in report["workflows"].items():
        if status["ready"]:
            print(f"  {name}: ready")
        else:
            print(f"  {name}: missing {', '.join(status['missing'])}")


def main(argv: list | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="print the report as JSON")
    args = parser.parse_args(argv)
    report = collect()
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print_summary(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())

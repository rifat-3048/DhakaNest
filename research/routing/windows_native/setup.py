"""Explicitly authorized wheel-only setup; verify every wheel against PyPI metadata."""

import argparse
from email.parser import Parser
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from urllib.request import urlopen
import zipfile

HERE = Path(__file__).resolve().parent


def immutable(path, contents):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if path.read_bytes() != contents:
            raise ValueError(f"Existing evidence differs: {path}")
    else:
        with path.open("xb") as stream:
            stream.write(contents)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    if not args.execute:
        raise PermissionError("Installation needs explicit --execute authorization")
    if sys.platform != "win32" or sys.version_info[:3] != (3, 12, 10) or platform.machine().upper() != "AMD64":
        raise RuntimeError("Use Windows AMD64 CPython 3.12.10; no source-build fallback")
    runtime = HERE / "runtime"
    runtime.mkdir(exist_ok=True)
    venv = runtime / ".venv"
    python = venv / "Scripts/python.exe"
    env = {k: v for k, v in os.environ.items() if k not in {"PYTHONPATH", "PYTHONHOME"}}
    env.update(PIP_CONFIG_FILE=os.devnull, PIP_DISABLE_PIP_VERSION_CHECK="1", PROJ_NETWORK="OFF",
               PIP_CACHE_DIR=str(runtime / "pip-cache"))
    def run(command):
        value = subprocess.run(command, capture_output=True, text=True, env=env)
        with (runtime / "setup.log").open("a", encoding="utf-8") as log:
            log.write(json.dumps(command) + "\n" + value.stdout + value.stderr + "\n")
        if value.returncode:
            raise RuntimeError(f"Setup failed; inspect {runtime / 'setup.log'}: {value.stderr[-1600:]}")
        return value.stdout
    if venv.exists() and not args.resume:
        raise FileExistsError("Environment already exists; review setup.log and use --resume explicitly")
    if not venv.exists():
        run([sys.executable, "-m", "venv", str(venv)])
    if not python.is_file():
        raise RuntimeError("Partial environment rejected; never use system Python as fallback")
    cfg = (venv / "pyvenv.cfg").read_text().lower()
    if "include-system-site-packages = false" not in cfg:
        raise RuntimeError("System site-packages must be disabled")
    probe = json.loads(run([str(python), "-c", "import sys,site,json; print(json.dumps({'isolated':sys.prefix!=sys.base_prefix,'system_site':site.ENABLE_USER_SITE,'prefix':sys.prefix}))"]))
    if not probe["isolated"] or probe["system_site"] or Path(probe["prefix"]).resolve() != venv.resolve():
        raise RuntimeError("Environment isolation verification failed")
    run([str(python), "-m", "pip", "--version"])
    wheelhouse = runtime / "wheelhouse"
    wheelhouse.mkdir(exist_ok=True)
    run([str(python), "-m", "pip", "download", "--index-url", "https://pypi.org/simple",
         "--only-binary=:all:", "--dest", str(wheelhouse), "-r", str(HERE / "requirements.in")])
    records, names, lines = [], set(), []
    for wheel in sorted(wheelhouse.iterdir()):
        if wheel.suffix != ".whl":
            raise RuntimeError("Source artifact found in wheelhouse; compilation prohibited")
        with zipfile.ZipFile(wheel) as archive:
            metadata = [n for n in archive.namelist() if n.endswith(".dist-info/METADATA")]
            if len(metadata) != 1:
                raise ValueError("Ambiguous wheel distribution metadata")
            info = Parser().parsestr(archive.read(metadata[0]).decode())
        name, version = info["Name"], info["Version"]
        if name.lower() in names:
            raise RuntimeError("Multiple wheel versions: use a new reviewed runtime rather than guessing")
        names.add(name.lower())
        digest = hashlib.sha256(wheel.read_bytes()).hexdigest()
        with urlopen(f"https://pypi.org/pypi/{name}/{version}/json", timeout=30) as response:
            release = json.load(response)
        official = next((r for r in release["urls"] if r["filename"] == wheel.name), None)
        if official is None or official["digests"]["sha256"] != digest:
            raise ValueError("Wheel differs from official distribution hash")
        records.append({"name": name, "version": version, "filename": wheel.name, "sha256": digest, "source_url": official["url"]})
        lines.append(f"{name}=={version} --hash=sha256:{digest}")
    immutable(HERE / "requirements-windows.lock.txt", ("\n".join(sorted(lines)) + "\n").encode())
    immutable(HERE / "wheel-provenance-v1.json", (json.dumps(records, sort_keys=True, indent=2) + "\n").encode())
    run([str(python), "-m", "pip", "install", "--no-index", "--only-binary=:all:", "--require-hashes",
         "--find-links", str(wheelhouse), "-r", str(HERE / "requirements-windows.lock.txt")])
    check = run([str(python), "-m", "pip", "check"])
    imports = run([str(python), "-c", "import osmium,networkx,numpy,scipy,pyproj,shapely,sys,json,importlib.metadata as m; print(json.dumps({'python':sys.version,'prefix':sys.prefix,'versions':{n:m.version(n) for n in ['osmium','networkx','numpy','scipy','pyproj','shapely']}}))"])
    immutable(HERE / "environment-v1.json", (json.dumps({"verification": json.loads(imports), "pip_check": check.strip(), "windows_wheels_only": True}, sort_keys=True, indent=2) + "\n").encode())
    print(imports, check)


if __name__ == "__main__":
    main()

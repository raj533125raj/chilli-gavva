#!/usr/bin/env python3
"""tools/ci_install.py — Robust CI dependency installer for Chilli Gavva robot.

Installs Pillow with 3 retries, exponential backoff, and pip cache usage.
Installs poppler-utils and fonts via apt only if really needed (prefer none).
Prints a clear one-line log summary on completion or failure.

With --store FOLDER (a folder that GitHub keeps between runs) the finished parts are only copied: Pillow as it was
unpacked, and the exact .deb files. Everything is looked at after that. When anything is missing, changed or refuses to
start, the normal way runs and the store is filled again (step output "store=new", so the workflow saves it).
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import sysconfig
import time

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REQUIREMENTS = ROOT / ".agent-image-requirements.txt"
DEFAULT_PACKAGE = "Pillow==11.3.0"
PACKAGES = ("poppler-utils", "fonts-urw-base35")
ARCHIVES = Path("/var/cache/apt/archives")
_PIP_CACHE = []


def check_pillow_installed():
    """Return True if PIL (Pillow) can be imported successfully."""
    try:
        import PIL  # noqa: F401
        return True
    except ImportError:
        return False


def check_dpkg_installed(package_name):
    """Return True if a debian package is already installed via dpkg-query."""
    try:
        res = subprocess.run(
            ["dpkg-query", "-W", "-f=${Status}", package_name],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            check=False,
        )
        return (res.stdout or "").strip() == "install ok installed"
    except (FileNotFoundError, OSError):
        return False


def get_pip_cache_dir():
    """Retrieve pip cache directory path or default to ~/.cache/pip."""
    try:
        res = subprocess.run(
            [sys.executable, "-m", "pip", "cache", "dir"],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            check=False,
        )
        if res.returncode == 0 and res.stdout.strip():
            return res.stdout.strip()
    except (FileNotFoundError, OSError):
        pass
    return os.path.expanduser("~/.cache/pip")


def install_pillow(
    requirements_file=None,
    package=DEFAULT_PACKAGE,
    retries=3,
    backoff_factor=2.0,
    initial_delay=1.0,
    sleeper=time.sleep,
    runner=subprocess.run,
    log_func=print,
):
    """Install Pillow via pip with retries and exponential backoff.

    Returns:
        tuple: (success: bool, attempts: int, message: str)
    """
    req_file = Path(requirements_file) if requirements_file else DEFAULT_REQUIREMENTS
    if not _PIP_CACHE:          # asking pip takes longer than the answer is worth: once is enough
        _PIP_CACHE.append(get_pip_cache_dir())
    cache_dir = _PIP_CACHE[0]

    base_cmd = [
        sys.executable,
        "-m",
        "pip",
        "install",
        "--disable-pip-version-check",
    ]
    if cache_dir:
        base_cmd.extend(["--cache-dir", cache_dir])

    if req_file.is_file():
        cmd = base_cmd + ["-r", str(req_file)]
        target_name = f"-r {req_file.name}"
    else:
        cmd = base_cmd + [package]
        target_name = package

    last_error = ""
    delay = initial_delay

    for attempt in range(1, retries + 1):
        try:
            res = runner(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                check=False,
            )
            if res.returncode == 0:
                return (True, attempt, f"Installed {target_name} on attempt {attempt}")
            last_error = (res.stdout or "").strip().splitlines()[-1] if res.stdout else f"exit {res.returncode}"
        except OSError as e:
            last_error = str(e)

        if attempt < retries:
            sleeper(delay)
            delay *= backoff_factor

    return (False, retries, f"Failed to install {target_name} after {retries} attempts: {last_error}")


def ensure_apt_packages(
    packages=("poppler-utils", "fonts-urw-base35"),
    runner=subprocess.run,
    checker=check_dpkg_installed,
    prefer_none=True,
    retries=3,
):
    """Install debian packages only if missing, retrying on network issues.

    Returns:
        tuple: (success: bool, installed_count: int, message: str)
    """
    if prefer_none:
        # Check if already installed
        missing = [pkg for pkg in packages if not checker(pkg)]
        if not missing:
            return (True, 0, "All apt packages already installed")
    else:
        missing = list(packages)

    # Need sudo apt-get
    if not shutil.which("apt-get"):
        return (False, 0, "apt-get not available on system")

    # Update first
    update_cmd = ["sudo", "apt-get", f"-o Acquire::Retries={retries}", "update", "-qq"]
    try:
        runner(update_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
    except OSError:
        pass

    install_cmd = [
        "sudo",
        "apt-get",
        f"-o Acquire::Retries={retries}",
        "-o",
        "APT::Keep-Downloaded-Packages=true",
        "install",
        "-y",
        "-qq",
        "--fix-broken",
        "--no-install-recommends",
    ] + missing

    try:
        res = runner(install_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        if res.returncode == 0:
            return (True, len(missing), f"Installed apt packages: {', '.join(missing)}")
        return (False, 0, f"apt-get install failed with exit code {res.returncode}")
    except OSError as e:
        return (False, 0, f"apt-get failed: {e}")


# ---- the store: finished parts from an earlier run ------------------------------------------------------------------
def wanted(requirements_file=None, package=DEFAULT_PACKAGE):
    """'Pillow==11.3.0' from the requirements file, else the package."""
    try:
        lines = [line.strip() for line in Path(requirements_file or DEFAULT_REQUIREMENTS).read_text().splitlines() if line.strip()]
    except OSError:
        lines = []
    return lines[0] if len(lines) == 1 else package


def system():
    """The parts of one system never go into another one."""
    try:
        name = Path("/etc/os-release").read_text()
    except OSError:
        name = sys.platform
    return hashlib.sha256((name + sys.version + sysconfig.get_platform()).encode()).hexdigest()


def prints(folder):
    folder = Path(folder)
    return {str(path.relative_to(folder)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(folder.rglob("*")) if path.is_file() and path.name != "made.json"}


def store_is_good(store, need):
    """True when the store was made for this system and this requirement and every file is still exactly the same."""
    try:
        made = json.loads((Path(store) / "made.json").read_text())
        return made["system"] == system() and made["need"] == need and bool(made["files"]) and made["files"] == prints(store)
    except (OSError, ValueError, KeyError, TypeError):
        return False


def pillow_answers(need, runner=subprocess.run):
    """A new Python really starts Pillow in the wanted version."""
    try:
        res = runner([sys.executable, "-c", "import PIL.Image, PIL.ImageFont, PIL._imaging, PIL._imagingft; print(PIL.__version__)"],
                     stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, check=False)
    except OSError:
        return False
    return res.returncode == 0 and (res.stdout or "").strip() == need.partition("==")[2]


def from_store(store, need, runner=subprocess.run, checker=check_dpkg_installed, site=None):
    """Copy the finished parts. True only when Pillow answers and both packages are installed."""
    store = Path(store)
    if not store_is_good(store, need):
        return False
    try:
        shutil.copytree(store / "site", site or sysconfig.get_path("purelib"), dirs_exist_ok=True)
        if any(not checker(name) for name in PACKAGES):
            # The index of the manual pages takes longer than everything else here, and nobody reads one in this run.
            runner(["sudo", "rm", "-f", "/var/lib/man-db/auto-update"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
            runner(["sudo", "dpkg", "-i", *map(str, sorted((store / "debs").glob("*.deb")))],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
    except OSError:
        return False
    return pillow_answers(need, runner) and all(checker(name) for name in PACKAGES)


def archives(folder=ARCHIVES):
    return set(Path(folder).glob("*.deb"))


def fill_store(store, need, debs, site=None, there=False):
    """Keep what was just installed. Returns False (and an empty store) when a part is missing.
    there: this machine had both packages before anything was fetched, so there is no .deb to keep."""
    from importlib import metadata
    store, site = Path(store), Path(site or sysconfig.get_path("purelib"))
    shutil.rmtree(store, ignore_errors=True)
    try:
        rows = [row for row in metadata.distribution("pillow").files or () if ".." not in row.parts and "__pycache__" not in row.parts]
        for row in rows:
            target = store / "site" / row
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(site / row, target)
        (store / "debs").mkdir(parents=True, exist_ok=True)
        for deb in debs:
            shutil.copyfile(deb, store / "debs" / deb.name)
        if not rows or not (debs or there):
            raise OSError("a part is missing")
        (store / "made.json").write_text(json.dumps({"system": system(), "need": need, "files": prints(store)}))
        return True
    except (OSError, metadata.PackageNotFoundError):
        shutil.rmtree(store, ignore_errors=True)
        return False


def install_with_store(store, requirements_file=None, package=DEFAULT_PACKAGE, retries=3, backoff=2.0, log_func=print, normal=None):
    """The store when it is good, else the normal way and a new store."""
    began, need = time.time(), wanted(requirements_file, package)
    if from_store(store, need):
        log_func(f"[ci_install] status=SUCCESS from the store time={time.time() - began:.2f}s")
        return 0
    before, there = archives(), all(check_dpkg_installed(name) for name in PACKAGES)
    rc = (normal or run_install)(requirements_file=requirements_file, package=package, retries=retries, backoff=backoff, log_func=log_func)
    if rc == 0 and fill_store(store, need, sorted(archives() - before), there=there):
        log_func("[ci_install] store=new")
        if os.environ.get("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a") as output:
                print("store=new", file=output)
    return rc


def run_install(
    requirements_file=None,
    package=DEFAULT_PACKAGE,
    skip_apt=False,
    retries=3,
    backoff=2.0,
    sleeper=time.sleep,
    runner=subprocess.run,
    log_func=print,
):
    """Execute complete CI install sequence and produce a single-line log summary."""
    t0 = time.time()
    pip_ok, pip_attempts, pip_msg = install_pillow(
        requirements_file=requirements_file,
        package=package,
        retries=retries,
        backoff_factor=backoff,
        sleeper=sleeper,
        runner=runner,
        log_func=log_func,
    )

    apt_summary = "apt skipped"
    apt_ok = True
    if not skip_apt:
        apt_ok, apt_count, apt_msg = ensure_apt_packages(
            packages=("poppler-utils", "fonts-urw-base35"),
            runner=runner,
            checker=check_dpkg_installed,
            prefer_none=True,
            retries=retries,
        )
        apt_summary = f"apt={apt_count} new" if apt_ok else f"apt failed ({apt_msg})"

    elapsed = round(time.time() - t0, 2)

    # Verify image tools readiness
    image_tools_ready = False
    try:
        import mockups
        image_tools_ready = mockups.available()
    except Exception:
        image_tools_ready = False

    success = pip_ok and (apt_ok or skip_apt)
    status_str = "SUCCESS" if success else "FAILED"
    one_line_log = (
        f"[ci_install] status={status_str} pip_attempts={pip_attempts} "
        f"{apt_summary} image_tools_ready={image_tools_ready} time={elapsed}s"
    )
    log_func(one_line_log)
    return 0 if success else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description="Chilli Gavva CI dependency installer")
    parser.add_argument(
        "-r",
        "--requirements",
        default=str(DEFAULT_REQUIREMENTS),
        help="Path to requirements file",
    )
    parser.add_argument(
        "--package",
        default=DEFAULT_PACKAGE,
        help="Fallback pip package if requirements file not found",
    )
    parser.add_argument(
        "--skip-apt",
        action="store_true",
        help="Skip apt package installations",
    )
    parser.add_argument(
        "--retries",
        type=int,
        default=3,
        help="Number of pip retries",
    )
    parser.add_argument(
        "--backoff",
        type=float,
        default=2.0,
        help="Exponential backoff factor in seconds",
    )
    parser.add_argument("--store", help="folder that is kept between runs: finished parts are only copied")
    args = parser.parse_args(argv)
    if args.store:
        return install_with_store(args.store, args.requirements, args.package, args.retries, args.backoff)

    return run_install(
        requirements_file=args.requirements,
        package=args.package,
        skip_apt=args.skip_apt,
        retries=args.retries,
        backoff=args.backoff,
    )


if __name__ == "__main__":
    sys.exit(main())

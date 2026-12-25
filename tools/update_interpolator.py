from hashlib import sha256
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory


REPO = Path(__file__).resolve().parent.parent
BUILD_ROOT = REPO / "build"
LATEST_PROFILE_DIR = Path(__file__).with_name("latest")
LATEST_PROFILE = LATEST_PROFILE_DIR / "GeneratedGameVersion.h"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_profile(profile_path):
    require(profile_path.is_file(), f"No se encontro el perfil: {profile_path}")
    data = profile_path.read_bytes()
    content = data.decode("utf-8-sig")
    release_matches = re.findall(r"(?m)^// Release version ([0-9]+(?:\.[0-9]+){2,3})\r?$", content)
    require(len(release_matches) == 1,
            "GeneratedGameVersion.h debe identificar una unica linea '// Release version <version>'.")
    game_matches = re.findall(r"(?m)^// Game version (.+?)\r?$", content)
    release_version = release_matches[0]
    game_version = game_matches[0] if len(game_matches) == 1 else release_version
    return release_version, game_version, sha256(data).hexdigest()


def compile_dll(build, profile_dir):
    subprocess.run(["cmake", "-S", str(REPO), "-B", str(build), "-G", "Visual Studio 17 2022",
                    "-A", "Win32", f"-DGAME_PROFILE_DIR={profile_dir}"], check=True)
    subprocess.run(["cmake", "--build", str(build), "--config", "Release"], check=True)
    return (build / "Release" / "dinput8.dll").read_bytes()


def build_latest(output, profile_dir, profile_path, profile_sha256):
    BUILD_ROOT.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=BUILD_ROOT, prefix="compile-") as directory:
        work = Path(directory).resolve()
        require(work.parent == BUILD_ROOT.resolve(), "Carpeta temporal fuera de build")
        dll = compile_dll(work / "cmake", profile_dir)
        require(sha256(profile_path.read_bytes()).hexdigest() == profile_sha256,
                "El perfil cambio durante la compilacion. Ejecuta el script de nuevo.")
        package = work / "package"
        release = package / "Release"
        release.mkdir(parents=True)
        (release / "dinput8.dll").write_bytes(dll)

        previous = work / "previous"
        if output.exists():
            output.rename(previous)
        try:
            package.rename(output)
        except OSError:
            if previous.exists() and not output.exists():
                previous.rename(output)
            raise
    return output / "Release" / "dinput8.dll"


def main():
    try:
        release_version, game_version, profile_sha256 = read_profile(LATEST_PROFILE)
        fixed_versions = (REPO / "game-versions.txt").read_text(encoding="utf-8-sig").split()
        require(release_version not in fixed_versions, f"{release_version} tiene un perfil fijo de CMake")
        output = BUILD_ROOT / release_version
        require(output.resolve() == BUILD_ROOT.resolve() / release_version, "Ruta de compilacion inesperada")
        print(f"Compilando Repentance+ {game_version} desde {LATEST_PROFILE}", flush=True)
        artifact = build_latest(output, LATEST_PROFILE_DIR, LATEST_PROFILE, profile_sha256)
        print(f"DLL: {artifact}")
        return 0
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

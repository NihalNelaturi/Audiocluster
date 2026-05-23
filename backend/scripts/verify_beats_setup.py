from __future__ import annotations

import importlib.util
import sys
from pathlib import Path


def yes_no(value: bool) -> str:
    return "yes" if value else "no"


def import_available(module_name: str):
    try:
        return __import__(module_name), None
    except Exception as exc:
        return None, exc


def import_beats_source(beats_py: Path, beats_dir: Path):
    sys.path.insert(0, str(beats_dir))
    try:
        spec = importlib.util.spec_from_file_location("beats_verify_module", beats_py)
        if spec is None or spec.loader is None:
            raise RuntimeError("Could not create import spec for BEATs.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module, None
    except Exception as exc:
        return None, exc
    finally:
        try:
            sys.path.remove(str(beats_dir))
        except ValueError:
            pass


def main() -> int:
    script_dir = Path(__file__).resolve().parent
    backend_dir = script_dir.parent
    beats_dir = backend_dir / "models" / "beats"
    beats_py = beats_dir / "BEATs.py"
    backbone_py = beats_dir / "backbone.py"
    modules_py = beats_dir / "modules.py"
    checkpoint = beats_dir / "BEATs_iter3_plus_AS2M_finetuned_on_AS2M_cpt2.pt"

    torch, torch_error = import_available("torch")
    torchaudio, torchaudio_error = import_available("torchaudio")

    cuda_available = bool(torch and torch.cuda.is_available())

    print("AudioCluster Studio BEATs Setup Verification")
    print("=" * 48)
    print(f"Backend dir: {backend_dir}")
    print(f"BEATs dir: {beats_dir}")
    print("")
    print("Python packages")
    print(f"torch importable: {yes_no(torch is not None)}")
    if torch_error:
        print(f"  torch error: {torch_error}")
    print(f"torchaudio importable: {yes_no(torchaudio is not None)}")
    if torchaudio_error:
        print(f"  torchaudio warning: {torchaudio_error}")
    print(f"CUDA available: {yes_no(cuda_available)}")
    print("")
    print("Files")
    print(f"BEATs.py exists: {yes_no(beats_py.exists())}")
    print(f"backbone.py exists: {yes_no(backbone_py.exists())}")
    print(f"modules.py exists: {yes_no(modules_py.exists())}")
    print(f"checkpoint exists: {yes_no(checkpoint.exists())}")

    missing_sources = [path.name for path in [beats_py, backbone_py, modules_py] if not path.exists()]
    if missing_sources:
        print("")
        print(f"Missing source files: {', '.join(missing_sources)}")
        return 1

    if torch is None:
        print("")
        print("torch is required before BEATs.py can be validated.")
        return 1

    module, import_error = import_beats_source(beats_py, beats_dir)
    if import_error:
        print("")
        print(f"BEATs.py import failed: {import_error}")
        return 1

    has_config = hasattr(module, "BEATsConfig")
    has_model = hasattr(module, "BEATs")
    print("")
    print("BEATs.py symbols")
    print(f"BEATsConfig exists: {yes_no(has_config)}")
    print(f"BEATs exists: {yes_no(has_model)}")

    if not has_config or not has_model:
        return 1

    if not checkpoint.exists():
        print("")
        print("Checkpoint missing. Source setup is ready, but real BEATs inference cannot run yet.")

    print("")
    print("Verification complete.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

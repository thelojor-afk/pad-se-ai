from pathlib import Path
import importlib.util

SKILL_DIR = Path(__file__).resolve().parent.parent / "skills"


def list_skills():
    skills = sorted(SKILL_DIR.glob("*.py"))
    return [f.stem for f in skills if f.name != "__init__.py"]


def run_skill(name, *args, **kwargs):
    path = SKILL_DIR / f"{name}.py"

    if not path.is_file():
        return f"Skill '{name}' tidak ditemukan."

    try:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        if hasattr(module, "read_screen") and not args and not kwargs:
            return module.read_screen()

        if hasattr(module, "run"):
            return module.run(*args, **kwargs)

        return "Skill belum memiliki fungsi run()."

    except Exception as error:
        return f"Kesalahan menjalankan skill: {error}"

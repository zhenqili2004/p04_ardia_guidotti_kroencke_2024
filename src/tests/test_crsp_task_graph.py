"""Exercise the real Part B file-dependency graph without WRDS or price data."""

import importlib.util
from pathlib import Path

from doit.cmd_base import ModuleTaskLoader
from doit.doit_cmd import DoitMain


def test_file_dependencies_order_cache_and_gate_monthly_report(tmp_path, monkeypatch):
    """Missing targets order the stages; changed validation reruns reporting only."""
    repo = Path(__file__).resolve().parents[2]
    monkeypatch.chdir(repo)
    spec = importlib.util.spec_from_file_location("crsp_test_dodo", repo / "dodo.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.DATA_DIR = tmp_path / "data"
    module.OUTPUT_DIR = tmp_path / "output"
    executed = []

    def instrument(name, definition):
        # Only actions are substituted. Dependencies and targets come from dodo.py.
        assert "task_dep" not in definition
        targets = [Path(p) for p in definition["targets"]]
        assert all(p.is_relative_to(tmp_path) for p in targets)

        def produce():
            assert all(Path(p).exists() for p in definition["file_dep"])
            executed.append(name)
            for target in targets:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(name + "\n")

        return {**definition, "actions": [produce]}

    pull = next(t for t in module.task_pull() if t["name"] == "crsp_daily")

    def task_pull():
        yield instrument("pull:crsp_daily", pull)

    namespace = {
        "DOIT_CONFIG": {"backend": "json", "dep_file": str(tmp_path / "doit.json")},
        "task_pull": task_pull,
    }
    for name in [
        "clean_crsp_daily",
        "crsp_coverage",
        "crsp_monthly",
        "validate_crsp_monthly",
        "crsp_monthly_report",
    ]:
        definition = getattr(module, "task_" + name)()
        wrapped = instrument(name, definition)
        namespace["task_" + name] = lambda task=wrapped: dict(task)

    def run():
        return DoitMain(ModuleTaskLoader(namespace)).run(
            ["crsp_monthly_report", "crsp_coverage"]
        )

    assert run() == 0
    assert executed == [
        "pull:crsp_daily",
        "clean_crsp_daily",
        "crsp_monthly",
        "validate_crsp_monthly",
        "crsp_monthly_report",
        "crsp_coverage",
    ]
    executed.clear()
    assert run() == 0
    assert executed == []

    validation = module.OUTPUT_DIR / "crsp_monthly/validation.json"
    validation.write_text("changed validation result\n")
    assert run() == 0
    assert executed == ["crsp_monthly_report"]

    executed.clear()
    validation.unlink()
    assert run() == 0
    assert executed == ["validate_crsp_monthly", "crsp_monthly_report"]

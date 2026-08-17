"""
Testing tool — sandboxed, allowlisted test runner.
Only runs pytest with restricted arguments.
"""
import subprocess
import logging
from pathlib import Path
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

ALLOWED_TEST_FRAMEWORKS = ["pytest", "unittest"]
MAX_RUN_TIME = 60  # seconds


def run_tests(project_path: str, test_path: Optional[str] = None) -> Dict[str, Any]:
    """
    Run tests in the project using pytest.
    Sandboxed: only pytest, time-limited, no shell injection.
    """
    base = Path(project_path).resolve()

    if test_path:
        target = (base / test_path).resolve()
        # Path traversal protection
        if not str(target).startswith(str(base)):
            return {"error": "Access denied: test path outside project"}
        if not target.exists():
            return {"error": f"Test path not found: {test_path}"}
        run_args = ["python", "-m", "pytest", str(target), "-v", "--tb=short", "--no-header"]
    else:
        run_args = ["python", "-m", "pytest", str(base), "-v", "--tb=short", "--no-header"]

    try:
        result = subprocess.run(
            run_args,
            cwd=str(base),
            capture_output=True,
            text=True,
            timeout=MAX_RUN_TIME,
        )
        return {
            "return_code": result.returncode,
            "stdout": result.stdout[:10000],
            "stderr": result.stderr[:2000],
            "passed": result.returncode == 0,
        }
    except subprocess.TimeoutExpired:
        return {"error": f"Tests timed out after {MAX_RUN_TIME} seconds"}
    except FileNotFoundError:
        return {"error": "pytest not found. Install it with: pip install pytest"}
    except Exception as e:
        logger.error(f"Test run failed: {e}")
        return {"error": str(e)}

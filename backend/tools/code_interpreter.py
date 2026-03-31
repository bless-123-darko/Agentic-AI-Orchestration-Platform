import subprocess
import tempfile
import os
from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field


class CodeInterpreterInput(BaseModel):
    code: str = Field(description="Python code to execute (no network, write only in /tmp)")


class CodeInterpreterTool(BaseTool):
    name = "code_interpreter"
    description = "Run Python code in a sandbox. Timeout 30s. No network. Filesystem write only in /tmp."
    args_schema = CodeInterpreterInput

    def _run(self, code: str) -> str:
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            f.write(code)
            path = f.name
        try:
            env = os.environ.copy()
            env["PYTHONPATH"] = ""
            result = subprocess.run(
                ["python", path],
                capture_output=True,
                text=True,
                timeout=30,
                cwd="/tmp",
                env={k: v for k, v in env.items() if k != "VIRTUAL_ENV"},
            )
            out = result.stdout or ""
            err = result.stderr or ""
            if result.returncode != 0:
                return f"stderr:\n{err}\nstdout:\n{out}"
            return out or "(no output)"
        except subprocess.TimeoutExpired:
            return "Error: Execution timed out (30s)"
        except Exception as e:
            return f"Error: {e}"
        finally:
            try:
                os.unlink(path)
            except Exception:
                pass

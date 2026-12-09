import subprocess
import sys
import time
from dataclasses import dataclass
from typing import Any

import httpx

from app.core.config import get_settings


@dataclass
class SandboxResult:
    stdout: str
    stderr: str
    exit_code: int
    runtime_ms: int
    provider: str


class SandboxProvider:
    def execute(self, language: str, code: str, stdin: str = "", timeout_seconds: int = 5) -> SandboxResult:
        raise NotImplementedError


LANGUAGE_REGISTRY: dict[str, dict[str, Any]] = {
    "python": {
        "name": "Python 3",
        "extension": ".py",
        "judge0_id": 71,
        "default_timeout_s": 5,
        "default_memory_mb": 256,
        "local_supported": True,
        "starter": "def solve():\n    print('Hello QuestArena')\n\nsolve()\n",
    },
    "javascript": {
        "name": "JavaScript (Node.js)",
        "extension": ".js",
        "judge0_id": 63,
        "default_timeout_s": 5,
        "default_memory_mb": 256,
        "local_supported": False,
        "starter": "console.log('Hello QuestArena');\n",
    },
    "typescript": {
        "name": "TypeScript",
        "extension": ".ts",
        "judge0_id": 74,
        "default_timeout_s": 5,
        "default_memory_mb": 256,
        "local_supported": False,
        "starter": "const msg: string = 'Hello QuestArena';\nconsole.log(msg);\n",
    },
    "cpp": {
        "name": "C++ 17",
        "extension": ".cpp",
        "judge0_id": 54,
        "default_timeout_s": 5,
        "default_memory_mb": 256,
        "local_supported": False,
        "starter": "#include <iostream>\nint main() { std::cout << \"Hello QuestArena\\n\"; return 0; }\n",
    },
    "java": {
        "name": "Java 17",
        "extension": ".java",
        "judge0_id": 62,
        "default_timeout_s": 8,
        "default_memory_mb": 512,
        "local_supported": False,
        "starter": "public class Main { public static void main(String[] args) { System.out.println(\"Hello QuestArena\"); } }\n",
    },
}


class MockSandboxProvider(SandboxProvider):
    """Deterministic test adapter for CI and offline verification."""

    def execute(self, language: str, code: str, stdin: str = "", timeout_seconds: int = 5) -> SandboxResult:
        return SandboxResult(stdout=stdin.strip() or "mock-ok", stderr="", exit_code=0, runtime_ms=5, provider="mock")


class LocalPythonSandboxProvider(SandboxProvider):
    """Executes Python code in a fresh isolated subprocess with strict timeout."""

    def execute(self, language: str, code: str, stdin: str = "", timeout_seconds: int = 5) -> SandboxResult:
        if language.lower() != "python":
            return SandboxResult(
                stdout="",
                stderr=f"Local sandbox supports 'python' only (got '{language}'). Configure piston or judge0 for multi-language.",
                exit_code=1,
                runtime_ms=0,
                provider="local",
            )
        start = time.perf_counter()
        try:
            proc = subprocess.run(
                [sys.executable, "-I", "-c", code],
                input=stdin,
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
            )
            elapsed = int((time.perf_counter() - start) * 1000)
            return SandboxResult(
                stdout=proc.stdout,
                stderr=proc.stderr,
                exit_code=proc.returncode,
                runtime_ms=elapsed,
                provider="local",
            )
        except subprocess.TimeoutExpired:
            elapsed = int((time.perf_counter() - start) * 1000)
            return SandboxResult(
                stdout="",
                stderr=f"Execution timed out after {timeout_seconds}s",
                exit_code=124,
                runtime_ms=elapsed,
                provider="local",
            )


class PistonSandboxProvider(SandboxProvider):
    """External Piston v2 execution adapter."""

    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip("/")

    def execute(self, language: str, code: str, stdin: str = "", timeout_seconds: int = 5) -> SandboxResult:
        start = time.perf_counter()
        with httpx.Client(timeout=timeout_seconds + 5) as client:
            resp = client.post(
                f"{self.base_url}/execute",
                json={
                    "language": language,
                    "version": "*",
                    "files": [{"content": code}],
                    "stdin": stdin,
                    "run_timeout": timeout_seconds * 1000,
                },
            )
            resp.raise_for_status()
            data = resp.json()
        run = data.get("run", {})
        elapsed = int((time.perf_counter() - start) * 1000)
        return SandboxResult(
            stdout=run.get("stdout", ""),
            stderr=run.get("stderr", ""),
            exit_code=int(run.get("code", 0)),
            runtime_ms=elapsed,
            provider="piston",
        )


class Judge0SandboxProvider(SandboxProvider):
    """External Judge0 CE execution adapter."""

    LANGUAGE_IDS = {"python": 71, "javascript": 63, "typescript": 74, "cpp": 54, "java": 62}

    def __init__(self, base_url: str, api_key: str = ""):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key

    def execute(self, language: str, code: str, stdin: str = "", timeout_seconds: int = 5) -> SandboxResult:
        lang_id = self.LANGUAGE_IDS.get(language.lower(), 71)
        headers = {"X-RapidAPI-Key": self.api_key} if self.api_key else {}
        start = time.perf_counter()
        with httpx.Client(timeout=timeout_seconds + 10) as client:
            resp = client.post(
                f"{self.base_url}/submissions?base64_encoded=false&wait=true",
                headers=headers,
                json={"language_id": lang_id, "source_code": code, "stdin": stdin},
            )
            resp.raise_for_status()
            data = resp.json()
        elapsed = int((time.perf_counter() - start) * 1000)
        status_id = data.get("status", {}).get("id", 3)
        return SandboxResult(
            stdout=data.get("stdout") or "",
            stderr=data.get("stderr") or data.get("compile_output") or "",
            exit_code=0 if status_id == 3 else 1,
            runtime_ms=elapsed,
            provider="judge0",
        )


def get_sandbox_provider(override: str | None = None) -> SandboxProvider:
    settings = get_settings()
    provider_name = (override or settings.SANDBOX_PROVIDER).lower()
    if provider_name == "mock":
        return MockSandboxProvider()
    if provider_name == "piston":
        return PistonSandboxProvider(settings.PISTON_API_URL)
    if provider_name == "judge0":
        return Judge0SandboxProvider(settings.JUDGE0_API_URL, settings.JUDGE0_API_KEY)
    return LocalPythonSandboxProvider()


def evaluate_coding_submission(config: dict[str, Any], payload: dict[str, Any]) -> tuple[float, bool, dict[str, Any]]:
    language = str(payload.get("language", "python"))
    code = str(payload.get("code", ""))
    provider = get_sandbox_provider()
    test_cases = config.get("test_cases") or []

    if not test_cases:
        res = provider.execute(language=language, code=code, stdin=str(payload.get("stdin", "")))
        passed = res.exit_code == 0
        return (100.0 if passed else 0.0), passed, {
            "provider": res.provider,
            "stdout": res.stdout,
            "stderr": res.stderr,
            "exit_code": res.exit_code,
            "runtime_ms": res.runtime_ms,
        }

    results = []
    passed_count = 0
    for idx, tc in enumerate(test_cases, start=1):
        stdin = str(tc.get("input", ""))
        expected = str(tc.get("expected_output", "")).strip()
        is_hidden = bool(tc.get("is_hidden", False))
        res = provider.execute(language=language, code=code, stdin=stdin)
        actual = res.stdout.strip()
        ok = res.exit_code == 0 and actual == expected
        if ok:
            passed_count += 1
        results.append(
            {
                "case": idx,
                "is_hidden": is_hidden,
                "passed": ok,
                "expected": "[hidden]" if is_hidden else expected,
                "actual": "[hidden]" if is_hidden else actual,
                "stderr": "" if is_hidden else res.stderr,
                "runtime_ms": res.runtime_ms,
            }
        )

    score = round((passed_count / len(test_cases)) * 100.0, 2)
    return score, passed_count == len(test_cases), {
        "provider": results[0]["runtime_ms"] is not None and provider.__class__.__name__,
        "passed_cases": passed_count,
        "total_cases": len(test_cases),
        "cases": results,
    }

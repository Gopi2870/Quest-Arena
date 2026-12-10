from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class LanguageProfile:
    language: str
    display_name: str
    judge0_id: int
    max_cpu_ms: int
    max_memory_kb: int
    file_extension: str


LANGUAGE_PROFILES: dict[str, LanguageProfile] = {
    "python": LanguageProfile("python", "Python 3.12", 71, 3000, 262144, ".py"),
    "javascript": LanguageProfile("javascript", "Node.js 20", 93, 3000, 262144, ".js"),
    "typescript": LanguageProfile("typescript", "TypeScript 5", 94, 4000, 262144, ".ts"),
    "cpp": LanguageProfile("cpp", "C++20 (GCC)", 54, 2000, 262144, ".cpp"),
    "java": LanguageProfile("java", "Java 17", 62, 4000, 524288, ".java"),
    "go": LanguageProfile("go", "Go 1.22", 60, 2500, 262144, ".go"),
    "rust": LanguageProfile("rust", "Rust 1.78", 73, 2500, 262144, ".rs"),
}

_DISALLOWED_PATTERNS: dict[str, tuple[str, ...]] = {
    "python": ("os.system(", "subprocess.Popen(", "socket.socket(", "__import__('os').system"),
    "javascript": ("child_process", "require('fs').rmSync", "process.exit("),
    "cpp": ("system(", "fork(", "execve("),
}


def list_language_profiles() -> list[dict]:
    return [asdict(profile) for profile in LANGUAGE_PROFILES.values()]


def get_language_profile(language: str) -> LanguageProfile | None:
    return LANGUAGE_PROFILES.get(language.strip().lower())


def scan_submission_safety(language: str, source_code: str) -> tuple[bool, list[str]]:
    """Pre-flight static check rejecting obvious sandbox-escape or fork-bomb patterns."""
    lang = language.strip().lower()
    patterns = _DISALLOWED_PATTERNS.get(lang, ())
    hits = [pat for pat in patterns if pat in source_code]
    return (len(hits) == 0), hits

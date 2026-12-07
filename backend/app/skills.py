import re
from collections.abc import Iterable

COMMON_TECH_SKILLS = (
    "AWS",
    "Azure",
    "C#",
    "C++",
    "CSS",
    "Docker",
    "FastAPI",
    "Flask",
    "Git",
    "HTML",
    "Java",
    "JavaScript",
    "Kubernetes",
    "Linux",
    "MongoDB",
    "MySQL",
    "Node.js",
    "NumPy",
    "Pandas",
    "PostgreSQL",
    "Python",
    "PyTorch",
    "React",
    "Redis",
    "REST",
    "Ruby",
    "Rust",
    "SQL",
    "scikit-learn",
    "Spring",
    "TensorFlow",
    "TypeScript",
)


def extract_skills(
    title: str | None,
    description: str | None,
    known_skills: Iterable[str],
    provided_skills: Iterable[str] = (),
) -> list[str]:
    """Find known or common skills in text and merge source-provided skills."""
    text = f"{title or ''}\n{description or ''}"
    candidates = {
        skill.strip()
        for skill in (*known_skills, *COMMON_TECH_SKILLS, *provided_skills)
        if skill and skill.strip()
    }
    found: dict[str, str] = {}

    for skill in candidates:
        pattern = rf"(?<![A-Za-z0-9]){re.escape(skill)}(?![A-Za-z0-9])"
        if re.search(pattern, text, flags=re.IGNORECASE):
            found.setdefault(skill.casefold(), skill)

    for skill in provided_skills:
        name = skill.strip()
        if name:
            found.setdefault(name.casefold(), name)

    return sorted(found.values(), key=str.casefold)

from pathlib import Path

PROMPT_DIR = "resources/prompts"

def load_prompt(file_name: str) -> str:
    return Path(PROMPT_DIR, file_name).read_text(encoding="utf-8")
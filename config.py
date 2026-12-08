import os
import tomllib
from pathlib import Path

ENVIRONMENT = os.environ["FERNLOGIC_ENV"]
settings = tomllib.loads(Path(f"config/{ENVIRONMENT}.toml").read_text())
SYSTEM = Path(f"prompts/{settings['prompt']}.md").read_text()

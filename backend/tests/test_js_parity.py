"""The page scores text in JavaScript and the API scores it in Python. They must agree."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from app import metrics

MODULE = Path(__file__).parents[2] / "frontend" / "src" / "metrics.js"
TEXTS = [
    "", "ok", "no way I can finish this today, my plate is FULL",
    "Let's circle back and leverage our synergies going forward.",
    "one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen synergy",
    "The low-hanging fruit is a quick win! Per my last email, we need alignment. EOD?",
    "Supercalifragilistic obfuscation necessitates comprehensive elucidation.",
    "it's \u2019curly\u2019 and caf\u00e9 123 'quoted'", "Mr. Lee said 3.5 million... really?!  Yes.",
]


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node")
def test_javascript_and_python_agree():
    script = (f"import {{ scoreText, BUZZWORDS }} from {json.dumps(MODULE.as_uri())};"
              "const t = JSON.parse(process.argv[1]);"
              "console.log(JSON.stringify({ words: BUZZWORDS, scores: t.map(scoreText) }));")
    out = subprocess.run(["node", "--input-type=module", "-e", script, json.dumps(TEXTS)],
                         capture_output=True, text=True, check=True)
    js = json.loads(out.stdout)
    assert set(js["words"]) == metrics.BUZZWORDS
    assert js["scores"] == [metrics.score_text(t) for t in TEXTS]

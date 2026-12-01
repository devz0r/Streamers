"""The forecast grader refuses to grade without kickoff times."""

import subprocess
import sys
from pathlib import Path


def test_the_grader_fails_loudly_without_the_schedule(tmp_path):
    root = Path(__file__).resolve().parents[1]
    code = ("import sys; sys.path.insert(0, 'scripts'); sys.argv = ['g', '--profile', 'espn']\n"
            "from streamer.roster import odds_log\n"
            "odds_log.first_kickoffs = lambda cfg, season: {}\n"
            "import grade_forecasts; raise SystemExit(grade_forecasts.main())")
    r = subprocess.run([sys.executable, "-c", code], cwd=root, capture_output=True, text=True, timeout=120)
    assert r.returncode == 1 and "no schedule" in r.stdout

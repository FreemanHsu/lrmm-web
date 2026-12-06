"""Expose immutable historical reports for the existing in-page evidence links."""
from pathlib import Path
import shutil
ROOT=Path(__file__).resolve().parents[1]
def stage():
    (ROOT/'web').mkdir(exist_ok=True)
    for source in (ROOT/'docs/evidence').iterdir():
        if source.suffix in ('.json','.png'):
            target=ROOT/'web'/source.name
            if not target.exists():shutil.copy2(source,target)
if __name__=='__main__':stage()

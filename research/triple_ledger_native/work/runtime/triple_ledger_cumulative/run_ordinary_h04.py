"""Compatible entry point for the cumulative H04–H06 ordinary driver."""
from pathlib import Path
p=Path(__file__).resolve().with_name('run_ordinary_h04_h05_h06.py');exec(compile(p.read_text(),str(p),'exec'))

from datetime import date
from calendar import monthrange
import re

birthday = date(2006, 11, 14)
today = date.today()

years = today.year - birthday.year
months = today.month - birthday.month
days = today.day - birthday.day

if days < 0:
    prev_month = today.month - 1 if today.month > 1 else 12
    prev_year = today.year if today.month > 1 else today.year - 1
    days += monthrange(prev_year, prev_month)[1]
    months -= 1

if months < 0:
    years -= 1
    months += 12

# the uptime tiles hold six <use href="#dN"> digits: yy mm dd
for path in ("poster/uptime.svg", "poster/uptime-m.svg"):
    with open(path) as f:
        svg = f.read()
    digits = iter(f"{years:02}{months:02}{days:02}")
    svg, n = re.subn(r'<use href="#d\d"', lambda _: f'<use href="#d{next(digits)}"', svg)
    assert n == 6, f"{path}: expected 6 digits, found {n}"
    with open(path, "w") as f:
        f.write(svg)

print(f"new uptime: {years} years, {months} months, {days} days")

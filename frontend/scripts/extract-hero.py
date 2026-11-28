import re
import pathlib

html = pathlib.Path(r"C:\Users\shubh\100 DAYS CODE\hemoshield\design\pack1\code.html").read_text(encoding="utf-8")
m = re.search(r"<script type=\"module\">\s*(.*?)\s*</script>", html, re.DOTALL)
if not m:
    raise SystemExit("script block not found")
js = m.group(1)
out = pathlib.Path(__file__).resolve().parent.parent / "src" / "landing" / "botanicalHero.raw.js"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(js, encoding="utf-8")
print(f"wrote {len(js.splitlines())} lines to {out}")
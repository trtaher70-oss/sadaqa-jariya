"""Writing the khatma opening lines (data/khatma_hooks.json) in batches.

  hooks_batch.py show [N]        the next N passages (default 100) that have no line yet, with their al-Muyassar tafsir
  hooks_batch.py add FILE.json   merge {"su:n": "line", ...} into data/khatma_hooks.json (keys must be passage starts)
  hooks_batch.py status          how many passages of the running khatma have a line
Passages are simulated from the current state exactly as engine/build.py's next_khatma will cut them.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engine"))
import build as B  # noqa: E402

HOOKS = ROOT / "data" / "khatma_hooks.json"


def passages():
    st = json.loads((ROOT / "state" / "state.json").read_text(encoding="utf-8"))
    k = dict(st["streams"]["khatma"])
    first = k.get("khatma", 1)
    out = []
    while len(out) < 5000:
        try:
            rk, su, ay = B.next_khatma(k)
        except RuntimeError:
            break
        out.append((su, ay[0], ay[-1]))
        if k.get("khatma", 1) != first:
            break
    return out


def load():
    return json.loads(HOOKS.read_text(encoding="utf-8"))


def has(h, su, a, b):
    return any(f"{su}:{n}" in h for n in range(a, b + 1))


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    h, ps = load(), passages()
    if cmd == "show":
        n = int(sys.argv[2]) if len(sys.argv) > 2 else 100
        taf = json.loads((ROOT / "data" / "tafsir_muyassar.json").read_text(encoding="utf-8"))
        todo = [p for p in ps if not has(h, *p)][:n]
        for su, a, b in todo:
            txt = " ".join(taf.get(f"{su}:{x}", "") for x in range(a, b + 1)).strip() or "(تفسيرها مدمج مع الآية السابقة)"
            print(f"{su}:{a}-{b} [{B.SURAS[su - 1]}] {txt[:int(__import__("os").environ.get("CH", 240))]}")
    elif cmd == "add":
        new = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
        starts = {f"{su}:{a}" for su, a, b in ps}
        bad = [k for k in new if k not in starts]
        if bad:
            sys.exit(f"not passage starts: {bad}")
        long_ = {k: v for k, v in new.items() if len(v) > 60}
        if long_:
            sys.exit(f"too long (>60): {long_}")
        h.update(new)
        HOOKS.write_text(json.dumps(h, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        print(f"added {len(new)}")
    done = sum(1 for p in ps if has(load(), *p))
    print(f"lines: {done}/{len(ps)} passages ({len(ps) - done} left)")


if __name__ == "__main__":
    main()

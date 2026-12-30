"""Публикует правку сайта: сам сравнивает data.js с прошлой версией, пишет журнал, коммитит, ставит метку и пушит.

python3 publish.py "Заголовок" [--note "add|edit|del|fix: текст"]... [--dry-run]
У новых находок ставьте d:"now", время подставится само.
"""
import argparse, json, re, subprocess, sys
from datetime import datetime
from pathlib import Path

R = Path(__file__).resolve().parent
REPO = "https://github.com/valentinetur/rulev-genealogy"
FILES = ["index.html", "data.js", "changes.js", "README.md", "build_readme.py", "publish.py", ".gitignore", ".nojekyll"]
FIELDS = {"name": "имя", "life": "годы", "place": "место", "status": "основание", "facts": "сведения", "next": "что искать",
          "src": "источники", "parents": "родители", "x": "текст", "w": "текст", "s": "источники", "k": "вид", "b": "ветвь",
          "t": "название", "u": "ссылка", "n": "примечание"}
WORDS = {"hypothesis": "гипотеза", "single-source": "один источник", "found": "найдено", "ruled": "опровергнуто", "lead": "зацепка"}


def git(*a):
    return subprocess.run(["git", *a], cwd=R, capture_output=True, text=True, check=True).stdout


def load(text):
    if not text:
        return {"people": {}, "finds": [], "candidates": [], "sources": {}, "books": [], "branches": {}}
    js = "global.window={};eval(require('fs').readFileSync(0,'utf8'));console.log(JSON.stringify(window.TREE_DATA))"
    return json.loads(subprocess.run(["node", "-e", js], input=text, capture_output=True, text=True, check=True).stdout)


def diff(old, new):
    out = []

    def show(field, v, d):
        if v in (None, "", []):
            return "пусто"
        if field in ("src", "s"):
            return "; ".join(d["sources"][k]["t"] for k in v)
        if field == "parents":
            return ", ".join("неизвестно" if not k else "данные скрыты" if d["people"][k].get("hidden") else d["people"][k]["name"] for k in v)
        if field == "b":
            return d["branches"].get(v, v)
        if isinstance(v, list):
            return " ".join(v)
        return WORDS.get(v, v)

    def links(item, d, keys):
        return [[d["sources"][k]["t"], d["sources"][k]["u"]] for k in item.get(keys, []) if d["sources"][k].get("u")]

    def compare(kind, a, b, title, keys, fields):
        for k in [*b, *(k for k in a if k not in b)]:
            x, y = a.get(k), b.get(k)
            if (x or {}).get("hidden") or (y or {}).get("hidden"):
                if x != y and x is not None:  # Без имени: запись о живом или о человеке с неизвестным статусом.
                    out.append({"op": "edit", "t": "Скрытая карточка: данные не публикуются"})
                continue
            if x is None or y is None:
                it, d = (y, new) if x is None else (x, old)
                e = {"op": "add" if x is None else "del", "t": f"{kind}: {it[title]}"}
                l = [[it["t"], it["u"]]] if keys is None and it.get("u") else links(it, d, keys) if keys else []
                if l: e["l"] = l
                out.append(e)
                continue
            ch = [[FIELDS[f], show(f, x.get(f), old), show(f, y.get(f), new)] for f in fields if x.get(f) != y.get(f)]
            if ch:
                e = {"op": "edit", "t": f"{kind}: {y[title]}", "c": ch}
                l = [[y["t"], y["u"]]] if keys is None and y.get("u") else links(y, new, keys) if keys else []
                if l: e["l"] = l
                out.append(e)

    compare("Человек в древе", old["people"], new["people"], "name", "src", ["name", "life", "place", "status", "parents", "facts", "next", "src"])
    compare("Находка", {f["t"]: f for f in old["finds"]}, {f["t"]: f for f in new["finds"]}, "t", "s", ["k", "b", "x", "s"])
    compare("Возможный родственник", {c["n"]: c for c in old["candidates"]}, {c["n"]: c for c in new["candidates"]}, "n", "s", ["w", "s"])
    compare("Источник", old["sources"], new["sources"], "t", None, ["t", "u", "n"])
    a, b = ({str(x[0]): x for x in d["books"]} for d in (old, new))
    for op, ks in (("add", [k for k in b if k not in a]), ("del", [k for k in a if k not in b]), ("edit", [k for k in b if k in a and a[k] != b[k]])):
        if ks:
            out.append({"op": op, "t": f"Книги прихода Мензы ({len(ks)}): " + ", ".join(ks)})
    return out


def read_log():
    p = R / "changes.js"
    return json.loads(p.read_text(encoding="utf-8").split("=", 1)[1].rstrip().rstrip(";")) if p.exists() else []


def write_log(log):
    body = ",\n".join(json.dumps(e, ensure_ascii=False) for e in log)
    (R / "changes.js").write_text("// Создаёт publish.py, вручную не править.\nwindow.TREE_CHANGES=[\n" + body + "\n];\n", encoding="utf-8")


def note(s):
    op, _, t = s.partition(":")
    if op not in ("add", "edit", "del", "fix") or not t.strip():
        sys.exit(f"Неверная заметка: {s}")
    return {"op": op, "t": t.strip()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("title"); ap.add_argument("--note", action="append", default=[]); ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    extra = [l[3:] for l in git("status", "--porcelain").splitlines() if l[3:] not in FILES]
    if extra:
        sys.exit(f"Посторонние файлы, публикация остановлена: {extra}")
    items = diff(load(git("show", "HEAD:data.js")), load((R / "data.js").read_text(encoding="utf-8"))) + [note(n) for n in a.note]
    if not items:
        sys.exit("Изменений нет")
    if a.dry_run:
        return print(json.dumps(items, ensure_ascii=False, indent=1))
    log = read_log(); now = datetime.now().astimezone().isoformat(timespec="minutes"); v = log[0]["v"] + 1
    s = (R / "data.js").read_text(encoding="utf-8").replace('d:"now"', f'd:"{now}"')
    s, n = re.subn(r'updated: "[^"]*"', f'updated: "{now}"', s)
    assert n == 1
    (R / "data.js").write_text(s, encoding="utf-8")
    write_log([{"v": v, "at": now, "t": a.title, "url": f"{REPO}/compare/v{v-1}...v{v}", "items": items}, *log])
    subprocess.run([sys.executable, "build_readme.py"], cwd=R, check=True)
    git("add", "--", *FILES)
    git("commit", "-m", f"{a.title}\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>")
    git("tag", f"v{v}")
    git("push", "--atomic", "origin", "main", f"v{v}")
    print(f"Опубликовано: v{v}, {now}, пунктов в журнале: {len(items)}")


if __name__ == "__main__":
    main()

"""Собирает README.md из data.js и проверяет, что в публичных файлах нет закрытых данных."""
import json,re,subprocess,sys
from pathlib import Path
R=Path(__file__).parent
js="global.window={};require('./data.js');console.log(JSON.stringify(window.TREE_DATA))"
D=json.loads(subprocess.run(["node","-e",js],cwd=R,capture_output=True,text=True,check=True).stdout)
for i,p in D["people"].items():
    if p.get("hidden") and set(p)-{"hidden","branch","parents"}: sys.exit(f"Лишние поля у скрытой записи {i}")
S=D["sources"]
def L(ks): return "; ".join(f"[{S[k]['t']}]({S[k]['u']})" if S[k].get("u") else S[k]["t"] for k in ks)
def T(s): return s[:10]+" "+s[11:16]+(" UTC"+s[-6:] if len(s)>10 else "")
K={"found":"Найдено","ruled":"Опровергнуто","lead":"Зацепка"}
o=["# Род Рулёвых","","Интерактивное древо: https://valentinetur.github.io/rulev-genealogy/","",f"Обновлено {T(D['updated'])}. Только умершие люди и открытые источники.","","## Находки",""]
for f in D["finds"]: o+=[f"### {f['t']}","",f"{K[f['k']]}, {T(f['d'])}, {D['branches'][f['b']]}. {f['x']}","",f"Источники: {L(f['s'])}",""]
o+=["## Люди","","| Имя | Годы | Основание | Источники |","|---|---|---|---|"]
for p in D["people"].values():
    if not p.get("hidden"): o.append(f"| {p['name']} | {p['life']} | {'гипотеза' if p['status']=='hypothesis' else 'один источник'} | {L(p['src'])} |")
OP={"add":"Добавлено","edit":"Изменено","del":"Удалено","fix":"Исправлено"}
o+=["","## Журнал изменений",""]
for e in json.loads((R/"changes.js").read_text(encoding="utf-8").split("=",1)[1].rstrip().rstrip(";")):
    o+=["<details>",f"<summary>{T(e['at'])}. {e['t']}</summary>","",f"[Все правки в файлах]({e['url']})",""]
    for i in e["items"]:
        o.append(f"- **{OP[i['op']]}.** {i['t']}"+("" if not i.get("l") else " ("+"; ".join(f"[{t}]({u})" for t,u in i["l"])+")"))
        for f,x,y in i.get("c",[]): o+=[f"  - {f}. Было: {x}",f"  - {f}. Стало: {y}"]
    o+=["","</details>",""]
(R/"README.md").write_text("\n".join(o)+"\n",encoding="utf-8")

# Версия data.js в index.html, чтобы браузер не показывал старые данные из кэша.
import hashlib, pathlib, re
_root = pathlib.Path(__file__).resolve().parent
_page = _root / "index.html"
_html = _page.read_text(encoding="utf-8")
for _f in ("data.js", "changes.js"):
    _v = hashlib.sha256((_root / _f).read_bytes()).hexdigest()[:10]
    _html, _n = re.subn(rf'src="{re.escape(_f)}(\?v=\w+)?"', f'src="{_f}?v={_v}"', _html)
    assert _n == 1, f"В index.html не найден {_f}"
_page.write_text(_html, encoding="utf-8")

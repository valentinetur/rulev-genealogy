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
K={"found":"Найдено","ruled":"Опровергнуто","lead":"Зацепка"}
o=["# Род Рулёвых","","Интерактивное древо: https://valentinetur.github.io/rulev-genealogy/","",f"Обновлено {D['updated']}. Только умершие люди и открытые источники.","","## Находки",""]
for f in D["finds"]: o+=[f"### {f['t']}","",f"{K[f['k']]}, {f['d']}, {D['branches'][f['b']]}. {f['x']}","",f"Источники: {L(f['s'])}",""]
o+=["## Люди","","| Имя | Годы | Основание | Источники |","|---|---|---|---|"]
for p in D["people"].values():
    if not p.get("hidden"): o.append(f"| {p['name']} | {p['life']} | {'гипотеза' if p['status']=='hypothesis' else 'один источник'} | {L(p['src'])} |")
(R/"README.md").write_text("\n".join(o)+"\n",encoding="utf-8")

# Версия data.js в index.html, чтобы браузер не показывал старые данные из кэша.
import hashlib, pathlib, re
_root = pathlib.Path(__file__).resolve().parent
_v = hashlib.sha256((_root / "data.js").read_bytes()).hexdigest()[:10]
_page = _root / "index.html"
_html, _n = re.subn(r'src="data\.js(\?v=\w+)?"', f'src="data.js?v={_v}"', _page.read_text(encoding="utf-8"))
assert _n == 1, "В index.html не найден data.js"
_page.write_text(_html, encoding="utf-8")

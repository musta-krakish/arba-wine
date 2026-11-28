"""Раздел сайта «Оборудование: марки, модели, фото».

Источник данных — лист «Ведомость» в 03_Ведомость_электроприемников.xlsx (марки, модели, Pн, количество,
объекты генплана). Фото — scripts/data/photos.json: {id: {"img": URL, "page": URL}}; скачанные и
уменьшенные копии лежат в site/img/eq/<id>.jpg (шаг fetch — `python build_site_eq.py fetch`).

Запуск: python build_site_eq.py [fetch]  → вставляет HTML между <!-- EQ:START --> и <!-- EQ:END --> в site/index.html
"""
import html
import json
import subprocess
import sys
import urllib.parse
from collections import OrderedDict
from pathlib import Path

import openpyxl

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SITE = ROOT.parent / "site"
IMG_DIR = SITE / "img" / "eq"
PHOTOS = HERE / "data" / "photos.json"
XLSX = ROOT / "03_Ведомость_электроприемников.xlsx"

# Модель (начало строки «Модель» в 03) → id фото. Привязка по модели, а не по № ЭП: номера сдвигаются при правках ведомости.
PHOTO_BY_MODEL = [
    ("TOP 5", "A1"), ("EVP1", "A2"), ("XPlus", "C17"), ("XPro", "A3"), ("Tramoggia", "A4"), ("TVC 3", "A5"), ("HDS 8/18", "C16"),
    ("Bacchus", "A6"), ("CIP Manual", "A7"), ("EKW 1500", "A8"), ("SM 10 T", "A9"), ("PN 30", "A10"), ("T60", "A11"), ("CPG", "A12"),
    ("OV 4D", "C14"), ("GDA 4350", "A13"), ("EV220B", "A14"), ("DN33", "A15"), ("LOBEV", "A16"), ("FRM", "A17"), ("FRC", "A18"),
    ("SP100", "A19"), ("РИП-12", "C15"), ("Super DEE", "A20"), ("Tartarcheck", "A21"), ("58/350", "B1"), ("ДЭ-4", "B2"),
    ("FTXM35R", "B3"), ("OKCE", "B4"), ("1306 Y", "B5"), ("6012W", "B6"), ("1580", "B7"), ("SK10", "B8"), ("Rotoplat", "B9"),
    ("SHARP 20", "B10"), ("IND570", "B11"), ("1000 Lux", "B13"), ("Скат", "B14"), ("HAEevo", "B15"), ("TAEevo", "B16"),
    ("CR 15-3", "B18"), ("KD100", "B17"), ("SP 7", "B19"), ("Hydro Multi-E", "B20"), ("CR 3-10", "B18"), ("C10000", "C2"),
    ("Mavic 3", "C3"), ("ION-PRO", "C4"), ("Победа", "C5"), ("Арклайн", "C6"), ("CR 95-2", "B18"), ("NetaJet", "C7"),
    ("NMC-PRO", "C8"), ("Azud Helix", "C9"), ("S-390", "C10"), ("TEROS", "C11"), ("Vantage", "C12"), ("WisGate", "C13"),
]
# Объединение строк ведомости в одну карточку: ключ — начало модели
MERGE = ("T60", "1000 Lux", "FTXM35R", "S-390")


def photo_of(model):
    for pref, pid in PHOTO_BY_MODEL:
        if str(model).startswith(pref):
            return pid
    return None


def group_of(maker, model):
    for pref in MERGE:
        if str(model).startswith(pref):
            return (str(maker).split(" ")[0], pref)
    return (maker, model)


# Карточки вне листа «Ведомость»: пожарные насосы (лист «Резерв_пожарные»), сама ДГУ (источник, не ЭП), дрон; after — начало модели
EXTRA = [
    dict(after="CR 3-10", ids=["Резерв"], obj="16", name="Насос пожаротушения ВПВ (1 раб. + 1 рез.)",
         maker="Grundfos", model="CR 45-2 A-F-A-E-HQQE (96122799)", p="7,5", qty="2", photo="B21",
         doc="https://www.solarics.de/cdn/shop/files/96122799_CR_452_AFAEHQQE.pdf"),
    dict(after="KD100", ids=["—"], obj="15", name="Дизель-генератор — резервный источник I и II категорий (не ЭП)",
         maker="Kohler SDMO", model="J88 (80/88 кВА, 400 В)", p="—", qty="1", photo="B17",
         doc="https://techcomm.rehlko.com/techcomm/pdf/g5642.pdf"),
    dict(after="C10000", ids=["—"], obj="20", name="Агродрон — заряжается от C10000 (сам дрон не ЭП)",
         maker="DJI", model="Agras T50", p="—", qty="1", photo="C1", doc="https://ag.dji.com/t50/specs"),
]
NO_BRAND = ("НЕИЗВЕСТНО", "не выбран", "требует уточнения", "—", "", None)


def fmt(x, nd=2):
    if x is None or x == "":
        return "—"
    if isinstance(x, (int, float)):
        s = f"{x:.{nd}f}".rstrip("0").rstrip(".")
        return s.replace(".", ",")
    return str(x)


def load_rows():
    wb = openpyxl.load_workbook(XLSX, data_only=True)
    ws = wb["Ведомость"]
    hdr, rows = None, []
    for r in ws.iter_rows(values_only=True):
        if hdr is None:
            if r and any(isinstance(c, str) and "Производ" in c for c in r):
                hdr = list(r)
            continue
        if isinstance(r[0], int):
            d = dict(zip(hdr, r))
            rows.append(d)
    return rows


def esc(s):
    return html.escape(str(s), quote=True)


def domain(url):
    try:
        return urllib.parse.urlparse(url).netloc.replace("www.", "")
    except Exception:
        return ""


def fetch(photos):
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    tmp = HERE / "__photo_tmp"
    tmp.mkdir(exist_ok=True)
    for pid, ph in photos.items():
        out = IMG_DIR / f"{pid}.jpg"
        if out.exists() or not ph.get("img"):
            continue
        raw = tmp / f"{pid}.bin"
        jar = tmp / "jar.txt"
        r = subprocess.run(["curl", "-sL", "-m", "40", "-c", str(jar), "-b", str(jar), "-A",
                            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36",
                            "-e", ph.get("page") or "", "-o", str(raw), "-w", "%{http_code} %{content_type}", ph["img"]],
                           capture_output=True, text=True)
        print(pid, r.stdout)
        if not r.stdout.startswith("200") or "image" not in r.stdout:
            continue
        # sips: конвертация в JPEG (webp поддерживается в macOS 11+), ширина ≤ 640 px, белый фон для PNG с альфой
        subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "82", "-Z", "640",
                        str(raw), "--out", str(out)], capture_output=True)
        if not out.exists():
            print("  convert failed", pid)
    for f in tmp.iterdir():
        f.unlink()
    tmp.rmdir()


def build(photos):
    rows = load_rows()
    by_no = {r["№ ЭП"]: r for r in rows}
    # карточки
    cards = OrderedDict()
    for r in rows:
        no = r["№ ЭП"]
        maker, model = r["Производитель"], r["Модель"]
        key = group_of(maker, model)
        has_brand = maker not in NO_BRAND and not str(maker).startswith(("требует", "НЕИЗВ", "не выбран"))
        if not has_brand:
            continue
        c = cards.setdefault(key, dict(ids=[], objs=[], name=r["Наименование"], maker=maker, model=model,
                                       p=fmt(r["Pн ед., кВт"], 3), qty=0, photo=photo_of(model), first_model=str(model),
                                       doc=(r.get("Ссылка на паспорт / каталог") or "").split(" ; ")[0]))
        c["ids"].append(str(no))
        ob = str(r["№ объекта"])
        if ob not in c["objs"]:
            c["objs"].append(ob)
        c["qty"] += r["Кол-во всего"] or 0
    ordered = []
    for key, c in cards.items():
        ordered.append(dict(c, obj=", ".join(c["objs"]), qty=fmt(c["qty"])))
        for e in EXTRA:
            if c["first_model"].startswith(e["after"]):
                ordered.append(e)

    def card_html(c):
        ph = photos.get(c["photo"] or "", {})
        img_file = IMG_DIR / f"{c['photo']}.jpg"
        if c["photo"] and img_file.exists():
            src = f"img/eq/{c['photo']}.jpg"
            pic = f'<img src="{src}" alt="{esc(c["maker"])} {esc(c["model"])}" loading="lazy">'
            if ph.get("note"):
                pic += f'<p class="eq-pnote">{esc(ph["note"])}</p>'
            cred = f'<a href="{esc(ph.get("page") or ph.get("img"))}" target="_blank" rel="noopener">фото: {esc(domain(ph.get("page") or ph.get("img")))}</a>'
        else:
            pic = '<div class="eq-nophoto">фото не найдено</div>'
            cred = ""
        doc = f'<a href="{esc(c["doc"])}" target="_blank" rel="noopener">паспорт</a>' if c.get("doc") else ""
        links = " · ".join(x for x in (doc, cred) if x)
        obj = c["obj"]
        obj_lab = f"объект № {obj}" if obj[0].isdigit() and obj != "1–20" else ("все объекты" if obj == "1–20" else ("виноградник" if obj == "Поле" else "территория"))
        return (f'<article class="eq-card">{pic}<div class="eq-body">'
                f'<p class="eq-tag">ЭП № {esc(", ".join(c["ids"]))} · {esc(obj_lab)}</p>'
                f'<h3>{esc(c["maker"])} <span>{esc(c["model"])}</span></h3>'
                f'<p class="eq-name">{esc(c["name"])}</p>'
                f'<p class="eq-meta">Pн {esc(c["p"])} кВт × {esc(c["qty"])} шт.</p>'
                f'<p class="eq-links">{links}</p></div></article>')

    plant = [c for c in ordered if c["obj"] != "Поле"]
    field = [c for c in ordered if c["obj"] == "Поле"]
    n_brand = sum(1 for r in rows if r["Производитель"] not in NO_BRAND
                  and not str(r["Производитель"]).startswith(("требует", "НЕИЗВ", "не выбран")))
    n_photo = sum(1 for c in ordered if c["photo"] and (IMG_DIR / f"{c['photo']}.jpg").exists())

    # полная таблица
    trs = []
    cur_obj = None
    for r in rows:
        ob = str(r["№ объекта"])
        if ob != cur_obj:
            cur_obj = ob
            trs.append(f'<tr class="grp"><td colspan="7">{esc(ob)} — {esc(r["Объект генплана"])}</td></tr>')
        maker, model = r["Производитель"], r["Модель"]
        nob = maker in NO_BRAND or str(maker).startswith(("требует", "НЕИЗВ", "не выбран"))
        mk = f'<span class="badge unk">нет марки</span> <small>{esc(maker or "")}</small>' if nob else esc(maker)
        trs.append(f'<tr><td>{r["№ ЭП"]}</td><td>{esc(r["Наименование"])}</td><td>{mk}</td>'
                   f'<td>{esc(model if model not in (None, "—") else "—")}</td><td>{fmt(r["Pн ед., кВт"], 3)}</td>'
                   f'<td>{fmt(r["Кол-во всего"])} / {fmt(r["рабочих"])}</td><td>{fmt(r["Pн ед., кВт"] * r["рабочих"] if isinstance(r["Pн ед., кВт"], (int, float)) else None, 2)}</td></tr>')

    out = f"""<!-- EQ:START -->
<section id="equipment">
  <h2>Оборудование: марки, модели, фото</h2>
  <p>Марка и модель указаны у {n_brand} ЭП из {len(rows)}. Карточки ниже — по одной на модель, в порядке объектов генплана; данные — лист «Ведомость» файла 03. Фото взяты со страниц производителей или их дилеров (ссылка под каждым фото) и показывают модель или её серию, а не оборудование конкретного завода. Фото найдено для {n_photo} карточек.</p>
  <h3>Завод (объекты № 1–20)</h3>
  <div class="eq-grid">
    {''.join(card_html(c) for c in plant)}
  </div>
  <h3>Виноградник: орошение и автоматика (вне площадки)</h3>
  <div class="eq-grid">
    {''.join(card_html(c) for c in field)}
  </div>
  <details class="eq-all">
    <summary>Все {len(rows)} электроприёмников с марками и моделями</summary>
    <div class="table"><table>
      <thead><tr><th>№ ЭП</th><th>Наименование</th><th>Производитель</th><th>Модель</th><th>Pн ед., кВт</th><th>Кол-во всего / раб.</th><th>Pуст = Pн × раб., кВт</th></tr></thead>
      <tbody>{''.join(trs)}</tbody>
    </table></div>
  </details>
  <p class="muted">Без марки: шнек выжимки (по компоновке пресса), термоголовка капсулятора, конвейеры, приборы учёта алкоголя, очистные, серверная и SCADA, лабораторный набор, видеонаблюдение, LoRaWAN-узлы и автоматика насосной орошения. Их мощности — оценки, статус в ведомости указан.</p>
</section>
<!-- EQ:END -->"""
    idx = SITE / "index.html"
    s = idx.read_text(encoding="utf-8")
    if "<!-- EQ:START -->" in s:
        a = s.index("<!-- EQ:START -->")
        b = s.index("<!-- EQ:END -->") + len("<!-- EQ:END -->")
        s = s[:a] + out + s[b:]
    else:
        anchor = '<section id="shifts">'
        s = s.replace(anchor, out + "\n\n" + anchor, 1)
    idx.write_text(s, encoding="utf-8")
    print(f"cards {len(ordered)}, with photo {n_photo}, brands {n_brand}/{len(rows)}")


if __name__ == "__main__":
    photos = json.load(open(PHOTOS, encoding="utf-8")) if PHOTOS.exists() else {}
    if "fetch" in sys.argv:
        fetch(photos)
    build(photos)

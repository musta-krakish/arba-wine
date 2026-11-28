"""Листы книги 14 «ЭП_03» и «РТМ_табл» (аудит 29.11.2026).

Раньше итоги 03 переносились в лист «Нагрузки» числами (синие ячейки). Теперь в книгу 14 копируются исходные данные
каждого ЭП из 03 (Pн, n, Ки, cosφ, участие в режимах, категория — это исходные данные, источник: строка 03) и таблицы Кр РТМ,
а все суммы и расчётные нагрузки считаются формулами в самой книге 14.
"""
import re
from pathlib import Path

from openpyxl.styles import Font

from xlstyle import INPUT_FILL, thin

ROOT = Path(__file__).resolve().parent.parent
FIRST = 6  # первая строка данных ЭП


def load03_ledger():
    """Вернуть строки ведомости 03 (значения пересчитаны библиотекой formulas) и таблицы РТМ."""
    import formulas
    import openpyxl
    p = str(ROOT / "03_Ведомость_электроприемников.xlsx")
    wb = openpyxl.load_workbook(p)
    sol = formulas.ExcelModel().loads(p).finish().calculate()
    vals = {}
    for k, v in sol.items():
        m = re.match(r"'\[(.+)\](.+)'!([A-Z]+\d+)$", k)
        if not m or m.group(2).upper() != "ВЕДОМОСТЬ":
            continue
        try:
            val = v.value[0][0]
        except Exception:
            val = v
        vals[m.group(3)] = val.item() if hasattr(val, "item") else val
    ws = wb["Ведомость"]

    def g(c, r):
        v = ws[f"{c}{r}"].value
        if isinstance(v, str) and v.startswith("="):
            v = vals.get(f"{c}{r}")
        return v

    rows = []
    for r in range(5, ws.max_row + 1):
        no = ws[f"A{r}"].value
        if not isinstance(no, (int, float)):
            continue
        pn = g("J", r)
        model = str(g("I", r) or "")
        obj = str(g("B", r))
        role = ""
        if obj == "Поле":
            role = "насосы" if model.startswith("CR 95") else ("фертигация" if model.startswith("NetaJet") else "с.н.")
        rows.append(dict(row=r, no=int(no), obj=obj, name=g("E", r), model=model, pn=float(pn) if isinstance(pn, (int, float)) else 0.0,
                         n=float(g("M", r) or 0), ki=float(g("Z", r) or 0), cos=float(g("AA", r) or 1), IX=int(g("AF", r) or 0),
                         VII=int(g("AG", r) or 0), I=int(g("AH", r) or 0), pw=int(g("AI", r) or 0), cat=int(g("AK", r) or 3),
                         stat=g("AM", r), role=role))
    rt = wb["РТМ_табл"]
    t1 = [[rt.cell(row=r, column=c).value for c in range(1, 11)] for r in range(5, 23)]   # шапка + nэ 1…17
    t2 = [[rt.cell(row=r, column=c).value for c in range(1, 10)] for r in range(25, 36)]  # шапка + 10 строк
    light_kc = wb["По_объектам"]["B3"].value
    return rows, t1, t2, light_kc


class R:
    """Адреса диапазонов листа «ЭП_03»."""
    def __init__(self, first, last):
        self.f, self.l = first, last

    def __call__(self, col):
        return f"'ЭП_03'!${col}${self.f}:${col}${self.l}"


def build(B, data):
    rows, t1, t2, light_kc = data
    s = B.sheet("ЭП_03", "Исходные данные ЭП из 03 (копия ведомости для расчёта по формулам в книге 14)",
                "Синие ячейки — исходные данные строки 03 «Ведомость» (номер строки в столбце V). Pуст, Ки·Pуст, Ки·Pуст·tgφ, n·Pн² — формулы. "
                "Признаки режимов: IX — пиковые сутки переработки (сентябрь), VII — лето, I — зима. «Поле» = 1 — ЭП виноградника (насосная), "
                "в нагрузку ТП завода не входят. Роль для поля: насосы / фертигация / с.н. (собственные нужды насосной).", cols=False)
    cols = ["№ ЭП", "Объект", "Наименование", "Модель", "Pн, кВт", "n раб.", "Pуст, кВт", "Ки", "cosφ", "tgφ", "Ки·Pуст", "Ки·Pуст·tgφ", "n·Pн²",
            "IX", "VII", "I", "Силовая", "Кат.", "Поле", "Роль (поле)", "Статус мощности", "Строка 03"]
    data_rows = []
    for x in rows:
        data_rows.append([x["no"], x["obj"], x["name"], x["model"], x["pn"], x["n"], "=E{r}*F{r}", x["ki"], x["cos"], "=TAN(ACOS(I{r}))",
                          "=H{r}*G{r}", "=K{r}*J{r}", "=F{r}*E{r}^2", x["IX"], x["VII"], x["I"], x["pw"], x["cat"],
                          1 if x["obj"] == "Поле" else 0, x["role"], x["stat"], f"03, Ведомость, стр. {x['row']}"])
    s.r = FIRST - 1
    f, l = s.table(cols, data_rows, widths={"A": 6, "B": 7, "C": 46, "D": 34, "E": 8, "F": 6, "G": 8, "H": 6, "I": 6, "J": 6, "K": 8, "L": 9, "M": 9,
                                            "N": 4, "O": 4, "P": 4, "Q": 7, "R": 5, "S": 5, "T": 11, "U": 12, "V": 22},
                   fmt={4: "0.000", 6: "0.000", 9: "0.000", 10: "0.000", 11: "0.000", 12: "0.00"})
    for r in range(f, l + 1):
        for c in (5, 6, 8, 9, 14, 15, 16, 17, 18):
            cell = s.ws.cell(row=r, column=c)
            cell.font = Font(name="Arial", size=10, color="0000FF")
            cell.fill = INPUT_FILL
    B.ep = R(f, l)
    B.ep_rows = rows

    # ---- таблицы РТМ
    t = B.sheet("РТМ_табл", "Коэффициент расчётной мощности Кр — РТМ 36.18.32.4-92 (копия листа 03 «РТМ_табл»)",
                "Табл. 1 (T0 = 10 мин) — питающие сети до 1 кВ: щиты, ГРЩ, гарантированная секция ДГУ. Табл. 2 (T0 = 2,5 ч) — шины НН трансформаторов. "
                "Значения перенесены из 03 (там — источник). В табл. 2 строки — нижняя граница nэ (nэ > границы).", cols=False)
    t.r = 4
    t.ws.cell(row=t.r, column=1, value="Таблица 1 (T0 = 10 мин): строки — nэ, столбцы — Ки").font = Font(name="Arial", bold=True)
    t.r += 1
    f1, l1 = t.table([str(v) for v in t1[0]], [list(r) for r in t1[1:]])
    t.ws.cell(row=t.r, column=1, value="Таблица 2 (T0 = 2,5 ч)").font = Font(name="Arial", bold=True)
    t.r += 1
    f2, l2 = t.table([str(v) for v in t2[0]], [list(r) for r in t2[1:]])
    hdr1, hdr2 = f1 - 1, f2 - 1
    # заголовки Ки — числа (для MATCH)
    for c in range(2, 11):
        t.ws.cell(row=hdr1, column=c, value=t1[0][c - 1])
    for c in range(2, 10):
        t.ws.cell(row=hdr2, column=c, value=t2[0][c - 1])
    B.kr1 = lambda ne, ki: (f"INDEX('РТМ_табл'!$B${f1}:$J${l1},MIN(17,MAX(1,ROUNDDOWN({ne},0))),IFERROR(MATCH({ki},'РТМ_табл'!$B${hdr1}:$J${hdr1},1),1))")
    B.kr2 = lambda ne, ki: (f"INDEX('РТМ_табл'!$B${f2}:$I${l2},MATCH({ne}-0.000001,'РТМ_табл'!$A${f2}:$A${l2},1),IFERROR(MATCH({ki},'РТМ_табл'!$B${hdr2}:$I${hdr2},1),1))")
    t.r += 1
    t.put("Kc_light", "Кс освещения (внутреннее и наружное)", light_kc, "—", "03, «По_объектам»!B3; Кабышев, Обухов, табл. 1.10: 0,95–1,0", "ТИПОВОЕ", inp=True)
    t.put("cos_light", "cosφ светодиодного освещения", 0.95, "—", "03, «По_объектам»!D3 (паспорта светильников)", "ТИПОВОЕ", inp=True)
    return B

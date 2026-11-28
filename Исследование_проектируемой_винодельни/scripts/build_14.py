"""14. Электроснабжение завода и виноградников (площадка «Шелек — Майское») + насосная капельного орошения.

Собирает 14_Расчеты_электроснабжения_и_орошения.xlsx (формулы), пересчитывает его (formulas), рисует img/sld_14.png
и пишет отчёт 14_Электроснабжение_и_орошение_Шелек.md. Значения для других скриптов — data/shelek14/values14.json.
Запуск (из папки Исследование_проектируемой_винодельни): python scripts/build_14.py
"""
import json
from pathlib import Path

import b14_elec
import b14_grid
import b14_hydr
import b14_irrig
import b14_loads
import b14_pumps
import draw_sld14
from report14 import write_report
from xlbook import Book

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
XLSX = ROOT / "14_Расчеты_электроснабжения_и_орошения.xlsx"


def description(B):
    s = B.sheet("Описание", "14. Расчёты: электроснабжение винзавода и насосной капельного орошения (площадка «Шелек — Майское»)",
                "Книга дополняет 03 (ведомость ЭП) и 04 (графики). Все расчётные ячейки — формулы; синие ячейки с жёлтой заливкой — исходные данные и допущения "
                "(источник и статус в той же строке). Статусы: ПОДТВЕРЖДЕНО / ТИПОВОЕ / РАСЧЁТНОЕ / НЕИЗВЕСТНО. Дата: 28.11.2026.", cols=["Лист", "Содержание"])
    for a, b in [("Климат", "ETo по ERA5-Land/ERA5, NASA POWER и МС Шелек; осадки станции"),
                 ("Водопотребность", "Kc (FAO-56), суточный расчёт ETc, эффективные осадки, оросительные нормы (сценарии А и Б, 100 % ETc и RDI), пик"),
                 ("Капельная_сеть", "Интенсивность, число секций, расход насосной, наработка"),
                 ("Гидравлика", "Подбор магистрали, потери напора, требуемый напор"),
                 ("Размещение_насосной", "Сравнение: у виноградника / у завода / у канала"),
                 ("Насосы", "12 агрегатов по официальным каталогам, рабочая точка с ЧРП, энергия; принятая нагрузка насосной"),
                 ("Нагрузки", "Завод (из 03), БПЛА, насосная; совмещённые режимы; проверка ведомости"),
                 ("Сети_АЖК", "ПС 68И, 42И, 41И и др. (таблица АЖК 3 кв. 2026), фидеры 10 кВ"),
                 ("Цены_и_данные", "Ориентировочные цены и каталожные данные"),
                 ("Варианты_питания", "0,4 / 10 / 35 кВ; питание насосной; сравнение затрат"),
                 ("ТП_и_кабели", "Трансформаторы, потери, токи КЗ, кабельные линии 0,4 кВ")]:
        s.ws.append([a, b])
    s.ws.column_dimensions["A"].width = 22
    s.ws.column_dimensions["B"].width = 110


def main():
    import pickle
    C03 = b14_loads.load03()
    B = Book()
    description(B)
    b14_irrig.build(B)
    b14_hydr.build(B)
    b14_pumps.build(B)
    b14_loads.build(B, C03)
    b14_grid.build(B)
    b14_elec.build(B)
    B.save(XLSX)
    V = B.evaluate(XLSX)
    # помесячная таблица водопотребности (для 04 и отчёта)
    ws = B.wb["Водопотребность"]
    monthly = []
    for row in ws.iter_rows():
        if row[0].value in ("Апр", "Май", "Июн", "Июл", "Авг", "Сен") and isinstance(row[1].value, int) and ws.cell(row=row[0].row, column=3).value and \
                str(ws.cell(row=row[0].row, column=3).value).startswith("=COUNTIF"):
            r = row[0].row
            get = lambda c: B.cells.get(("ВОДОПОТРЕБНОСТЬ", f"{c}{r}"))
            monthly.append(dict(m=row[0].value, days=get("C"), kc=get("D"), etcA=get("E"), etcB=get("F"), pA=get("I"), pB=get("J"),
                                peA=get("K"), peB=get("L"), netA=get("M"), netB=get("N"), netA_rdi=get("O"), netB_rdi=get("P")))
    monthly = [{k: (v.item() if hasattr(v, "item") else v) for k, v in m.items()} for m in monthly]
    vals = {k: (v if isinstance(v, (int, float, str)) else str(v)) for k, v in V.items()}
    (HERE / "data" / "shelek14").mkdir(parents=True, exist_ok=True)
    json.dump(dict(V=vals, monthly=monthly), open(HERE / "data" / "shelek14" / "values14.json", "w"), ensure_ascii=False, indent=1)
    draw_sld14.draw(L10=f"≈{V['L10_base']:.1f} км (база; до {V['L10_max']:.1f} км — по ТУ)".replace(".", ","), Lps=f"≈{V['Lps']:.1f} км".replace(".", ","))
    write_report(B, V, monthly)
    print("saved", XLSX, "keys", len(V))


if __name__ == "__main__":
    main()

"""14. Электроснабжение завода и виноградников (площадка «Шелек — Майское») + насосная капельного орошения.

Собирает 14_Расчеты_электроснабжения_и_орошения.xlsx (формулы), пересчитывает его (formulas), рисует img/sld_14.png
и пишет отчёт 14_Электроснабжение_и_орошение_Шелек.md. Значения для других скриптов — data/shelek14/values14.json.
Запуск (из папки Исследование_проектируемой_винодельни): python scripts/build_14.py
"""
import json
from pathlib import Path

import b14_audit
import b14_dgu
import b14_elec
import b14_ep
import b14_lora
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
XLSX_CHK = ROOT.parent / "site" / "files" / "14_raschety_proveren.xlsx"


def description(B):
    s = B.sheet("Описание", "14. Расчёты: электроснабжение винзавода и насосной капельного орошения (площадка «Шелек — Майское»)",
                "Книга дополняет 03 (ведомость ЭП) и 04 (графики). Все расчётные ячейки — формулы; синие ячейки с жёлтой заливкой — исходные данные и допущения "
                "(источник и статус в той же строке). Статусы: ПОДТВЕРЖДЕНО / ТИПОВОЕ / РАСЧЁТНОЕ / НЕИЗВЕСТНО. Дата: 28.11.2026.", cols=["Лист", "Содержание"])
    for a, b in [("Аудит", "Проверка 29.11.2026: перечень ошибок (лист, ячейка прежней книги, формула, причина, исправление) и сравнение прежних и исправленных результатов"),
                 ("ЭП_03", "Исходные данные каждого ЭП из 03 (для расчёта нагрузок формулами)"), ("РТМ_табл", "Таблицы Кр РТМ 36.18.32.4-92"),
                 ("Цены_и_данные", "Единое расчётное напряжение, каталожные данные трансформаторов, проводов, кабелей (ГОСТ 31996), поправки, сопротивления для КЗ, цены"),
                 ("Климат", "ETo по ERA5-Land/ERA5, NASA POWER и МС Шелек; осадки станции"),
                 ("Водопотребность", "Kc (FAO-56), суточный расчёт ETc, эффективные осадки, оросительные нормы (сценарии А и Б, 100 % ETc и RDI), пик"),
                 ("Капельная_сеть", "Интенсивность, число секций, расход насосной, наработка"),
                 ("Гидравлика", "Подбор магистрали, потери напора, требуемый напор"),
                 ("Размещение_насосной", "Сравнение: у виноградника / у завода / у канала"),
                 ("Насосы", "12 агрегатов по каталогам; кривая CR 95-2, рабочая точка с ЧРП, NPSH; нагрузка насосной по 03"),
                 ("Нагрузки", "Завод по режимам (табл. 2), I + II категории (табл. 1), отходящие линии, насосная, совмещённые режимы"),
                 ("Сети_АЖК", "ПС 68И, 42И, 41И и др. (таблица АЖК 3 кв. 2026), фидеры 10 кВ"),
                 ("Варианты_питания", "0,4 / 10 / 35 кВ; питание насосной; затраты; техническая схема ≠ подтверждённое присоединение"),
                 ("Трансформаторы", "КТП-1 и КТП-2: β по режимам, потери, резерв"),
                 ("ДГУ", "J88 и J110: PRP/ESP, пуск двигателей, пожар, АВР, ИБП"),
                 ("Кабели_и_защита", "Iz с поправками, уставки автоматов, ΔU"),
                 ("КЗ_и_защита", "Ik3 max/min, Ik1 min, отключающая способность, чувствительность, термическая стойкость, работа от ДГУ"),
                 ("LoRaWAN", "Частоты РК, бюджет радиолинии, покрытие, время в эфире, батареи, схема автоматизации")]:
        s.ws.append([a, b])
    s.ws.column_dimensions["A"].width = 22
    s.ws.column_dimensions["B"].width = 110


def main():
    import pickle
    data = b14_ep.load03_ledger()
    B = Book()
    description(B)
    b14_ep.build(B, data)
    b14_elec.build_data(B)
    b14_irrig.build(B)
    b14_hydr.build(B)
    b14_pumps.build(B)
    b14_loads.build(B)
    b14_grid.build(B)
    b14_elec.build_variants(B)
    b14_elec.build_trafo(B)
    b14_dgu.build(B)
    b14_elec.build_cables(B)
    b14_elec.build_kz(B)
    b14_lora.build(B)
    b14_audit.build(B)
    B.save(XLSX)
    V = B.evaluate(XLSX)
    import shutil
    shutil.copy(XLSX, XLSX_CHK)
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

"""Мини-фреймворк для расчётных книг с формулами и ключами.

Book.sheet(name, title, note) → Sh; Sh.put(key, label, value|"=формула с {ключами}", unit, src, status, inp)
Ключи заменяются адресами ячеек ('Лист'!$C$n). После save() → evaluate() возвращает {ключ: значение}
(пересчёт библиотекой formulas, как в evalx.py).
"""
import re
from string import Formatter

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from openpyxl.utils import get_column_letter

from xlstyle import FONT, INPUT_FILL, style_header, style_title, thin, wrap


class _Ref(dict):
    def __missing__(self, k):
        raise KeyError(f"нет ключа {{{k}}}")


class Book:
    def __init__(self):
        self.wb = Workbook()
        self.wb.remove(self.wb.active)
        self.ref = _Ref()        # ключ → 'Лист'!$C$n
        self.addr = {}           # ключ → (лист, ячейка)
        self.tables = {}         # лист → [(строка заголовка, первая, последняя, заголовки, первый столбец)]

    def f(self, text):
        """Подставить адреса ключей в формулу."""
        if not isinstance(text, str) or not text.startswith("="):
            return text
        keys = [fn for _, fn, _, _ in Formatter().parse(text) if fn]
        return text.format_map({k: self.ref[k] for k in keys})

    def sheet(self, name, title, note="", cols=None):
        ws = self.wb.create_sheet(name)
        style_title(ws, "A1", title)
        if note:
            ws["A2"] = note
            ws["A2"].alignment = wrap
            ws.merge_cells("A2:F2")
            ws.row_dimensions[2].height = max(30, 15 * (len(note) // 140 + 1))
        sh = Sh(self, ws)
        if cols is not False:
            sh.header(cols or ["Ключ", "Показатель", "Значение", "Ед.", "Формула / источник", "Статус"])
        for col, w in {"A": 16, "B": 58, "C": 14, "D": 10, "E": 70, "F": 16}.items():
            ws.column_dimensions[col].width = w
        return sh

    def save(self, path):
        for ws in self.wb.worksheets:
            for row in ws.iter_rows():
                for c in row:
                    if c.value is not None and (c.font is None or c.font.name != FONT):
                        c.font = Font(name=FONT, bold=c.font.bold, italic=c.font.italic, color=c.font.color, size=10)
        self.wb.save(path)

    def evaluate(self, path):
        import formulas
        sol = formulas.ExcelModel().loads(str(path)).finish().calculate()
        cells = {}
        for k, v in sol.items():
            m = re.match(r"'\[(.+)\](.+)'!([A-Z]+\d+)$", k)
            if not m:
                continue
            try:
                val = v.value[0][0]
            except Exception:
                val = v
            cells[(m.group(2).upper(), m.group(3))] = val
        out = {}
        for key, (sh, cell) in self.addr.items():
            val = cells.get((sh.upper(), cell))
            if val is None:
                # константа (не формула) — читаем из книги
                val = self.wb[sh][cell].value
            if hasattr(val, "item"):
                val = val.item()
            out[key] = val
        self.cells = cells
        return out

    def tab(self, sheet, idx=0):
        """Таблица листа (номер по порядку) как список строк значений (формулы — пересчитанные)."""
        hr, first, last, cols, c0 = self.tables[sheet][idx]
        out = []
        for r in range(first, last + 1):
            row = []
            for i in range(len(cols)):
                cl = get_column_letter(c0 + i)
                v = self.cells.get((sheet.upper(), f"{cl}{r}"))
                if v is None:
                    v = self.wb[sheet][f"{cl}{r}"].value
                if hasattr(v, "item"):
                    v = v.item()
                row.append(v)
            out.append(row)
        return cols, out


class Sh:
    def __init__(self, book, ws):
        self.b, self.ws, self.r = book, ws, 4

    def header(self, cols, row=None):
        row = row or self.r
        for i, c in enumerate(cols, 1):
            self.ws.cell(row=row, column=i, value=c)
        style_header(self.ws, row, len(cols))
        self.r = row + 1

    def section(self, text):
        c = self.ws.cell(row=self.r, column=1, value=text)
        c.font = Font(name=FONT, bold=True, color="1F4E78")
        self.r += 1

    def put(self, key, label, value, unit="", src="", status="", inp=False, fmt=None):
        r = self.r
        ws = self.ws
        ws.cell(row=r, column=1, value=key)
        ws.cell(row=r, column=2, value=label).alignment = wrap
        c = ws.cell(row=r, column=3, value=self.b.f(value))
        ws.cell(row=r, column=4, value=unit)
        ws.cell(row=r, column=5, value=src).alignment = wrap
        ws.cell(row=r, column=6, value=status)
        if inp:
            c.font = Font(name=FONT, color="0000FF")
            c.fill = INPUT_FILL
        if fmt:
            c.number_format = fmt
        elif isinstance(value, str) and value.startswith("="):
            c.number_format = "0.000"
        for col in range(1, 7):
            ws.cell(row=r, column=col).border = thin
        if key:
            assert key not in self.b.ref, f"дубликат ключа {key}"
            self.b.ref[key] = f"'{ws.title}'!$C${r}"
            self.b.addr[key] = (ws.title, f"C{r}")
        self.r += 1
        return f"'{ws.title}'!$C${r}"

    def table(self, cols, rows, keys=None, widths=None, fmt=None, start_col=1):
        """Таблица: rows — списки значений/формул (формулы могут содержать {ключи} и {r} — номер строки).
        keys — список (ключ_строки, номер_столбца) для регистрации отдельных ячеек.
        Возвращает (первая_строка, последняя_строка)."""
        hr = self.r
        for i, c in enumerate(cols):
            self.ws.cell(row=hr, column=start_col + i, value=c)
        style_header(self.ws, hr, start_col + len(cols) - 1)
        first = hr + 1
        for j, row in enumerate(rows):
            r = first + j
            for i, v in enumerate(row):
                if isinstance(v, str) and v.startswith("="):
                    keys_ = [fn for _, fn, _, _ in Formatter().parse(v) if fn]
                    mp = {k: (str(r) if k == "r" else self.b.ref[k]) for k in keys_}
                    v = v.format_map(mp)
                c = self.ws.cell(row=r, column=start_col + i, value=v)
                c.border = thin
                if isinstance(v, str) and not v.startswith("="):
                    c.alignment = wrap
                if fmt and i in fmt:
                    c.number_format = fmt[i]
        if widths:
            for col, w in widths.items():
                self.ws.column_dimensions[col].width = w
        last = first + len(rows) - 1
        self.b.tables.setdefault(self.ws.title, []).append((hr, first, last, list(cols), start_col))
        self.r = last + 2
        return first, last

    def reg(self, key, row, col):
        """Зарегистрировать ячейку таблицы как ключ."""
        cl = get_column_letter(col)
        assert key not in self.b.ref, key
        self.b.ref[key] = f"'{self.ws.title}'!${cl}${row}"
        self.b.addr[key] = (self.ws.title, f"{cl}{row}")

    def note(self, text):
        c = self.ws.cell(row=self.r, column=1, value=text)
        c.alignment = Alignment(wrap_text=True, vertical="top")
        self.ws.merge_cells(start_row=self.r, start_column=1, end_row=self.r, end_column=6)
        self.ws.row_dimensions[self.r].height = max(15, 15 * (len(text) // 150 + 1))
        self.r += 1

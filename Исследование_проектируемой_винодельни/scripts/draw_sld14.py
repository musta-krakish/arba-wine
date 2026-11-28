"""Предварительная однолинейная схема электроснабжения завода и насосной орошения (учебная) → img/sld_14.png"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch, Rectangle

OUT = Path(__file__).resolve().parent.parent / "img" / "sld_14.png"


def draw(L10="≈1,8 км (по ТУ)", Lps="≈1,5 км", out=OUT):
    fig, ax = plt.subplots(figsize=(16, 11))
    ax.set_xlim(0, 160); ax.set_ylim(0, 110); ax.axis("off")
    K = dict(color="black", lw=1.6)

    def line(x1, y1, x2, y2, **kw):
        ax.plot([x1, x2], [y1, y2], **{**K, **kw})

    def box(x, y, w, h, text, fc="#ffffff", fs=8.5, ec="black", lw=1.2, ls="-"):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.3", fc=fc, ec=ec, lw=lw, ls=ls))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs)

    def breaker(x, y, label, side="right"):
        ax.add_patch(Rectangle((x - 1.2, y - 1.2), 2.4, 2.4, fc="white", ec="black", lw=1.3))
        line(x - 1.2, y - 1.2, x + 1.2, y + 1.2, lw=1.0)
        ax.text(x + (2 if side == "right" else -2), y, label, fontsize=7.5, va="center", ha="left" if side == "right" else "right")

    def fuse(x, y, label):
        ax.add_patch(Rectangle((x - 0.8, y - 1.8), 1.6, 3.6, fc="white", ec="black", lw=1.3))
        line(x, y - 1.8, x, y + 1.8, lw=0.8)
        ax.text(x + 2, y, label, fontsize=7.5, va="center")

    def trafo(x, y, label):
        ax.add_patch(Circle((x, y + 1.6), 2.2, fc="none", ec="black", lw=1.4))
        ax.add_patch(Circle((x, y - 1.6), 2.2, fc="none", ec="black", lw=1.4))
        ax.text(x + 3.2, y, label, fontsize=8, va="center")

    def disc(x, y, label):
        line(x, y - 1.5, x + 1.6, y + 1.3, lw=1.4)
        ax.text(x + 2.5, y, label, fontsize=7.5, va="center")

    # ---- источник
    box(52, 100, 56, 7, "ПС 220/110/35/10 кВ № 68И «Шелек» (АО «АЖК»), шины 10 кВ\nили отпайка от фидера 10 кВ Шелекского РЭС — точка присоединения по ТУ АЖК", fc="#fff2cc")
    line(80, 100, 80, 94)
    disc(80, 92.5, "Граница балансовой принадлежности (по ТУ):\nопора с разъединителем РЛНД-10/400")
    line(80, 91, 80, 86)
    ax.text(82, 88.5, f"ВЛЗ-10 кВ, СИП-3 1×70, L {L10}", fontsize=8.5, color="#1f4e78", weight="bold")
    # узел отпайки
    ax.add_patch(Circle((80, 84), 0.8, fc="black"))
    line(80, 84, 40, 84); line(80, 84, 128, 84)
    # ---- КТП-1 завода
    line(40, 84, 40, 80)
    fuse(40, 77.5, "ПКТ-10 кВ, 31,5 А")
    line(40, 75.7, 40, 73.5)
    trafo(40, 70, "Т1 ТМГ-250/10/0,4\nД/Ун-11, uk 4,5 %")
    line(40, 66.2, 40, 63)
    box(18, 92, 26, 5, "КТП-1 10/0,4 кВ 250 кВА\n(киосковая, на площадке № 14)", fc="#e2efda", fs=8)
    line(40, 63, 40, 61.5)
    breaker(40, 60, "QF1 400 А, эл. расцеп.\nIr = 260 А (Iк3 ≈ 7,3–7,5 кА)", side="left")
    line(40, 58.8, 40, 56)
    ax.text(28, 64.5, "Учёт: счётчик 0,4 кВ кл. 0,5S + ТТ 400/5", fontsize=7.5, ha="right")
    # шины 0,4 кВ
    line(8, 56, 74, 56, lw=3.2)
    ax.text(8, 57.3, "Шины 0,4 кВ КТП-1 (секция III категории)", fontsize=8)
    # УКРМ
    line(46, 56, 46, 52); breaker(46, 50.5, "QF 80 А"); line(46, 49.3, 46, 46)
    box(40.5, 40.5, 11, 5.5, "УКРМ-0,4\n25 квар\n(2 × 12,5)", fs=7.2)
    # фидеры III
    feeders = [(10, "ГРЩ корпуса\n(№ 1–9): мойка,\nCIP, розлив,\nсклад, лаб."), (22, "АБК № 11\n(электро-\nотопление)"), (34, "ЛОС № 18,\nбокс БПЛА № 20,\nнаружн.\nосвещение")]
    for x, t in feeders:
        line(x, 56, x, 52); breaker(x, 50.5, ""); line(x, 49.3, x, 45)
        box(x - 5, 36, 10, 9, t, fs=6.8)
    # АВР и гарантированная секция
    line(62, 56, 62, 52); breaker(62, 50.5, "QF ввод АВР 250 А"); line(62, 49.3, 62, 44)
    box(55, 38.5, 16, 5.5, "АВР 250 А\n(сеть / ДГУ, блокировка)", fc="#fce4d6", fs=7.2)
    line(63, 38.5, 63, 33)
    line(50, 33, 86, 33, lw=3.2, color="#c00000")
    ax.text(50, 34.3, "Шины гарантированного питания (I и II кат.)", fontsize=8, color="#c00000")
    # ДГУ
    box(80, 40, 17, 7, "ДГУ Kohler SDMO J110\n100 кВА PRP / 110 ESP\n400 В, 159 А, автозапуск", fc="#fce4d6", fs=7.2)
    line(80, 43.5, 71.3, 43.5)
    ax.text(72, 44.6, "QF ДГУ 160 А", fontsize=7.2)
    g = [(53, "Холод:\nчиллеры\n№ 13 (II)"), (62, "Приёмка,\nпрессы,\nброжение\n(II)"), (71, "Пожарные\nнасосы\nCR 45-2 (I),\n2 линии"), (80, "Вытяжка\nCO₂, ОПС,\nКПУ (I)")]
    for x, t in g:
        line(x, 33, x, 29); breaker(x, 27.5, ""); line(x, 26.3, x, 22)
        box(x - 4.2, 12, 8.4, 10, t, fs=6.5)
    box(73, 2.5, 14, 5, "ИБП online 3 кВА:\nSCADA, сервер, КПУ", fs=7)
    line(80, 12, 80, 7.5)
    # ---- насосная
    ax.text(100, 85.3, f"ВЛЗ-10 кВ (отпайка), СИП-3 1×70, L {Lps}", fontsize=8.5, color="#1f4e78", weight="bold")
    line(128, 84, 128, 80); disc(128, 78.5, "РЛНД-10"); line(128, 77, 128, 75)
    fuse(128, 72.5, "ПКТ-10 кВ, 10 А"); line(128, 70.7, 128, 68.5)
    trafo(128, 65, "Т2 ТМГ-63/10/0,4\nД/Ун-11 (отключается\nна зиму)")
    box(112, 92, 30, 5, "КТП-2 10/0,4 кВ 63 кВА\nу насосной (южный край виноградника)", fc="#ddebf7", fs=8)
    line(128, 61.2, 128, 59.5); breaker(128, 58, "QF2 ввод 100 А", side="left"); line(128, 56.8, 128, 54)
    line(100, 54, 156, 54, lw=3.2)
    ax.text(100, 55.3, "ЩУ насосной 0,4 кВ (III категория)", fontsize=8)
    for i, x in enumerate((104, 114, 124)):
        line(x, 54, x, 50); breaker(x, 48.5, "QF 50 А" if i == 0 else ""); line(x, 47.3, x, 45)
        box(x - 4, 39.5, 8, 5.5, f"ЧРП\n18,5 кВт\n37,5 А", fc="#ffffff", fs=6.8)
        line(x, 39.5, x, 36)
        ax.add_patch(Circle((x, 33.5), 2.5, fc="white", ec="black", lw=1.3)); ax.text(x, 33.5, "M", ha="center", va="center", fontsize=9)
        ax.text(x, 30.3, "CR 95-2\n15 кВт\n" + ("резерв" if i == 2 else "рабочий"), ha="center", va="top", fontsize=7)
    line(136, 54, 136, 50); breaker(136, 48.5, "QF 25 А"); line(136, 47.3, 136, 45)
    box(131, 37, 10, 8, "NetaJet 4G HF\nCRI 20-5\n5,65 кВт", fs=6.8)
    line(148, 54, 148, 50); breaker(148, 48.5, "QF 16 А"); line(148, 47.3, 148, 45)
    box(143, 37, 11, 8, "AZUD FBC,\nNMC-PRO, ПЛК,\nLoRaWAN,\nосвещение", fs=6.5)
    ax.text(100, 22, "Насосы: 2 рабочих + 1 резервный, 162 м³/ч, H ≈ 38 м;\nЧРП на каждом насосе (Grundfos CUE / Danfoss FC 202 / ABB ACQ580);\n"
                     "учёт — счётчик 0,4 кВ в КТП-2; УЗИП I+II на вводе.", fontsize=7.8)
    ax.text(0, 1, "Учебная предварительная схема (14_Электроснабжение_и_орошение_Шелек). Номиналы аппаратов уточняются расчётом селективности и токов КЗ по данным ТУ АЖК.",
            fontsize=7.5, color="#555")
    ax.set_title("Однолинейная схема электроснабжения винзавода и насосной капельного орошения (вариант 10 кВ, предварительно)", fontsize=12, weight="bold")
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


if __name__ == "__main__":
    print(draw())

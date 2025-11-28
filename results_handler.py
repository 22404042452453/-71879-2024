import numpy as np
from typing import List, Dict, Any, Optional
import matplotlib.pyplot as plt
import io
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
import os

class ResultsHandler:
    """
    Класс для обработки и экспорта результатов расчетов насыщения ТТ
    """

    def __init__(self):
        self.formulas_3f: List[str] = []
        self.formulas_1f: List[str] = []
        self.calculation_data: Dict[str, Any] = {}

    def clear_results(self):
        """Очистить предыдущие результаты"""
        self.formulas_3f.clear()
        self.formulas_1f.clear()
        self.calculation_data.clear()

    def add_calculation_results(self, data: Dict, method: str, phase: str):
        """
        Добавить результаты расчетов для заданной фазы

        Args:
            data: Данные расчета
            method: Метод расчета ("Аналитический", "Графический по паспортным данным", "Графический с ВАХ")
            phase: Фаза ("3f" или "1f")
        """
        formulas = self.formulas_3f if phase == "3f" else self.formulas_1f
        kz_type_phrase = "трехфазного" if phase == "3f" else "однофазного"

        formulas.append(f"--- Расчет для {phase.upper()} ---")

        # Промежуточные расчеты
        formulas.append("Промежуточные расчеты:")
        formulas.append(f"Тип ТТ: {data['class']} {data['I1_nom']}/{data['I2_nom']}")
        formulas.append(f"Номинальный первичный ток ТТ, А: {data['I1_nom']}")
        formulas.append(f"Номинальный вторичный ток ТТ, А: {data['I2_nom']}")
        formulas.append(f"Активное сопротивление вторичной обмотки ТТ, Ом: {data['R2']}")
        formulas.append(f"Индуктивное сопротивление вторичной обмотки ТТ, Ом: {2 * np.pi * 50 * data['L2']:.3f}")
        formulas.append(f"Номинальная мощность вторичной обмотки ТТ, ВА: {data.get('S_nom', 500)}")
        formulas.append(f"Номинальная предельная кратность ТТ: {data['K_nom']}")
        formulas.append(f"cos_h_nom: {data.get('cos_h_nom', 0.8)}")
        formulas.append(f"Номинальное полное сопротивление, Ом: {data['Z_h_nom']:.3f}")
        formulas.append(f"Сечение кабеля, мм²: {data.get('section', 1)}")
        formulas.append(f"Длина кабеля, м: {data.get('length', 0)}")
        formulas.append(f"Материал кабеля: {data.get('material', 'Медь')}")

        if phase == "3f":
            R_wire_ph = data["R_h_fact_3f"] - data.get("R_terminal_3f", 0) - data.get("R_contacts", 0.1)
        else:
            R_wire_ph = data["R_h_fact_1f"] - data.get("R_terminal_1f", 0) - data.get("R_contacts", 0.1)

        formulas.append(f"Сопротивление кабеля при {kz_type_phrase} КЗ, Ом: {R_wire_ph:.3f}")
        formulas.append(f"Сопротивление контактов, Ом: {data.get('R_contacts', 0.1)}")
        formulas.append(f"Полное сопротивление нагрузки при {kz_type_phrase} КЗ, Ом: {np.sqrt(data.get(f'R_h_fact_{phase}', 0)**2 + data.get(f'X_h_fact_{phase}', 0)**2):.3f}")

        I_kz = data.get(f"I_kz_{phase}")
        T_a_ms = data.get(f"T_a_{phase}")
        T_a = T_a_ms / 1000 if T_a_ms else None
        R_h_fact = data.get(f"R_h_fact_{phase}")
        X_h_fact = data.get(f"X_h_fact_{phase}")

        formulas.append(f"Суммарный ток КЗ, А: {I_kz or 'N/A'}")
        formulas.append(f"Эквивалентная постоянная времени T_a, мс: {T_a*1000 if T_a else 'N/A'}")

        if not all([I_kz is not None, T_a is not None, R_h_fact is not None, X_h_fact is not None]):
            missing = []
            if I_kz is None: missing.append(f"I_kz_{phase}")
            if T_a is None: missing.append(f"T_a_{phase}")
            if R_h_fact is None: missing.append(f"R_h_fact_{phase}")
            if X_h_fact is None: missing.append(f"X_h_fact_{phase}")
            formulas.append(f"Недостаточно данных для {phase}: {', '.join(missing)}")
            formulas.append("")
            return

        # Расчеты в зависимости от метода
        if method == "Аналитический":
            self._add_analytical_results(formulas, data, phase, kz_type_phrase, I_kz, T_a, R_h_fact, X_h_fact)
        elif method == "Графический по паспортным данным":
            self._add_graphical_results(formulas, data, phase, kz_type_phrase, I_kz, T_a, R_h_fact, X_h_fact)
        elif method == "Графический с ВАХ":
            formulas.append("Графический метод с ВАХ: в разработке")

        formulas.append("")

    def _add_analytical_results(self, formulas: List[str], data: Dict, phase: str,
                               kz_type_phrase: str, I_kz: float, T_a: float,
                               R_h_fact: float, X_h_fact: float):
        """Добавить результаты аналитического метода"""
        from calculations import calculate_A, calculate_Ts, analytical_first_kz, analytical_second_kz

        A_calc = calculate_A(data["I1_nom"], data["K_nom"], 1, data["R2"], data["L2"], data["Z_h_nom"], data["phi_h_nom"], I_kz, R_h_fact, X_h_fact)
        Ts_calc = calculate_Ts(data["Ts_nom"], data["R2"], data["Z_h_nom"], data["phi_h_nom"], R_h_fact)

        formulas.append(f"A = {A_calc:.3f}")
        formulas.append(f"Ts = {Ts_calc:.4f} с")

        t_nac, c1, c2 = analytical_first_kz(A_calc, data["K_r"], Ts_calc, T_a)
        t_nac_ms = t_nac*1000 if t_nac else None
        formulas.append(f"t_nac = {f'{t_nac_ms:.4f}' if t_nac else 'N/A'} мс")
        if not t_nac:
            formulas.append(f"Условие ωT + 1 > A(1-Kr): {c1}")
            formulas.append(f"Условие A(1-Kr) > 1: {c2}")

        if data.get("t_bp"):
            t2 = data["t_bp"]
            t_nac2, c12, c22 = analytical_second_kz(A_calc, data["K_r"], Ts_calc, T_a, t2, data["t_kz1"])
            t_nac2_ms = t_nac2*1000 if t_nac2 else None
            formulas.append(f"t'_nac = {f'{t_nac2_ms:.4f}' if t_nac2 else 'N/A'} мс")

    def _add_graphical_results(self, formulas: List[str], data: Dict, phase: str,
                              kz_type_phrase: str, I_kz: float, T_a: float,
                              R_h_fact: float, X_h_fact: float):
        """Добавить результаты графического метода"""
        from graphical_methods import TTParameters, FaultParameters, GraphicalMethodCT
        import io
        import sys
        from contextlib import redirect_stdout

        # Создание параметров ТТ
        tt_params = TTParameters(
            I1_nom=data["I1_nom"],
            I2_nom=1.0,
            R2=data["R2"],
            L2=data["L2"],
            Zh_nom=data.get("Z_h_nom", 1),
            K_nom=data["K_nom"],
            Ts_nom=data["Ts_nom"],
            Kr=data["K_r"],
            cos_phi_h_nom=data.get("cos_h_nom", 0.8),
            accuracy_class=data["class"]
        )

        # Параметры режима КЗ
        fault_params_dict = {
            'I_kz': I_kz,
            'Ta_ekv': T_a,
            'Rh_fact': R_h_fact,
            'Xh_fact': X_h_fact,
            't_kz1': data.get("t_kz1", 0.1)
        }

        # Опционально добавить АПВ
        if data.get("t_bp") and data.get("t_kz2"):
            fault_params_dict.update({
                't_bp': data["t_bp"],
                't_kz2': data["t_kz2"]
            })

        fault_params = FaultParameters(**fault_params_dict)

        # Создание калькулятора и расчет
        calc = GraphicalMethodCT(tt_params, fault_params)

        # Перехват вывода print_results
        captured_output = io.StringIO()
        with redirect_stdout(captured_output):
            calc.print_results()
        console_output = captured_output.getvalue()

        # Парсинг вывода print_results для создания строк таблицы
        self._parse_graphical_results(console_output, formulas, kz_type_phrase)

        # Сохранение данных для графиков
        result1 = calc.find_minimum_saturation_time_first(phi_step=1)
        threshold = calc.A * (1 - calc.tt.Kr)

        plot_key = phase
        if 'plot_data' not in self.calculation_data:
            self.calculation_data['plot_data'] = {}
        if 'apv_data' not in self.calculation_data:
            self.calculation_data['apv_data'] = {}

        self.calculation_data['plot_data'][plot_key] = {
            'calc': calc,
            'result1': result1,
            'threshold': threshold,
            'phase_name': kz_type_phrase
        }

        # Проверка АПВ
        has_apv = (calc.fault.t_bp is not None and calc.fault.t_kz2 is not None)
        self.calculation_data['apv_data'][plot_key] = has_apv

        if has_apv:
            result2 = calc.find_minimum_saturation_time_second(phi_step=1)
            self.calculation_data['plot_data'][plot_key]['result2'] = result2

    def get_combined_formulas_text(self) -> str:
        """Получить объединенный текст формул для отображения"""
        return '\n'.join(self.formulas_3f) + '\n\n' + '\n'.join(self.formulas_1f)

    def export_to_pdf(self, filename: str):
        """
        Экспорт результатов в PDF с таблицами

        Args:
            filename: Путь к файлу PDF
        """
        # Настройка шрифтов для кириллицы
        try:
            if os.name == 'nt':  # Windows
                arial_path = "C:/Windows/Fonts/arial.ttf"
                arial_bold_path = "C:/Windows/Fonts/arialbd.ttf"
                if os.path.exists(arial_path):
                    pdfmetrics.registerFont(TTFont('Arial', arial_path))
                    if os.path.exists(arial_bold_path):
                        pdfmetrics.registerFont(TTFont('Arial-Bold', arial_bold_path))
                    font_name = 'Arial'
                else:
                    font_name = 'Helvetica'
            else:
                font_name = 'Helvetica'
        except:
            font_name = 'Helvetica'

        # Настройка стилей с кириллицей
        styles = getSampleStyleSheet()
        for style_name in ['Normal', 'Heading1', 'Heading2']:
            styles[style_name].fontName = font_name
            styles[style_name].encoding = 'utf-8'

        title_style = styles['Heading1']
        subtitle_style = styles['Heading2']
        normal_style = styles['Normal']

        # Создание документа
        doc = SimpleDocTemplate(filename, pagesize=letter)
        elements = []

        # Заголовок документа
        title = Paragraph("Результаты расчета насыщения трансформаторов тока", title_style)
        elements.append(title)
        elements.append(Spacer(1, 12))

        subtitle = Paragraph("По ГОСТ Р 71879-2024", subtitle_style)
        elements.append(subtitle)
        elements.append(Spacer(1, 24))

        # Определение метода по наличию данных
        has_graphical_data = 'plot_data' in self.calculation_data and self.calculation_data['plot_data']

        if has_graphical_data:
            # Для графического метода: таблицы на первых двух страницах, графики на третьей
            for phase in ["3f", "1f"]:
                if phase == "3f":
                    formulas = self.formulas_3f
                    phase_name = "Трехфазное КЗ"
                else:
                    formulas = self.formulas_1f
                    phase_name = "Однофазное КЗ"

                # Заголовок фазы
                phase_title = Paragraph(f"Расчет для {phase_name}", subtitle_style)
                elements.append(phase_title)
                elements.append(Spacer(1, 12))

                # Создание таблицы параметров
                table_data = self._create_parameters_table(phase, formulas)
                if table_data:
                    table = Table(table_data, colWidths=[300, 130])
                    table.setStyle(TableStyle([
                        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                        ('FONTNAME', (0, 0), (-1, 0), font_name + '-Bold'),
                        ('FONTNAME', (0, 1), (-1, -1), font_name),
                        ('FONTSIZE', (0, 0), (-1, 0), 12),
                        ('FONTSIZE', (0, 1), (-1, -1), 10),
                        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                        ('GRID', (0, 0), (-1, -1), 1, colors.black)
                    ]))
                    elements.append(table)
                    elements.append(Spacer(1, 24))

                # Новая страница для следующей фазы
                if phase == "3f":
                    elements.append(Spacer(1, 48))

            # Страница с графиками
            elements.append(Paragraph("Графики насыщения", subtitle_style))
            elements.append(Spacer(1, 12))

            # Создание всех графиков для графического метода
            self._add_graphical_plots_page(elements, font_name)

        else:
            # Для аналитического метода: таблицы для каждой фазы на отдельных страницах
            for phase in ["3f", "1f"]:
                if phase == "3f":
                    formulas = self.formulas_3f
                    phase_name = "Трехфазное КЗ"
                else:
                    formulas = self.formulas_1f
                    phase_name = "Однофазное КЗ"

                # Заголовок фазы
                phase_title = Paragraph(f"Расчет для {phase_name}", subtitle_style)
                elements.append(phase_title)
                elements.append(Spacer(1, 12))

                # Создание таблицы параметров
                table_data = self._create_parameters_table(phase, formulas)
                if table_data:
                    table = Table(table_data, colWidths=[300, 130])
                    table.setStyle(TableStyle([
                        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                        ('FONTNAME', (0, 0), (-1, 0), font_name + '-Bold'),
                        ('FONTNAME', (0, 1), (-1, -1), font_name),
                        ('FONTSIZE', (0, 0), (-1, 0), 12),
                        ('FONTSIZE', (0, 1), (-1, -1), 10),
                        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                        ('GRID', (0, 0), (-1, -1), 1, colors.black)
                    ]))
                    elements.append(table)
                    elements.append(Spacer(1, 24))

                # Новая страница для следующей фазы
                if phase == "3f":
                    elements.append(Spacer(1, 48))

        # Генерация PDF
        doc.build(elements)

    def _create_parameters_table(self, phase: str, formulas: List[str]) -> List[List[str]]:
        """
        Создание таблицы параметров из формул

        Args:
            phase: Фаза ("3f" или "1f")
            formulas: Список строк с формулами

        Returns:
            Список списков для таблицы (Параметр, Значение)
        """
        table_data = [["Параметр", "Значение"]]

        for line in formulas:
            line = line.strip()
            if not line or line.startswith("---") or line == "Промежуточные расчеты:":
                continue

            # Парсинг строк вида "Параметр: значение [единица]" или "Параметр = значение"
            if ": " in line:
                parts = line.split(": ", 1)
                param = parts[0].strip()
                value = parts[1].strip()
                table_data.append([param, value])
            elif " = " in line:
                parts = line.split(" = ", 1)
                param = parts[0].strip()
                value = parts[1].strip()
                table_data.append([param, value])
            elif "Результаты:" in line or "Условие" in line:
                # Пропустить заголовки
                continue
            else:
                # Другие строки добавить как есть
                table_data.append([line, ""])

        return table_data if len(table_data) > 1 else []

    def _parse_graphical_results(self, console_output: str, formulas: List[str], kz_type_phrase: str):
        """
        Парсинг вывода print_results для создания строк таблицы

        Args:
            console_output: Вывод print_results
            formulas: Список для добавления строк
            kz_type_phrase: Тип КЗ ("трехфазного" или "однофазного")
        """
        lines = console_output.split('\n')
        current_section = None

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Определение разделов
            if "ПЕРВОЕ КЗ (БЕЗ АПВ):" in line:
                current_section = "first"
                continue
            elif "ВТОРОЕ КЗ (С АПВ):" in line:
                current_section = "second"
                continue
            elif "=" * 70 in line or "РЕЗУЛЬТАТЫ РАСЧЕТА" in line:
                continue  # Пропустить заголовки и разделители

            if current_section:
                # Парсинг строк в разделах
                if "Насыщение" in line and ("наступает" in line or "НЕ наступает" in line):
                    saturation_result = "Насыщение наступает" if "✓" in line else "Насыщение НЕ наступает"
                    section_name = "первого КЗ" if current_section == "first" else "второго КЗ"
                    formulas.append(f"Результат {section_name}: {saturation_result}")
                elif "Минимальное время до насыщения:" in line:
                    # Извлечь значение t'нас = XX.XX мс
                    if "t'нас =" in line:
                        value = line.split("t'нас = ")[1].strip()
                        section_name = "первого КЗ" if current_section == "first" else "второго КЗ"
                        formulas.append(f"Время насыщения {section_name}: {value}")
                    elif "t''нас =" in line:
                        value = line.split("t''нас = ")[1].strip()
                        formulas.append(f"Время насыщения второго КЗ: {value}")
                elif "Критическая фаза:" in line:
                    # Критическая фаза: φкз = 9°
                    if "φкз =" in line:
                        value = line.split("φкз = ")[1].strip()
                        section_name = "первого КЗ" if current_section == "first" else "второго КЗ"
                        formulas.append(f"Критическая фаза {section_name}: {value}")
                # Можно добавить другие параметры если нужно

    def _add_graphical_plots_page(self, elements: List, font_name: str):
        """
        Добавление страницы со всеми графиками для графического метода

        Args:
            elements: Список элементов документа
            font_name: Имя шрифта
        """
        plot_data = self.calculation_data.get('plot_data', {})
        apv_data = self.calculation_data.get('apv_data', {})

        if not plot_data:
            return

        # Проверка, есть ли АПВ у какого-либо расчета
        has_any_apv = any(apv_data.values())

        # Создание фигуры с subplots
        if has_any_apv:
            # 4 графика: 3ф первый, 1ф первый, 3ф второй, 1ф второй
            fig, axes = plt.subplots(2, 2, figsize=(12, 8))
            axes = axes.flatten()  # Преобразовать в 1D массив для удобства

            plot_idx = 0
            for ph in ["3f", "1f"]:
                if ph not in plot_data:
                    continue

                data = plot_data[ph]
                calc_obj = data['calc']
                result1_obj = data['result1']
                threshold_obj = data['threshold']
                phase_name = "трехфазный" if ph == "3f" else "однофазный"

                # Первый КЗ
                if result1_obj['saturation_occurs']:
                    phi_opt1_rad = np.deg2rad(result1_obj['phi_optimal'])
                    t1_array = np.linspace(0, min(0.5, calc_obj.fault.t_kz1), 10000)
                    Kpr1_array = calc_obj.calculate_kpr_first(t1_array, phi_opt1_rad)

                    axes[plot_idx].plot(t1_array * 1000, Kpr1_array, 'b-', linewidth=2, label=f"K'pr(t) - {phase_name}")
                    axes[plot_idx].axhline(y=threshold_obj, color='r', linestyle='--', linewidth=1.5,
                           label=f'A·(1-Kr) = {threshold_obj:.3f}')

                    # Отметить точку насыщения
                    if result1_obj['t_nas_min'] is not None:
                        axes[plot_idx].plot(result1_obj['t_nas_min'], threshold_obj, 'ro', markersize=8,
                               label=f"t'нас = {result1_obj['t_nas_min']:.2f} мс")

                axes[plot_idx].set_ylabel("Kpr", fontsize=10)
                axes[plot_idx].set_title(f"Первый КЗ {phase_name}", fontsize=12, fontweight='bold')
                axes[plot_idx].legend(fontsize=8, loc='best')
                axes[plot_idx].grid(True, alpha=0.3)
                axes[plot_idx].set_xlim(0, min(0.5, calc_obj.fault.t_kz1) * 1000)

                # Второй КЗ (если есть АПВ)
                plot_idx += 1
                if 'result2' in data and data['result2']['saturation_occurs']:
                    result2_obj = data['result2']
                    phi_opt2_rad = np.deg2rad(result2_obj['phi_optimal'])
                    Kpr_t2 = result2_obj['Kpr_t2']
                    t2_array = np.linspace(0, min(0.5, calc_obj.fault.t_kz2), 10000)
                    Kpr2_array = calc_obj.calculate_kpr_second(t2_array, Kpr_t2, phi_opt2_rad)

                    axes[plot_idx].plot(t2_array * 1000, Kpr2_array, 'b-', linewidth=2, label=f"K''pr(t) - {phase_name}")
                    axes[plot_idx].axhline(y=threshold_obj, color='r', linestyle='--', linewidth=1.5,
                           label=f'A·(1-Kr) = {threshold_obj:.3f}')
                    axes[plot_idx].axhline(y=Kpr_t2, color='green', linestyle=':', linewidth=1.5,
                           label=f'Kpr(t2) = {Kpr_t2:.3f}')

                    # Отметить точку насыщения
                    if result2_obj['t_nas_min'] is not None:
                        axes[plot_idx].plot(result2_obj['t_nas_min'], threshold_obj, 'ro', markersize=8,
                               label=f"t''нас = {result2_obj['t_nas_min']:.2f} мс")

                    axes[plot_idx].set_title(f"Второй КЗ {phase_name} (АПВ)", fontsize=12, fontweight='bold')
                    axes[plot_idx].legend(fontsize=8, loc='best')
                    axes[plot_idx].grid(True, alpha=0.3)
                    axes[plot_idx].set_xlim(0, min(0.5, calc_obj.fault.t_kz2) * 1000)
                else:
                    axes[plot_idx].text(0.5, 0.5, f'Второй КЗ {phase_name}\nне наступает',
                           ha='center', va='center', transform=axes[plot_idx].transAxes,
                           fontsize=12, fontweight='bold')

                plot_idx += 1

            # Установить общие подписи осей
            fig.text(0.5, 0.04, 'Время, мс', ha='center', fontsize=12)
            fig.text(0.04, 0.5, 'Kpr', va='center', rotation='vertical', fontsize=12)

            # Общий заголовок
            fig.suptitle('Графический метод: Сравнение трехфазного и однофазного КЗ',
                   fontsize=16, fontweight='bold', y=0.98)

        else:
            # 2 графика: 3ф и 1ф первый КЗ
            fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))

            # График для трехфазного КЗ
            if "3f" in plot_data:
                data_3f = plot_data["3f"]
                calc_3f = data_3f['calc']
                result1_3f = data_3f['result1']
                threshold_3f = data_3f['threshold']

                if result1_3f['saturation_occurs']:
                    phi_opt1_rad = np.deg2rad(result1_3f['phi_optimal'])
                    t1_array = np.linspace(0, min(0.5, calc_3f.fault.t_kz1), 20000)
                    Kpr1_array = calc_3f.calculate_kpr_first(t1_array, phi_opt1_rad)

                    ax1.plot(t1_array * 1000, Kpr1_array, 'b-', linewidth=2, label="K'pr(t)")
                    ax1.axhline(y=threshold_3f, color='r', linestyle='--', linewidth=1.5,
                               label=f'A·(1-Kr) = {threshold_3f:.3f}')

                    # Отметить точку насыщения
                    if result1_3f['t_nas_min'] is not None:
                        ax1.plot(result1_3f['t_nas_min'], threshold_3f, 'ro', markersize=8,
                                label=f"t'нас = {result1_3f['t_nas_min']:.2f} мс")

                ax1.set_xlabel('Время, мс', fontsize=11)
                ax1.set_ylabel("Kpr", fontsize=11)
                ax1.set_title("Первый КЗ трехфазный", fontsize=13, fontweight='bold')
                ax1.legend(fontsize=10, loc='best')
                ax1.grid(True, alpha=0.3)
                ax1.set_xlim(0, min(0.5, calc_3f.fault.t_kz1) * 1000)

            # График для однофазного КЗ
            if "1f" in plot_data:
                data_1f = plot_data["1f"]
                calc_1f = data_1f['calc']
                result1_1f = data_1f['result1']
                threshold_1f = data_1f['threshold']

                if result1_1f['saturation_occurs']:
                    phi_opt1_rad = np.deg2rad(result1_1f['phi_optimal'])
                    t1_array = np.linspace(0, min(0.5, calc_1f.fault.t_kz1), 20000)
                    Kpr1_array = calc_1f.calculate_kpr_first(t1_array, phi_opt1_rad)

                    ax2.plot(t1_array * 1000, Kpr1_array, 'b-', linewidth=2, label="K'pr(t)")
                    ax2.axhline(y=threshold_1f, color='r', linestyle='--', linewidth=1.5,
                               label=f'A·(1-Kr) = {threshold_1f:.3f}')

                    # Отметить точку насыщения
                    if result1_1f['t_nas_min'] is not None:
                        ax2.plot(result1_1f['t_nas_min'], threshold_1f, 'ro', markersize=8,
                                label=f"t'нас = {result1_1f['t_nas_min']:.2f} мс")

                ax2.set_xlabel('Время, мс', fontsize=11)
                ax2.set_ylabel("Kpr", fontsize=11)
                ax2.set_title("Первый КЗ однофазный", fontsize=13, fontweight='bold')
                ax2.legend(fontsize=10, loc='best')
                ax2.grid(True, alpha=0.3)
                ax2.set_xlim(0, min(0.5, calc_1f.fault.t_kz1) * 1000)

            # Общий заголовок
            fig.suptitle('Графический метод: Сравнение трехфазного и однофазного КЗ',
                   fontsize=16, fontweight='bold', y=0.95)

        # Настроить отступы
        fig.tight_layout(rect=[0, 0, 1, 0.95])

        # Сохранение графика в буфер
        buf = io.BytesIO()
        fig.savefig(buf, format='png', dpi=150, bbox_inches='tight')
        buf.seek(0)
        img = Image(buf)
        img.drawHeight = 6*inch
        img.drawWidth = 7*inch
        elements.append(img)
        plt.close(fig)

    def export_to_json(self, filename: str):
        """
        Экспорт результатов в JSON

        Args:
            filename: Путь к файлу JSON
        """
        import json

        data = {
            'formulas_3f': self.formulas_3f,
            'formulas_1f': self.formulas_1f,
            'calculation_data': self.calculation_data
        }

        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=4)

    def import_from_json(self, filename: str):
        """
        Импорт результатов из JSON

        Args:
            filename: Путь к файлу JSON
        """
        import json

        with open(filename, 'r', encoding='utf-8') as f:
            data = json.load(f)

        self.formulas_3f = data.get('formulas_3f', [])
        self.formulas_1f = data.get('formulas_1f', [])
        self.calculation_data = data.get('calculation_data', {})

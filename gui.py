import sys
from PyQt5.QtWidgets import (QApplication, QMainWindow, QLabel, QLineEdit, QComboBox,
                             QPushButton, QTextEdit, QTabWidget, QWidget, QVBoxLayout,
                             QHBoxLayout, QGridLayout, QGroupBox, QFileDialog)
from PyQt5.QtGui import QFont
from PyQt5.QtCore import Qt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import matplotlib.pyplot as plt

from calculations import *
from graphical_methods import *
from persistence import save_parameters, load_parameters

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Расчет насыщения трансформаторов тока по ГОСТ Р 71879-2024")
        self.setGeometry(100, 100, 1000, 700)

        # Inputs
        self.inputs = {}

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout()

        # Tabs for inputs
        self.tabs = QTabWidget()
        self.tabs.addTab(self.create_transformer_tab(), "Данные ТТ")
        self.tabs.addTab(self.create_kz_tab(), "Параметры КЗ")
        self.tabs.addTab(self.create_load_tab(), "Нагрузка")
        self.tabs.addTab(self.create_vah_tab(), "ВАХ (опционально)")

        main_layout.addWidget(self.tabs)

        # Method selection
        method_layout = QHBoxLayout()
        method_layout.addWidget(QLabel("Метод расчета:"))
        self.method_combo = QComboBox()
        self.method_combo.addItems(["Аналитический", "Графический по паспортным данным", "Графический с ВАХ"])
        method_layout.addWidget(self.method_combo)
        main_layout.addLayout(method_layout)

        # Buttons row
        buttons_layout = QHBoxLayout()
        
        # Calculate button
        self.calculate_btn = QPushButton("Рассчитать")
        self.calculate_btn.clicked.connect(self.calculate)
        buttons_layout.addWidget(self.calculate_btn)
        
        # Save parameters button
        self.save_btn = QPushButton("Сохранить параметры")
        self.save_btn.clicked.connect(self.save_params)
        buttons_layout.addWidget(self.save_btn)
        
        # Load parameters button
        self.load_btn = QPushButton("Загрузить параметры")
        self.load_btn.clicked.connect(self.load_params)
        buttons_layout.addWidget(self.load_btn)
        
        # Export button
        self.export_btn = QPushButton("Экспорт в PDF")
        self.export_btn.clicked.connect(self.export_to_pdf)
        buttons_layout.addWidget(self.export_btn)
        
        main_layout.addLayout(buttons_layout)

        # Output tabs
        output_tabs = QTabWidget()
        self.formulas_text = QTextEdit()
        output_tabs.addTab(self.formulas_text, "Формулы")

        self.figure = Figure()
        self.canvas = FigureCanvas(self.figure)
        output_tabs.addTab(self.canvas, "Графики")

        main_layout.addWidget(output_tabs)

        central_widget.setLayout(main_layout)

    def calculate(self):
        data = self.get_inputs()
        method = self.method_combo.currentText()

        if method == "Графический по паспортным данным":
            self.figure.clear()
            ax = self.figure.add_subplot(111)

        self.formulas_text.clear()

        for phase in ["3f", "1f"]:
            kz_type_phrase = "трехфазного" if phase == "3f" else "однофазного"
            self.formulas_text.append(f"--- Расчет для {phase.upper()} ---")

            # Always show intermediate calculations
            self.formulas_text.append("Промежуточные расчеты:")
            self.formulas_text.append(f"Тип ТТ: {data['class']} {data['I1_nom']}/{data['I2_nom']}")
            self.formulas_text.append(f"Номинальный первичный ток ТТ, А: {data['I1_nom']}")
            self.formulas_text.append(f"Номинальный вторичный ток ТТ, А: {data['I2_nom']}")
            self.formulas_text.append(f"Активное сопротивление вторичной обмотки ТТ, Ом: {data['R2']}")
            self.formulas_text.append(f"Индуктивное сопротивление вторичной обмотки ТТ, Ом: {2 * np.pi * 50 * data['L2']:.3f}")
            self.formulas_text.append(f"Номинальная мощность вторичной обмотки ТТ, ВА: {data.get('S_nom', 500)}")
            self.formulas_text.append(f"Номинальная предельная кратность ТТ: {data['K_nom']}")
            self.formulas_text.append(f"cos_h_nom: {data.get('cos_h_nom', 0.8)}")
            self.formulas_text.append(f"Номинальное полное сопротивление, Ом: {data['Z_h_nom']:.3f}")
            self.formulas_text.append(f"Сечение кабеля, мм²: {data.get('section', 1)}")
            self.formulas_text.append(f"Длина кабеля, м: {data.get('length', 0)}")
            self.formulas_text.append(f"Материал кабеля: {data.get('material', 'Медь')}")
            if phase == "3f":
                R_wire_ph = data["R_h_fact_3f"] - data.get("R_terminal_3f", 0) - data.get("R_contacts", 0.1)
            else:
                R_wire_ph = data["R_h_fact_1f"] - data.get("R_terminal_1f", 0) - data.get("R_contacts", 0.1)
            self.formulas_text.append(f"Сопротивление кабеля при {kz_type_phrase} КЗ, Ом: {R_wire_ph:.3f}")
            self.formulas_text.append(f"Сопротивление контактов, Ом: {data.get('R_contacts', 0.1)}")
            self.formulas_text.append(f"Полное сопротивление нагрузки при {kz_type_phrase} КЗ, Ом: {np.sqrt(data.get(f'R_h_fact_{phase}', 0)**2 + data.get(f'X_h_fact_{phase}', 0)**2):.3f}")

            I_kz = data.get(f"I_kz_{phase}")
            T_a_ms = data.get(f"T_a_{phase}")
            T_a = T_a_ms / 1000 if T_a_ms else None
            R_h_fact = data.get(f"R_h_fact_{phase}")
            X_h_fact = data.get(f"X_h_fact_{phase}")

            self.formulas_text.append(f"Суммарный ток КЗ, А: {I_kz or 'N/A'}")
            self.formulas_text.append(f"Эквивалентная постоянная времени T_a, мс: {T_a*1000 if T_a else 'N/A'}")

            if not all([I_kz, T_a, R_h_fact, X_h_fact]):
                missing = []
                if not I_kz: missing.append(f"I_kz_{phase}")
                if not T_a: missing.append(f"T_a_{phase}")
                if not R_h_fact: missing.append(f"R_h_fact_{phase}")
                if not X_h_fact: missing.append(f"X_h_fact_{phase}")
                self.formulas_text.append(f"Недостаточно данных для {phase}: {', '.join(missing)}")
                self.formulas_text.append("")
                continue

            try:
                K_pr_nom = 1 if data.get("class") in ["5PR", "10PR"] else 1

                A_calc = calculate_A(data["I1_nom"], data["K_nom"], K_pr_nom, data["R2"], data["L2"], data["Z_h_nom"], data["phi_h_nom"], I_kz, R_h_fact, X_h_fact)
                Ts_calc = calculate_Ts(data["Ts_nom"], data["R2"], data["Z_h_nom"], data["phi_h_nom"], R_h_fact)

                self.formulas_text.append(f"A = {A_calc:.3f}")
                self.formulas_text.append(f"Ts = {Ts_calc:.4f} с")

                if method == "Аналитический":
                    t_nac, c1, c2 = analytical_first_kz(A_calc, data["K_r"], Ts_calc, T_a)
                    t_nac_ms = t_nac*1000 if t_nac else None
                    self.formulas_text.append(f"t_nac = {f'{t_nac_ms:.4f}' if t_nac else 'N/A'} мс")
                    if not t_nac:
                        self.formulas_text.append(f"Условие ωT + 1 > A(1-Kr): {c1}")
                        self.formulas_text.append(f"Условие A(1-Kr) > 1: {c2}")

                    if data.get("t_bp"):
                        t2 = data["t_bp"]
                        t_nac2, c12, c22 = analytical_second_kz(A_calc, data["K_r"], Ts_calc, T_a, t2, data["t_kz1"])
                        t_nac2_ms = t_nac2*1000 if t_nac2 else None
                        self.formulas_text.append(f"t'_nac = {f'{t_nac2_ms:.4f}' if t_nac2 else 'N/A'} мс")

                elif method == "Графический по паспортным данным":
                    # Создать объекты TTParameters и FaultParameters из data
                    import io
                    import sys
                    from contextlib import redirect_stdout

                    tt_params = TTParameters(
                        I1_nom=data["I1_nom"],
                        I2_nom=1.0,
                        R2=data["R2"],
                        L2=data["L2"],  # Уже преобразовано в Гн выше
                        Zh_nom=data.get("Z_h_nom", 1),
                        K_nom=data["K_nom"],
                        Ts_nom=data["Ts_nom"],
                        Kr=data["K_r"],
                        cos_phi_h_nom=data.get("cos_h_nom", 0.8),
                        accuracy_class=data["class"]
                    )

                    # Параметры режима КЗ - добавить t_kz1, t_bp, t_kz2 если есть
                    fault_params_dict = {
                        'I_kz': data.get(f"I_kz_{phase}", 0),
                        'Ta_ekv': data.get(f"T_a_{phase}", 0)/1000,  # из мс в с
                        'Rh_fact': data.get(f"R_h_fact_{phase}", 0),
                        'Xh_fact': data.get(f"X_h_fact_{phase}", 0),
                        't_kz1': data.get("t_kz1", 0.1)
                    }

                    # Опционально добавить АПВ
                    if data.get("t_bp") and data.get("t_kz2"):
                        fault_params_dict.update({
                            't_bp': data["t_bp"],
                            't_kz2': data["t_kz2"]
                        })

                    fault_params = FaultParameters(**fault_params_dict)

                    # Создать калькулятор и выполнить расчет
                    calc = GraphicalMethodCT(tt_params, fault_params)

                    # Перехватить вывод print_results и добавить в formulas_text
                    captured_output = io.StringIO()
                    with redirect_stdout(captured_output):
                        calc.print_results()
                    console_output = captured_output.getvalue()
                    self.formulas_text.append(console_output)

                    # Создать графики для трехфазного и однофазного КЗ
                    if phase in ["3f", "1f"]:
                        # Сохранять данные для обоих типов КЗ, чтобы показать одновременно
                        if not hasattr(self, '_plot_data'):
                            self._plot_data = {}
                        if not hasattr(self, '_apv_data'):
                            self._apv_data = {}

                        # Получить результаты первого КЗ для отображения
                        result1 = calc.find_minimum_saturation_time_first(phi_step=1)
                        threshold = calc.A * (1 - calc.tt.Kr)

                        plot_key = phase
                        self._plot_data[plot_key] = {
                            'calc': calc,
                            'result1': result1,
                            'threshold': threshold,
                            'phase_name': "трехфазный" if phase == "3f" else "однофазный"
                        }

                        # Проверить наличие параметров АПВ
                        has_apv = (calc.fault.t_bp is not None and calc.fault.t_kz2 is not None)

                        if has_apv:
                            result2 = calc.find_minimum_saturation_time_second(phi_step=1)
                            self._plot_data[plot_key]['result2'] = result2
                            self._apv_data[plot_key] = True
                        else:
                            self._apv_data[plot_key] = False

                        # Очистить фигуру и создать новые совмещенные графики после обработки обоих фаз
                        self.figure.clear()

                        # Если обработали оба типа КЗ, создаем график
                        if len(self._plot_data) >= 2 and ("3f" in self._plot_data) and ("1f" in self._plot_data):
                            # Определяем, есть ли АПВ у любого из расчетов
                            has_any_apv = any(self._apv_data.values())

                            if has_any_apv:
                                # 4 графика: 3ф первый, 1ф первый, 3ф второй, 1ф второй
                                self.figure.clear()
                                # Создаем subplot grid в существующей figure
                                axes = []
                                positions = [(0, 0), (0, 1), (1, 0), (1, 1)]
                                for pos in positions:
                                    ax = self.figure.add_subplot(2, 2, pos[0]*2 + pos[1] + 1)
                                    axes.append(ax)

                                plot_idx = 0
                                for ph, data in self._plot_data.items():
                                    calc_obj = data['calc']
                                    result1_obj = data['result1']
                                    threshold_obj = data['threshold']
                                    phase_name = data['phase_name']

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
                                    axes[plot_idx].set_title(f"Первый КЗ {phase_name}",
                                                    fontsize=12, fontweight='bold')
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

                                        axes[plot_idx].set_title(f"Второй КЗ {phase_name} (АПВ)",
                                                        fontsize=12, fontweight='bold')
                                        axes[plot_idx].legend(fontsize=8, loc='best')
                                        axes[plot_idx].grid(True, alpha=0.3)
                                        axes[plot_idx].set_xlim(0, min(0.5, calc_obj.fault.t_kz2) * 1000)

                                    plot_idx += 1

                                # Установить общие подписи осей
                                self.figure.text(0.5, 0.04, 'Время, мс', ha='center', fontsize=12)
                                self.figure.text(0.04, 0.5, 'Kpr', va='center', rotation='vertical', fontsize=12)

                                # Общий заголовок для всех графиков
                                self.figure.suptitle(f'Графический метод: Сравнение трехфазного и однофазного КЗ',
                                           fontsize=16, fontweight='bold', y=0.98)

                            else:
                                # 2 графика: 3ф и 1ф первый КЗ - используем существующую figure
                                self.figure.clear()
                                ax1 = self.figure.add_subplot(1, 2, 1)
                                ax2 = self.figure.add_subplot(1, 2, 2)
                                # График для трехфазного КЗ
                                data_3f = self._plot_data["3f"]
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
                                data_1f = self._plot_data["1f"]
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

                                # Общий заголовок для обоих графиков
                                self.figure.suptitle('Графический метод: Сравнение трехфазного и однофазного КЗ',
                                           fontsize=16, fontweight='bold', y=0.95)

                            # Настроить отступы
                            self.figure.tight_layout()

                            # Отобразить график в canvas
                            self.canvas.draw()

                elif method == "Графический с ВАХ":
                    self.formulas_text.append("Графический метод с ВАХ: в разработке")
                    ax.plot([0, 0.1], [0, 1], label='Пример кривой', linestyle='--')

            except Exception as e:
                self.formulas_text.append(f"Error for {phase}: {str(e)}")

        if method == "Аналитический":
            ax = self.figure.add_subplot(111)
            ax.plot([0, 0.1], [0, 1], label='Пример кривой', linestyle='--')
            ax.set_xlabel("Время (мс)")
            ax.set_ylabel("K_pr")
            ax.grid(True)
            ax.set_title("Кривые насыщения трансформатора тока")
            self.canvas.draw()

        elif method == "Графический с ВАХ":
            # Finalize the plot
            ax.axhline(y=1, color='r', label='Цель (K_pr = 1/K_r)')
            ax.legend()
            ax.set_xlabel("Время (мс)")
            ax.set_ylabel("K_pr")
            ax.grid(True)
            ax.set_title("Кривые насыщения трансформатора тока")
            self.canvas.draw()

    def create_transformer_tab(self):
        tab = QWidget()
        layout = QVBoxLayout()

        # Group for transformer parameters
        group = QGroupBox("Параметры трансформатора")
        grid = QGridLayout()

        labels = [
            ("I1_nom (А):", "I1_nom"),
            ("I2_nom (А):", "I2_nom"),
            ("R2 (Ом):", "R2"),
            ("L2 (мГн):", "L2"),
            ("S_nom (ВА):", "S_nom"),
            ("\varepsilon (%):", "epsilon"),
            ("K_nom (крат):", "K_nom"),
            ("Ts_nom (с):", "Ts_nom"),
            ("K_r (%):", "K_r"),
            ("cos_h_nom:", "cos_h_nom"),
        ]
        for i, (label, key) in enumerate(labels):
            grid.addWidget(QLabel(label), i//2, 2*(i%2))
            self.inputs[key] = QLineEdit()
            grid.addWidget(self.inputs[key], i//2, 2*(i%2)+1)

        # Class
        grid.addWidget(QLabel("Класс:"), len(labels)//2, 0 if len(labels)%2==0 else 2)
        self.inputs["class"] = QComboBox()
        self.inputs["class"].addItems(["5PR", "10PR", "TPY", "TPZ", "TPE"])
        self.inputs["class"].setCurrentText("10PR")
        grid.addWidget(self.inputs["class"], len(labels)//2, 1 if len(labels)%2==0 else 3)

        group.setLayout(grid)
        layout.addWidget(group)
        tab.setLayout(layout)
        return tab

    def create_kz_tab(self):
        tab = QWidget()
        layout = QVBoxLayout()

        group = QGroupBox("Параметры режима КЗ")
        grid = QGridLayout()

        labels_kz = [
            ("I_kz_3f (А):", "I_kz_3f"),
            ("T_a_3f (мс):", "T_a_3f"),
            ("I_kz_1f (А):", "I_kz_1f"),
            ("T_a_1f (мс):", "T_a_1f"),
            ("phi_kz (°):", "phi_kz"),
        ]

        self.inputs["kz_type"] = QComboBox()
        self.inputs["kz_type"].addItems(["Трехфазное", "Однофазное"])

        for i, (label, key) in enumerate(labels_kz):
            grid.addWidget(QLabel(label), i//2, 2*(i%2))
            if key == "kz_type":
                grid.addWidget(self.inputs[key], i//2, 2*(i%2)+1)
            else:
                self.inputs[key] = QLineEdit()
                grid.addWidget(self.inputs[key], i//2, 2*(i%2)+1)

        group.setLayout(grid)
        layout.addWidget(group)

        # APV
        apv_group = QGroupBox("Параметр АПВ (опционально)")
        apv_grid = QGridLayout()
        apv_labels = [
            ("t_kz1 (с):", "t_kz1"),
            ("t_bp (с):", "t_bp"),
            ("t_kz2 (с):", "t_kz2")]
        for i, (label, key) in enumerate(apv_labels):
            apv_grid.addWidget(QLabel(label), i, 0)
            self.inputs[key] = QLineEdit()
            apv_grid.addWidget(self.inputs[key], i, 1)
        apv_group.setLayout(apv_grid)
        layout.addWidget(apv_group)
        tab.setLayout(layout)
        return tab

    def create_load_tab(self):
        tab = QWidget()
        layout = QVBoxLayout()

        # Terminal
        terminal_group = QGroupBox("Нагрузка терминала")
        terminal_grid = QGridLayout()
        terminal_labels = [
            ("S_terminal_3f (ВА):", "S_terminal_3f"),
            ("S_terminal_1f (ВА):", "S_terminal_1f"),
        ]
        for i, (label, key) in enumerate(terminal_labels):
            terminal_grid.addWidget(QLabel(label), i, 0)
            self.inputs[key] = QLineEdit()
            terminal_grid.addWidget(self.inputs[key], i, 1)
        terminal_group.setLayout(terminal_grid)
        layout.addWidget(terminal_group)

        # Cable
        cable_group = QGroupBox("Нагрузка кабеля")
        cable_grid = QGridLayout()
        cable_labels = [
            ("Длина кабеля (м):", "length"),
            ("Сечение кабеля (мм²):", "section"),
        ]
        for i, (label, key) in enumerate(cable_labels):
            cable_grid.addWidget(QLabel(label), i, 0)
            self.inputs[key] = QLineEdit()
            cable_grid.addWidget(self.inputs[key], i, 1)
        cable_grid.addWidget(QLabel("Материал:"), len(cable_labels), 0)
        self.inputs["material"] = QComboBox()
        self.inputs["material"].addItems(["Медь", "Алюминий"])
        self.inputs["material"].setCurrentText("Медь")
        cable_grid.addWidget(self.inputs["material"], len(cable_labels), 1)
        cable_group.setLayout(cable_grid)
        layout.addWidget(cable_group)

        # Contacts
        contacts_group = QGroupBox("Нагрузка контактов")
        contacts_grid = QGridLayout()
        contacts_labels = [
            ("R_contacts (Ом):", "R_contacts"),
            ("X_contacts (Ом):", "X_contacts"),
        ]
        self.inputs["R_contacts"] = QLineEdit("0.1")
        self.inputs["X_contacts"] = QLineEdit("0")
        for i, (label, key) in enumerate(contacts_labels):
            contacts_grid.addWidget(QLabel(label), i, 0)
            contacts_grid.addWidget(self.inputs[key], i, 1)
        contacts_group.setLayout(contacts_grid)
        layout.addWidget(contacts_group)

        tab.setLayout(layout)
        return tab

    def create_vah_tab(self):
        tab = QWidget()
        layout = QVBoxLayout()

        group = QGroupBox("ВАХ трансформатора (список I, U)")
        self.inputs["vah_text"] = QTextEdit("Введите таблицы ВАХ в формате: I U\nодна пара на строку")
        layout.addWidget(self.inputs["vah_text"])
        group.setLayout(layout)
        tab.setLayout(layout)
        return tab

    def get_inputs(self):
        # Collect inputs as dict
        data = {}
        for key, widget in self.inputs.items():
            if isinstance(widget, QLineEdit):
                try:
                    data[key] = float(widget.text().replace(',', '.')) if widget.text() else None
                except:
                    data[key] = None
            elif isinstance(widget, QComboBox):
                data[key] = widget.currentText()

        # Convert L2 from mH to H
        if "L2" in data and data["L2"]:
            data["L2"] = data["L2"] / 1000

        # Set K_r default
        if not data.get("K_r"):
            data["K_r"] = 10
        # Convert K_r from % to decimal
        data["K_r"] = data["K_r"] / 100
        # Check for missing vah
        vah_lines = self.inputs["vah_text"].toPlainText().strip().split('\n')
        if vah_lines:
            vah = []
            for line in vah_lines:
                try:
                    i, u = map(float, line.split())
                    vah.append((i, u))
                except:
                    vah = []
                    break
            data["vah"] = vah

        # Compute load sums for 3f and 1f
        length = data.get("length", 0)
        section = data.get("section", 1)
        material = data.get("material", "Медь")

        resistivity = 0.0175 if material == "Медь" else 0.028
        R_wire_3f = resistivity * length / section
        R_wire_1f = 2 * R_wire_3f
        X_wire = 0

        R_contacts = data.get("R_contacts", 0.1)
        X_contacts = data.get("X_contacts", 0)

        I2_nom = data.get("I2_nom", 1)
        cos_h_nom = data.get("cos_h_nom", 0.8)
        sin_h_nom = np.sqrt(1 - cos_h_nom**2)
        tan_h = sin_h_nom / cos_h_nom

        S_nom = data.get("S_nom", 500)

        I2_nom = data.get("I2_nom", 1)

        data["Z_h_nom"] = S_nom / I2_nom**2

        data["phi_h_nom"] = np.degrees(np.arccos(cos_h_nom))

        S_terminal_3f = data.get("S_terminal_3f") or 0
        R_terminal_3f = S_terminal_3f / I2_nom**2 if S_terminal_3f else 0
        X_terminal_3f = R_terminal_3f * tan_h

        S_terminal_1f = data.get("S_terminal_1f") or 0
        R_terminal_1f = S_terminal_1f / I2_nom**2 if S_terminal_1f else 0
        X_terminal_1f = R_terminal_1f * tan_h

        data["R_h_fact_3f"] = R_terminal_3f + R_wire_3f + R_contacts
        data["X_h_fact_3f"] = X_terminal_3f + X_contacts

        data["R_h_fact_1f"] = R_terminal_1f + R_wire_1f + R_contacts
        data["X_h_fact_1f"] = X_terminal_1f + X_contacts

        return data

    def export_to_pdf(self):
        # Use reportlab to export formulas and figure to PDF
        from reportlab.pdfgen import canvas
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.units import inch
        from reportlab.lib.utils import ImageReader
        import io

        options = QFileDialog.Options()
        filename, _ = QFileDialog.getSaveFileName(self, "Сохранить PDF", "", "PDF files (*.pdf)", options=options)
        if filename:
            c = canvas.Canvas(filename, pagesize=letter)

            # Register font for Cyrillic support
            from reportlab.pdfbase import pdfmetrics
            from reportlab.pdfbase.ttfonts import TTFont
            from reportlab.lib.pagesizes import letter
            # If Arial installed, or use default Helvetica which supports Cyrillic
            try:
                # Try to register Arial if available (Windows common)
                import os
                if os.name == 'nt':  # Windows
                    arial_path = "C:/Windows/Fonts/arial.ttf"
                    if os.path.exists(arial_path):
                        pdfmetrics.registerFont(TTFont('Arial', arial_path))
                        font_name = 'Arial'
                    else:
                        font_name = 'Helvetica'  # Default - supports Cyrillic
                else:
                    font_name = 'Helvetica'
            except:
                font_name = 'Helvetica'

            textobject = c.beginText()
            textobject.setTextOrigin(10, 770)
            textobject.setFont(font_name, 10)

            for line in self.formulas_text.toPlainText().split('\n'):
                textobject.textLine(line.encode('utf-8').decode('utf-8') if isinstance(line, str) else str(line))

            c.drawText(textobject)

            # Save figure to buffer
            buf = io.BytesIO()
            self.figure.savefig(buf, format='png')
            buf.seek(0)
            img = ImageReader(buf)
            c.drawImage(img, 10, 300, width=500, height=300)

            c.save()

    def save_params(self):
        options = QFileDialog.Options()
        filename, _ = QFileDialog.getSaveFileName(self, "Сохранить параметры", "", "JSON files (*.json)", options=options)
        if filename:
            save_parameters(self.inputs, filename)

    def load_params(self):
        options = QFileDialog.Options()
        filename, _ = QFileDialog.getOpenFileName(self, "Загрузить параметры", "", "JSON files (*.json)", options=options)
        if filename:
            load_parameters(self.inputs, filename)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())

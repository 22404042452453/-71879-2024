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
from results_handler import ResultsHandler

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Расчет насыщения трансформаторов тока по ГОСТ Р 71879-2024")
        self.setGeometry(100, 100, 1000, 700)

        # Inputs
        self.inputs = {}

        # Results handler
        self.results_handler = ResultsHandler()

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

        # Очистить предыдущие результаты
        self.results_handler.clear_results()

        # Добавить результаты расчетов для каждой фазы
        for phase in ["3f", "1f"]:
            self.results_handler.add_calculation_results(data, method, phase)

        # Отобразить объединенные формулы
        self.formulas_text.setPlainText(self.results_handler.get_combined_formulas_text())

        # Создать графики в зависимости от метода
        if method == "Графический по паспортным данным":
            self._create_graphical_plots()
        elif method == "Аналитический":
            self.figure.clear()
            ax = self.figure.add_subplot(111)
            ax.plot([0, 0.1], [0, 1], label='Пример кривой', linestyle='--')
            ax.set_xlabel("Время (мс)")
            ax.set_ylabel("K_pr")
            ax.grid(True)
            ax.set_title("Кривые насыщения трансформатора тока")
            self.canvas.draw()
        elif method == "Графический с ВАХ":
            self.figure.clear()
            ax = self.figure.add_subplot(111)
            ax.plot([0, 0.1], [0, 1], label='Пример кривой', linestyle='--')
            ax.axhline(y=1, color='r', label='Цель (K_pr = 1/K_r)')
            ax.legend()
            ax.set_xlabel("Время (мс)")
            ax.set_ylabel("K_pr")
            ax.grid(True)
            ax.set_title("Кривые насыщения трансформатора тока")
            self.canvas.draw()

    def _create_graphical_plots(self):
        """Создание графиков для графического метода"""
        plot_data = self.results_handler.calculation_data.get('plot_data', {})
        apv_data = self.results_handler.calculation_data.get('apv_data', {})

        if not plot_data:
            return

        # Если обработали оба типа КЗ, создаем график
        if len(plot_data) >= 2 and ("3f" in plot_data) and ("1f" in plot_data):
            # Определяем, есть ли АПВ у любого из расчетов
            has_any_apv = any(apv_data.values())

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
                for ph, data in plot_data.items():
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

                # Общий заголовок для обоих графиков
                self.figure.suptitle('Графический метод: Сравнение трехфазного и однофазного КЗ',
                           fontsize=16, fontweight='bold', y=0.95)

            # Настроить отступы
            self.figure.tight_layout()

            # Отобразить график в canvas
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
        """Экспорт результатов в PDF"""
        options = QFileDialog.Options()
        filename, _ = QFileDialog.getSaveFileName(self, "Сохранить PDF", "", "PDF files (*.pdf)", options=options)
        if filename:
            self.results_handler.export_to_pdf(filename)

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

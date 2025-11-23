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

        # Calculate button
        self.calculate_btn = QPushButton("Рассчитать")
        self.calculate_btn.clicked.connect(self.calculate)
        main_layout.addWidget(self.calculate_btn)

        # Output tabs
        output_tabs = QTabWidget()
        self.formulas_text = QTextEdit()
        output_tabs.addTab(self.formulas_text, "Формулы")

        self.figure = Figure()
        self.canvas = FigureCanvas(self.figure)
        output_tabs.addTab(self.canvas, "Графики")

        main_layout.addWidget(output_tabs)

        # Export button
        self.export_btn = QPushButton("Экспорт в PDF")
        self.export_btn.clicked.connect(self.export_to_pdf)
        main_layout.addWidget(self.export_btn)

        central_widget.setLayout(main_layout)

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
            ("varepsilon (%):", "epsilon"),
            ("K_nom (крат):", "K_nom"),
            ("Ts_nom (с):", "Ts_nom"),
            ("K_r:", "K_r"),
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
        ]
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
            data["K_r"] = 0.1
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

    def calculate(self):
        data = self.get_inputs()
        method = self.method_combo.currentText()

        self.formulas_text.clear()

        for phase in ["3f", "1f"]:
            kz_type_phrase = "трехфазного" if phase == "3f" else "однофазного"
            self.formulas_text.append(f"--- Расчет для {phase.upper()} ---")

            I_kz = data.get(f"I_kz_{phase}")
            T_a_ms = data.get(f"T_a_{phase}")
            T_a = T_a_ms / 1000 if T_a_ms else None
            R_h_fact = data.get(f"R_h_fact_{phase}")
            X_h_fact = data.get(f"X_h_fact_{phase}")

            if not all([I_kz, T_a, R_h_fact, X_h_fact]):
                missing = []
                if not I_kz: missing.append(f"I_kz_{phase}")
                if not T_a: missing.append(f"T_a_{phase}")
                if not R_h_fact: missing.append(f"R_h_fact_{phase}")
                if not X_h_fact: missing.append(f"X_h_fact_{phase}")
                self.formulas_text.append(f"Недостаточно данных для {phase}: {', '.join(missing)}")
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
                self.formulas_text.append(f"Полное сопротивление нагрузки при {kz_type_phrase} КЗ, Ом: {np.sqrt(R_h_fact**2 + X_h_fact**2):.3f}")
                self.formulas_text.append(f"Суммарный ток КЗ, А: {I_kz}")
                self.formulas_text.append(f"Эквивалентная постоянная времени T_a, мс: {T_a*1000}")
                continue

            try:
                K_pr_nom = 1 if data.get("class") in ["5PR", "10PR"] else 1

                A_calc = calculate_A(data["I1_nom"], data["K_nom"], K_pr_nom, data["R2"], data["L2"], data["Z_h_nom"], data["phi_h_nom"], I_kz, R_h_fact, X_h_fact)
                Ts_calc = calculate_Ts(data["Ts_nom"], data["R2"], data["Z_h_nom"], data["phi_h_nom"], R_h_fact)

                self.formulas_text.append(f"A = {A_calc:.3f}")
                self.formulas_text.append(f"Ts = {Ts_calc:.4f}")

                if method == "Аналитический":
                    t_nac, c1, c2 = analytical_first_kz(A_calc, data["K_r"], Ts_calc, T_a)
                    t_nac_ms = t_nac*1000 if t_nac else None
                    self.formulas_text.append(f"t_nac = {f'{t_nac_ms:.4f}' if t_nac else 'N/A'} мс")
                    if not t_nac:
                        self.formulas_text.append(f"Условие ωT + 1 > A(1-Kr): {c1}")
                        self.formulas_text.append(f"Условие A(1-Kr) > 1: {c2}")

                    if data.get("t_kz1"):
                        t2 = data["t_kz1"] + data["t_bp"]
                        t_nac2, c12, c22 = analytical_second_kz(A_calc, data["K_r"], Ts_calc, T_a, t2, data["t_kz1"])
                        t_nac2_ms = t_nac2*1000 if t_nac2 else None
                        self.formulas_text.append(f"t'_nac = {f'{t_nac2_ms:.4f}' if t_nac2 else 'N/A'} мс")

                elif method == "Графический по паспортным данным":
                    if phase == "3f":
                        self.figure.clear()
                        ax = self.figure.add_subplot(111)
                        t_vals = np.linspace(0, 0.5, 1000)
                        K_pr_vals = [K_pr_first_kz(t, Ts_calc, T_a, data["phi_kz"]) for t in t_vals]
                        ax.plot(t_vals, K_pr_vals, label='K_pr')
                        ax.axhline(y=A_calc * (1 - data["K_r"]), color='r', label='Target')
                        ax.legend()
                        ax.set_xlabel('t (s)')
                        ax.set_ylabel('K_pr(t)')
                        self.canvas.draw()

                    def kpr_func(t):
                        return K_pr_first_kz(t, Ts_calc, T_a, data["phi_kz"])

                    target = A_calc * (1 - data["K_r"])
                    t_nac = find_t_nas_graphical(kpr_func, target)
                    t_nac_ms = t_nac *1000 if t_nac else None
                    self.formulas_text.append(f"t_nac = {f'{t_nac_ms:.4f}' if t_nac_ms else 'N/A'} мс")

                # Skip for welp

            except Exception as e:
                self.formulas_text.append(f"Error for {phase}: {str(e)}")

    def export_to_pdf(self):
        # Use reportlab to export formulas and figure to PDF
        from reportlab.pdfgen import canvas
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.utils import ImageReader
        import io

        options = QFileDialog.Options()
        filename, _ = QFileDialog.getSaveFileName(self, "Сохранить PDF", "", "PDF files (*.pdf)", options=options)
        if filename:
            c = canvas.Canvas(filename, pagesize=letter)
            textobject = c.beginText()
            textobject.setTextOrigin(10, 770)

            for line in self.formulas_text.toPlainText().split('\n'):
                textobject.textLine(line)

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
            import json
            inputs_data = {}
            for key, widget in self.inputs.items():
                if isinstance(widget, QLineEdit):
                    inputs_data[key] = widget.text()
                elif isinstance(widget, QComboBox):
                    inputs_data[key] = widget.currentText()
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(inputs_data, f, ensure_ascii=False, indent=4)

    def load_params(self):
        options = QFileDialog.Options()
        filename, _ = QFileDialog.getOpenFileName(self, "Загрузить параметры", "", "JSON files (*.json)", options=options)
        if filename:
            import json
            with open(filename, 'r', encoding='utf-8') as f:
                inputs_data = json.load(f)
            for key, value in inputs_data.items():
                if key in self.inputs:
                    if isinstance(self.inputs[key], QLineEdit):
                        self.inputs[key].setText(str(value))
                    elif isinstance(self.inputs[key], QComboBox):
                        index = self.inputs[key].findText(str(value))
                        if index >= 0:
                            self.inputs[key].setCurrentIndex(index)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())

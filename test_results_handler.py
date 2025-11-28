#!/usr/bin/env python3
"""
Тестовый скрипт для проверки ResultsHandler с графическим методом
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from results_handler import ResultsHandler

def test_graphical_method():
    """Тест добавления результатов графического метода и генерации PDF"""
    handler = ResultsHandler()

    # Пример данных для трехфазного КЗ
    data_3f = {
        'class': '10PR',
        'I1_nom': 2000.0,
        'I2_nom': 1.0,
        'R2': 6.95,
        'L2': 0.00182,
        'Z_h_nom': 20.0,
        'K_nom': 40.0,
        'cos_h_nom': 0.8,
        'phi_h_nom': 0.6435,  # acos(0.8)
        'Ts_nom': 0.507,
        'K_r': 0.085,
        'I_kz_3f': 23145.0,
        'T_a_3f': 0.128,
        'R_h_fact_3f': 6.3,
        'X_h_fact_3f': 0.0,
        'R_terminal_3f': 0.0,
        'R_contacts': 0.1,
        'section': 1.0,
        'length': 0.0,
        'material': 'Медь',
        'S_nom': 500.0,
        't_kz1': 0.1,
        't_bp': 1.1,
        't_kz2': 0.1
    }

    # Пример данных для однофазного КЗ
    data_1f = {
        'class': '10PR',
        'I1_nom': 2000.0,
        'I2_nom': 1.0,
        'R2': 6.95,
        'L2': 0.00182,
        'Z_h_nom': 20.0,
        'K_nom': 40.0,
        'cos_h_nom': 0.8,
        'phi_h_nom': 0.6435,
        'Ts_nom': 0.507,
        'K_r': 0.085,
        'I_kz_1f': 26900.0,
        'T_a_1f': 0.180,
        'R_h_fact_1f': 12.6,
        'X_h_fact_1f': 0.0,
        'R_terminal_1f': 0.0,
        'R_contacts': 0.1,
        'section': 1.0,
        'length': 0.0,
        'material': 'Медь',
        'S_nom': 500.0,
        't_kz1': 0.1,
        't_bp': 1.1,
        't_kz2': 0.1
    }

    # Добавить результаты для трехфазного КЗ
    handler.add_calculation_results(data_3f, "Графический по паспортным данным", "3f")

    # Добавить результаты для однофазного КЗ
    handler.add_calculation_results(data_1f, "Графический по паспортным данным", "1f")

    # Вывести формулы для проверки
    print("Формулы 3f:")
    for line in handler.formulas_3f:
        print(f"  {line}")

    print("\nФормулы 1f:")
    for line in handler.formulas_1f:
        print(f"  {line}")

    # Вывести данные для графиков
    print("\nPlot data:")
    print(handler.calculation_data.get('plot_data', {}))

    # Экспорт в PDF
    try:
        handler.export_to_pdf("test_output.pdf")
        print("\nPDF успешно создан: test_output.pdf")
    except Exception as e:
        print(f"\nОшибка при создании PDF: {e}")

if __name__ == "__main__":
    test_graphical_method()

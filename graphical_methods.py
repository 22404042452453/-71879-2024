import numpy as np
import matplotlib.pyplot as plt
from dataclasses import dataclass
from typing import Optional, Dict, Tuple

# Настройка matplotlib для кириллицы
plt.rcParams['font.family'] = 'DejaVu Sans'
plt.rcParams['axes.unicode_minus'] = False

@dataclass
class TTParameters:
    """Параметры трансформатора тока"""
    I1_nom: float          # Номинальный первичный ток, А
    I2_nom: float          # Номинальный вторичный ток, А
    R2: float              # Активное сопротивление вторичной обмотки, Ом
    L2: float              # Индуктивность рассеяния вторичной обмотки, Гн (или X2 в Ом)
    Zh_nom: float          # Номинальная нагрузка, Ом
    K_nom: float           # Номинальная предельная кратность
    Ts_nom: float          # Номинальная постоянная времени вторичного контура, с
    Kr: float              # Коэффициент остаточной намагниченности
    cos_phi_h_nom: float   # Коэффициент мощности номинальной нагрузки
    accuracy_class: str    # Класс точности: "5PR", "10PR", "TPY", "TPZ", "TPE"
    Kpr_nom: Optional[float] = None  # Для TPY, TPZ, TPE

@dataclass
class FaultParameters:
    """Параметры режима КЗ"""
    I_kz: float            # Ток КЗ (периодическая составляющая), А
    Ta_ekv: float          # Эквивалентная постоянная времени, с
    Rh_fact: float         # Фактическое активное сопротивление нагрузки, Ом
    Xh_fact: float         # Фактическое индуктивное сопротивление нагрузки, Ом
    t_kz1: float           # Время отключения первого КЗ, с
    t_bp: Optional[float] = None   # Время бестоковой паузы, с
    t_kz2: Optional[float] = None  # Время отключения второго КЗ, с


class GraphicalMethodCT:
    """
    Класс для расчета времени до насыщения ТТ графическим методом
    по ГОСТ Р 71879-2024 раздел 5.2
    """

    def __init__(self, tt_params: TTParameters, fault_params: FaultParameters):
        self.tt = tt_params
        self.fault = fault_params
        self.omega = 314.0  # рад/с для 50 Гц

        # Автоматически установить Kpr_nom для классов PR
        if self.tt.accuracy_class in ["5PR", "10PR"] and self.tt.Kpr_nom is None:
            self.tt.Kpr_nom = 1.0

        # Преобразовать L2 в X2 если нужно
        self.X2 = self.omega * self.tt.L2

        # Вычислить sin из cos
        self.sin_phi_h_nom = np.sqrt(1 - self.tt.cos_phi_h_nom**2)

        # Рассчитать базовые параметры A и Ts
        self.A = self._calculate_A()
        self.Ts = self._calculate_Ts()

    def _calculate_A(self) -> float:
        """Расчет параметра режима A (формула 4)"""
        numerator = (self.tt.I1_nom * self.tt.K_nom * self.tt.Kpr_nom *
                    np.sqrt((self.tt.R2 + self.tt.Zh_nom * self.tt.cos_phi_h_nom)**2 +
                           (self.X2 + self.tt.Zh_nom * self.sin_phi_h_nom)**2))

        denominator = (self.fault.I_kz *
                      np.sqrt((self.tt.R2 + self.fault.Rh_fact)**2 +
                             (self.X2 + self.fault.Xh_fact)**2))

        return numerator / denominator

    def _calculate_Ts(self) -> float:
        """Расчет фактической постоянной времени Ts (формула 5)"""
        return (self.tt.Ts_nom *
                (self.tt.R2 + self.tt.Zh_nom * self.tt.cos_phi_h_nom) /
                (self.tt.R2 + self.fault.Rh_fact))

    def calculate_kpr_first(self, t: np.ndarray, phi_kz_rad: float) -> np.ndarray:
        """
        Расчет K'pr(t) для первого КЗ (формула 12)

        Args:
            t: массив времени, с
            phi_kz_rad: начальная фаза КЗ, радианы

        Returns:
            массив значений K'pr(t)
        """
        Ta = self.fault.Ta_ekv
        Ts = self.Ts
        omega = self.omega

        coeff = (omega * Ta * Ts) / (Ta - Ts)
        exp_term = np.exp(-t / Ta) - np.exp(-t / Ts)

        Kpr = (coeff * exp_term * np.cos(phi_kz_rad) +
               np.sin(phi_kz_rad) * np.exp(-t / Ts) -
               np.sin(omega * t + phi_kz_rad))

        return Kpr

    def calculate_kpr_max(self, t_kz1: float, phi_kz_rad: float) -> float:
        """
        Расчет максимального значения Kpr.max(tkz1) для формулы (14)

        Args:
            t_kz1: время отключения первого КЗ, с
            phi_kz_rad: начальная фаза КЗ, радианы

        Returns:
            Kpr_max с учетом ограничения A
        """
        t_array = np.linspace(0, t_kz1, 10000)
        Kpr_array = self.calculate_kpr_first(t_array, phi_kz_rad)
        Kpr_max = np.max(Kpr_array)

        # Применить ограничение (формула 14)
        if Kpr_max > self.A:
            Kpr_max = self.A

        return Kpr_max

    def calculate_kpr_at_t2(self, phi_kz_rad: float) -> float:
        """
        Расчет Kpr(t2) для начала второго КЗ (формула 14)

        Args:
            phi_kz_rad: начальная фаза КЗ, радианы

        Returns:
            значение Kpr(t2)
        """
        Kpr_max = self.calculate_kpr_max(self.fault.t_kz1, phi_kz_rad)
        Kpr_t2 = Kpr_max * np.exp(- (self.fault.t_bp - self.fault.t_kz1) / self.Ts)
        return Kpr_t2

    def calculate_kpr_second(self, t: np.ndarray, Kpr_t2: float,
                            phi_kz_rad: float) -> np.ndarray:
        """
        Расчет K''pr(t) для второго КЗ (формула 13)

        Args:
            t: массив времени относительно t2, с
            Kpr_t2: значение Kpr в момент t2
            phi_kz_rad: начальная фаза КЗ, радианы

        Returns:
            массив значений K''pr(t)
        """
        Ta = self.fault.Ta_ekv
        Ts = self.Ts
        omega = self.omega

        coeff = (omega * Ta * Ts) / (Ta - Ts)
        exp_term = np.exp(-t / Ta) - np.exp(-t / Ts)

        Kpr = (Kpr_t2 +
               coeff * exp_term * np.cos(phi_kz_rad) +
               np.sin(phi_kz_rad) * np.exp(-t / Ts) -
               np.sin(omega * t + phi_kz_rad))

        return Kpr

    def find_saturation_time(self, t_array: np.ndarray, Kpr_array: np.ndarray) -> Optional[float]:
        """
        Поиск времени до насыщения из условия Kpr(t_nas) = A*(1-Kr) (формула 15)

        Args:
            t_array: массив времени, с
            Kpr_array: массив значений Kpr

        Returns:
            время до насыщения в мс или None
        """
        threshold = self.A * (1 - self.tt.Kr)

        # Найти первое пересечение порога
        mask = Kpr_array >= threshold

        if np.any(mask):
            idx = np.argmax(mask)
            t_nas = t_array[idx] * 1000  # Перевести в мс
            return t_nas

        return None

    def find_minimum_saturation_time_first(self, phi_start: int = 0,
                                          phi_end: int = 90,
                                          phi_step: int = 1) -> Dict:
        """
        Поиск минимального времени до насыщения для первого КЗ
        перебором фаз φkz ∈ [0°, 90°]

        Returns:
            dict с результатами
        """
        min_t_nas = float('inf')
        optimal_phi = None
        all_results = []

        t_array = np.linspace(0, self.fault.t_kz1, 10000)

        for phi_deg in range(phi_start, phi_end + 1, phi_step):
            phi_rad = np.deg2rad(phi_deg)

            # Рассчитать Kpr(t) для этой фазы
            Kpr_array = self.calculate_kpr_first(t_array, phi_rad)

            # Найти время до насыщения
            t_nas = self.find_saturation_time(t_array, Kpr_array)

            all_results.append({
                'phi_deg': phi_deg,
                't_nas_ms': t_nas
            })

            # Проверить минимум
            if t_nas is not None and t_nas < min_t_nas:
                min_t_nas = t_nas
                optimal_phi = phi_deg

        return {
            't_nas_min': min_t_nas if min_t_nas != float('inf') else None,
            'phi_optimal': optimal_phi,
            'all_results': all_results,
            'saturation_occurs': min_t_nas != float('inf')
        }

    def find_minimum_saturation_time_second(self, phi_start: int = 0,
                                           phi_end: int = 90,
                                           phi_step: int = 1) -> Dict:
        """
        Поиск минимального времени до насыщения для второго КЗ

        Returns:
            dict с результатами
        """
        if self.fault.t_bp is None or self.fault.t_kz2 is None:
            raise ValueError("Параметры АПВ не заданы")

        min_t_nas = float('inf')
        optimal_phi = None
        optimal_Kpr_t2 = None
        all_results = []

        t_array = np.linspace(0, self.fault.t_kz2, 10000)

        for phi_deg in range(phi_start, phi_end + 1, phi_step):
            phi_rad = np.deg2rad(phi_deg)

            # Рассчитать Kpr(t2) (формула 14)
            Kpr_t2 = self.calculate_kpr_at_t2(phi_rad)

            # Рассчитать Kpr(t) для второго КЗ (формула 13)
            Kpr_array = self.calculate_kpr_second(t_array, Kpr_t2, phi_rad)

            # Найти время до насыщения
            t_nas = self.find_saturation_time(t_array, Kpr_array)

            all_results.append({
                'phi_deg': phi_deg,
                't_nas_ms': t_nas,
                'Kpr_t2': Kpr_t2
            })

            # Проверить минимум
            if t_nas is not None and t_nas < min_t_nas:
                min_t_nas = t_nas
                optimal_phi = phi_deg
                optimal_Kpr_t2 = Kpr_t2

        return {
            't_nas_min': min_t_nas if min_t_nas != float('inf') else None,
            'phi_optimal': optimal_phi,
            'Kpr_t2': optimal_Kpr_t2,
            'all_results': all_results,
            'saturation_occurs': min_t_nas != float('inf')
        }

    def plot_kpr_curves(self, t_max: float = 0.5, save_path: Optional[str] = None):
        """
        Построение графиков K'pr(t) и K''pr(t) с учетом и без АПВ
        Графики идут от 0 до 0.5 с согласно методичке

        Args:
            t_max: максимальное время для графика, с (по умолчанию 0.5)
            save_path: путь для сохранения графика
        """
        # Расчет для первого КЗ
        result1 = self.find_minimum_saturation_time_first(phi_step=1)

        if not result1['saturation_occurs']:
            print("Насыщение в первом КЗ не наступает")
            return

        phi_opt1_rad = np.deg2rad(result1['phi_optimal'])
        threshold = self.A * (1 - self.tt.Kr)

        # Проверить наличие параметров АПВ
        has_apv = (self.fault.t_bp is not None and self.fault.t_kz2 is not None)

        # Создать фигуру
        if has_apv:
            fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))
        else:
            fig, ax1 = plt.subplots(1, 1, figsize=(10, 6))

        # График для первого КЗ
        t1_array = np.linspace(0, min(t_max, self.fault.t_kz1), 10000)
        Kpr1_array = self.calculate_kpr_first(t1_array, phi_opt1_rad)

        ax1.plot(t1_array * 1000, Kpr1_array, 'b-', linewidth=2, label="K'pr(t)")
        ax1.axhline(y=threshold, color='r', linestyle='--', linewidth=1.5,
                   label=f'A·(1-Kr) = {threshold:.3f}')
        ax1.grid(True, alpha=0.3, linestyle='--')
        ax1.set_xlabel('Время, мс', fontsize=12)
        ax1.set_ylabel('Kpr', fontsize=12)
        ax1.set_title(f"Первое КЗ (без АПВ)\nφкз = {result1['phi_optimal']}°",
                     fontsize=13, fontweight='bold')
        ax1.set_xlim(0, t_max * 1000)

        # Отметить точку насыщения
        if result1['t_nas_min'] is not None:
            ax1.plot(result1['t_nas_min'], threshold, 'ro', markersize=10,
                    label=f"t'нас = {result1['t_nas_min']:.2f} мс", zorder=5)
            ax1.axvline(x=result1['t_nas_min'], color='orange', linestyle=':',
                       alpha=0.7, linewidth=1.5)

        ax1.legend(fontsize=11, loc='best')
        ax1.set_ylim(0, self.A * (1 - self.tt.Kr) * 1.5)

        # График для второго КЗ (если есть АПВ)
        if has_apv:
            result2 = self.find_minimum_saturation_time_second(phi_step=1)

            if result2['saturation_occurs']:
                phi_opt2_rad = np.deg2rad(result2['phi_optimal'])
                Kpr_t2 = result2['Kpr_t2']

                t2_array = np.linspace(0, min(t_max, self.fault.t_kz2), 10000)
                Kpr2_array = self.calculate_kpr_second(t2_array, Kpr_t2, phi_opt2_rad)

                ax2.plot(t2_array * 1000, Kpr2_array, 'b-', linewidth=2, label="K''pr(t)")
                ax2.axhline(y=threshold, color='r', linestyle='--', linewidth=1.5,
                           label=f'A·(1-Kr) = {threshold:.3f}')
                ax2.axhline(y=Kpr_t2, color='green', linestyle=':', linewidth=1.5,
                           label=f'Kpr(t2) = {Kpr_t2:.3f}')
                ax2.grid(True, alpha=0.3, linestyle='--')
                ax2.set_xlabel('Время от начала второго КЗ, мс', fontsize=12)
                ax2.set_ylabel('Kpr', fontsize=12)
                ax2.set_title(f"Второе КЗ (с АПВ)\nφкз = {result2['phi_optimal']}°, "
                            f"tбп = {self.fault.t_bp*1000:.0f} мс",
                             fontsize=13, fontweight='bold')
                ax2.set_xlim(0, t_max * 1000)

                # Отметить точку насыщения
                if result2['t_nas_min'] is not None:
                    ax2.plot(result2['t_nas_min'], threshold, 'ro', markersize=10,
                            label=f"t''нас = {result2['t_nas_min']:.2f} мс", zorder=5)
                    ax2.axvline(x=result2['t_nas_min'], color='orange', linestyle=':',
                               alpha=0.7, linewidth=1.5)

                ax2.legend(fontsize=11, loc='best')
                ax2.set_ylim(0, self.A * (1 - self.tt.Kr) * 1.5)
            else:
                ax2.text(0.5, 0.5, 'Насыщение во втором КЗ\nне наступает',
                        ha='center', va='center', transform=ax2.transAxes,
                        fontsize=14, fontweight='bold')

        # Общий заголовок
        fig.suptitle(f'Графический метод определения времени до насыщения ТТ\n'
                    f'Класс точности: {self.tt.accuracy_class}, A = {self.A:.3f}, '
                    f'Ts = {self.Ts:.4f} с',
                    fontsize=14, fontweight='bold', y=0.98)

        plt.tight_layout(rect=[0, 0, 1, 0.95])

        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"График сохранен: {save_path}")

        plt.show()

    def plot_tnas_vs_phase(self, save_path: Optional[str] = None):
        """
        График зависимости времени до насыщения от начальной фазы φкз

        Args:
            save_path: путь для сохранения графика
        """
        # Расчет для первого КЗ
        result1 = self.find_minimum_saturation_time_first(phi_step=1)

        phases1 = [r['phi_deg'] for r in result1['all_results']]
        t_nas1 = [r['t_nas_ms'] if r['t_nas_ms'] is not None else np.nan
                  for r in result1['all_results']]

        # Проверить наличие АПВ
        has_apv = (self.fault.t_bp is not None and self.fault.t_kz2 is not None)

        if has_apv:
            result2 = self.find_minimum_saturation_time_second(phi_step=1)
            phases2 = [r['phi_deg'] for r in result2['all_results']]
            t_nas2 = [r['t_nas_ms'] if r['t_nas_ms'] is not None else np.nan
                      for r in result2['all_results']]

            fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))
        else:
            fig, ax1 = plt.subplots(1, 1, figsize=(10, 6))

        # График для первого КЗ
        ax1.plot(phases1, t_nas1, 'b-', linewidth=2)
        if result1['phi_optimal'] is not None:
            ax1.plot(result1['phi_optimal'], result1['t_nas_min'],
                    'ro', markersize=12,
                    label=f"Минимум: {result1['t_nas_min']:.2f} мс\nпри φ = {result1['phi_optimal']}°")
        ax1.grid(True, alpha=0.3)
        ax1.set_xlabel('Начальная фаза φкз, градусы', fontsize=12)
        ax1.set_ylabel("Время до насыщения t'нас, мс", fontsize=12)
        ax1.set_title('Первое КЗ (без АПВ)', fontsize=13, fontweight='bold')
        ax1.legend(fontsize=11)
        ax1.set_xlim(0, 90)

        # График для второго КЗ
        if has_apv:
            ax2.plot(phases2, t_nas2, 'b-', linewidth=2)
            if result2['phi_optimal'] is not None:
                ax2.plot(result2['phi_optimal'], result2['t_nas_min'],
                        'ro', markersize=12,
                        label=f"Минимум: {result2['t_nas_min']:.2f} мс\nпри φ = {result2['phi_optimal']}°")
            ax2.grid(True, alpha=0.3)
            ax2.set_xlabel('Начальная фаза φкз, градусы', fontsize=12)
            ax2.set_ylabel("Время до насыщения t''нас, мс", fontsize=12)
            ax2.set_title('Второе КЗ (с АПВ)', fontsize=13, fontweight='bold')
            ax2.legend(fontsize=11)
            ax2.set_xlim(0, 90)

        fig.suptitle('Зависимость времени до насыщения от начальной фазы тока КЗ',
                    fontsize=14, fontweight='bold')

        plt.tight_layout()

        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"График сохранен: {save_path}")

        plt.show()

    def print_results(self):
        """Вывод результатов расчета"""
        print("=" * 70)
        print("РЕЗУЛЬТАТЫ РАСЧЕТА ВРЕМЕНИ ДО НАСЫЩЕНИЯ ТТ")
        print("Графический метод по паспортным данным (ГОСТ Р 71879-2024)")
        print("=" * 70)
        print(f"\nПараметры ТТ:")
        print(f"  Класс точности: {self.tt.accuracy_class}")
        print(f"  Номинальный ток: {self.tt.I1_nom}/{self.tt.I2_nom} А")
        print(f"  Номинальная кратность: {self.tt.K_nom}")
        print(f"  Kr: {self.tt.Kr}")

        print(f"\nПромежуточные параметры:")
        print(f"  A = {self.A:.4f}")
        print(f"  Ts = {self.Ts:.4f} с")
        print(f"  A·(1-Kr) = {self.A * (1 - self.tt.Kr):.4f}")

        print(f"\nПараметры КЗ:")
        print(f"  Ток КЗ: {self.fault.I_kz:.1f} А")
        print(f"  Ta.экв: {self.fault.Ta_ekv:.3f} с")
        print(f"  Время откл. 1-го КЗ: {self.fault.t_kz1*1000:.1f} мс")

        # Расчет для первого КЗ
        result1 = self.find_minimum_saturation_time_first(phi_step=1)

        print(f"\n{'─'*70}")
        print("ПЕРВОЕ КЗ (БЕЗ АПВ):")
        print(f"{'─'*70}")
        if result1['saturation_occurs']:
            print(f"  ✓ Насыщение наступает")
            print(f"  Минимальное время до насыщения: t'нас = {result1['t_nas_min']:.2f} мс")
            print(f"  Критическая фаза: φкз = {result1['phi_optimal']}°")
        else:
            print(f"  ✗ Насыщение НЕ наступает")

        # Расчет для второго КЗ (если есть АПВ)
        if self.fault.t_bp is not None and self.fault.t_kz2 is not None:
            result2 = self.find_minimum_saturation_time_second(phi_step=1)

            print(f"\n{'─'*70}")
            print(f"ВТОРОЕ КЗ (С АПВ):")
            print(f"{'─'*70}")
            print(f"  Время бестоковой паузы: {self.fault.t_bp*1000:.1f} мс")
            print(f"  Время откл. 2-го КЗ: {self.fault.t_kz2*1000:.1f} мс")

            if result2['saturation_occurs']:
                print(f"  ✓ Насыщение наступает")
                print(f"  Минимальное время до насыщения: t''нас = {result2['t_nas_min']:.2f} мс")
                print(f"  Критическая фаза: φкз = {result2['phi_optimal']}°")
                print(f"  Kpr(t2) = {result2['Kpr_t2']:.4f}")
            else:
                print(f"  ✗ Насыщение НЕ наступает")

        print("=" * 70)


# Legacy wrapper functions for GUI compatibility


# Legacy wrapper functions for GUI compatibility

def calculate_graphical_method_full(A, K_r, Ts, T_a, apv_params=None):
    """
    Legacy wrapper for graphical calculation - adapts new GraphicalMethodCT class to work with existing GUI
    """
    # We need to construct TTParameters and FaultParameters from the legacy parameters
    # This is a bit of reverse engineering since we only have the calculated A and Ts
    # For GUI compatibility, we'll create dummy objects and override the calculated values

    # Create dummy parameters (these won't be used for calculations since we override A and Ts)
    tt_params = TTParameters(
        I1_nom=1000, I2_nom=1, R2=1, L2=0.001,
        Zh_nom=1, K_nom=10, Ts_nom=0.5, Kr=K_r,
        cos_phi_h_nom=0.8, accuracy_class="10PR", Kpr_nom=1
    )

    # Create fault parameters
    fault_params = FaultParameters(
        I_kz=10000, Ta_ekv=T_a, Rh_fact=1, Xh_fact=0, t_kz1=0.1
    )

    # Add APV parameters if available
    if apv_params:
        fault_params.t_bp = apv_params.get('t_bp')
        fault_params.t_kz2 = apv_params.get('t_kz1')  # GUI uses t_kz1 for both

    # Create calculator and override calculated A and Ts
    calc = GraphicalMethodCT(tt_params, fault_params)
    calc.A = A
    calc.Ts = Ts

    # Run first fault calculation
    result1 = calc.find_minimum_saturation_time_first(phi_step=1)

    results = {
        'first_fault': {
            't_nac': result1['t_nas_min'] / 1000 if result1['t_nas_min'] is not None else None,
            'critical_phi': result1['phi_optimal']
        }
    }

    # Run second fault calculation if APV parameters provided
    if apv_params and 't_bp' in apv_params and 't_kz1' in apv_params:
        result2 = calc.find_minimum_saturation_time_second(phi_step=1)

        results['second_fault'] = {
            't_nac2': result2['t_nas_min'] / 1000 if result2['t_nas_min'] is not None else None,
            'critical_phi2': result2['phi_optimal'],
            'k_pr_max': None,  # Not directly available
            'k_pr_t2': result2['Kpr_t2'],
            't2': apv_params['t_bp']
        }

    return results


# Keep old function stubs for compatibility (they now return None since they're not used)
def K_pr_first_kz(t, Ts, T_a_ekv, phi_kz):
    return None

def find_saturation_time(Kpr_array, threshold, t_array):
    return None

def calculate_graphical_first_fault(A, K_r, Ts, T_a, t_kz1=None, phi_range=None):
    return {'t_nac': None, 'critical_phi': None}

def calculate_graphical_second_fault(A, K_r, Ts, T_a, k_pr_max_t_kz1, t_bp, t_kz1, phi_range=None):
    return {'t_nac2': None, 'k_pr_t2': None, 't2': None, 'critical_phi2': None}

def get_graphical_plot_data(A, K_r, Ts, T_a, critical_phi, fault_type="first", t2=None, k_pr_t2=None, critical_phi2=None):
    return {'t_vals': None, 'k_pr_vals': None, 'target': A*(1-K_r), 'label': None}


# Example usage (can be removed when integrating with main application)
if __name__ == "__main__":
    # Example parameters as in the usage comment
    tt_params = TTParameters(
        I1_nom=2000.0,
        I2_nom=1.0,
        R2=6.95,
        L2=0.00182,
        Zh_nom=20.0,
        K_nom=40.0,
        Ts_nom=0.507,
        Kr=0.085,
        cos_phi_h_nom=0.8,
        accuracy_class="10PR"
    )

    fault_params = FaultParameters(
        I_kz=26900.0,
        Ta_ekv=0.180,
        Rh_fact=12.6,
        Xh_fact=0.0,
        t_kz1=0.1,
        t_bp=1.1,
        t_kz2=0.1
    )

    # Create and use calculator
    calc = GraphicalMethodCT(tt_params, fault_params)
    calc.print_results()
    calc.plot_kpr_curves()
    calc.plot_tnas_vs_phase()

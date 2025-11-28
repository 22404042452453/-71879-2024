import numpy as np
import matplotlib.pyplot as plt

# Настройка для кириллицы
plt.rcParams['font.family'] = 'DejaVu Sans'
plt.rcParams['axes.unicode_minus'] = False

# ============================================================================
# ИСХОДНЫЕ ДАННЫЕ ИЗ ПРИМЕРА Б.2.1
# ============================================================================

I1_nom = 2000.0
I2_nom = 1.0
R2 = 6.96  # ВАЖНО: в примере 6.96 Ом!
L2 = 0.00182  # Гн
X2 = 314 * L2  # = 0.57148 Ом
Zh_nom = 20.0
K_nom = 40.0
cos_phi_h_nom = 0.8
sin_phi_h_nom = 0.6
Ts_nom = 0.507
Kr = 0.085
Kpr_nom = 1.0

omega = 314.0

# Параметры трехфазного КЗ
I_kz_3ph = 23145.0
Ta_ekv_3ph = 0.128
Rh_fact_3ph = 6.3
Xh_fact = 0.0

# Параметры однофазного КЗ
I_kz_1ph = 26900.0
Ta_ekv_1ph = 0.180
Rh_fact_1ph = 12.6

# Параметры АПВ
t_kz1 = 0.1  # с
t_bp = 1.1   # с
t_kz2 = 0.1  # с
t2 = t_kz1 + t_bp  # = 1.1 с

# ============================================================================
# РАСЧЕТ ПАРАМЕТРОВ A И Ts
# ============================================================================

def calculate_A_and_Ts(I_kz, Rh_fact):
    """Расчет параметров A и Ts"""
    numerator = I1_nom * K_nom * Kpr_nom * np.sqrt(
        (R2 + Zh_nom * cos_phi_h_nom)**2 + (X2 + Zh_nom * sin_phi_h_nom)**2
    )
    denominator = I_kz * np.sqrt((R2 + Rh_fact)**2 + (X2 + Xh_fact)**2)
    A = numerator / denominator
    
    Ts = Ts_nom * (R2 + Zh_nom * cos_phi_h_nom) / (R2 + Rh_fact)
    
    return A, Ts

# Для трехфазного КЗ
A_3ph, Ts_3ph = calculate_A_and_Ts(I_kz_3ph, Rh_fact_3ph)

# Для однофазного КЗ
A_1ph, Ts_1ph = calculate_A_and_Ts(I_kz_1ph, Rh_fact_1ph)

print("="*70)
print("ПАРАМЕТРЫ РАСЧЕТА")
print("="*70)
print(f"\nТРЕХФАЗНОЕ КЗ:")
print(f"  I_кз = {I_kz_3ph:.0f} А")
print(f"  Ta_экв = {Ta_ekv_3ph:.3f} с")
print(f"  Rh_факт = {Rh_fact_3ph:.1f} Ом")
print(f"  A(3) = {A_3ph:.4f}")
print(f"  Ts(3) = {Ts_3ph:.4f} с")
print(f"  A·(1-Kr) = {A_3ph * (1 - Kr):.4f}")

print(f"\nОДНОФАЗНОЕ КЗ:")
print(f"  I_кз = {I_kz_1ph:.0f} А")
print(f"  Ta_экв = {Ta_ekv_1ph:.3f} с")
print(f"  Rh_факт = {Rh_fact_1ph:.1f} Ом")
print(f"  A(1) = {A_1ph:.4f}")
print(f"  Ts(1) = {Ts_1ph:.4f} с")
print(f"  A·(1-Kr) = {A_1ph * (1 - Kr):.4f}")

# ============================================================================
# ФОРМУЛА (12) - K'pr(t) ДЛЯ ПЕРВОГО КЗ
# ============================================================================

def calc_kpr_first(t, Ta_ekv, Ts, phi_kz_rad):
    """
    Расчет K'pr(t) для первого КЗ (формула 12)
    """
    coeff = (omega * Ta_ekv * Ts) / (Ta_ekv - Ts)
    exp_term = np.exp(-t / Ta_ekv) - np.exp(-t / Ts)
    
    Kpr = (coeff * exp_term * np.cos(phi_kz_rad) + 
           np.sin(phi_kz_rad) * np.exp(-t / Ts) - 
           np.sin(omega * t + phi_kz_rad))
    
    return Kpr

# ============================================================================
# ФОРМУЛА (14) - Kpr(t2) ДЛЯ ВТОРОГО КЗ
# ============================================================================

def calc_kpr_max_first_kz(t_kz1, Ta_ekv, Ts, phi_kz_rad, A):
    """
    Расчет Kpr_max(t_kz1) для формулы (14)
    """
    t_array = np.linspace(0, t_kz1, 3000)
    Kpr_array = calc_kpr_first(t_array, Ta_ekv, Ts, phi_kz_rad)
    Kpr_max = np.max(Kpr_array)
    
    # Применить ограничение
    if Kpr_max > A:
        Kpr_max = A
    
    return Kpr_max

def calc_kpr_at_t2(t_kz1, t_bp, Ta_ekv, Ts, phi_kz_rad, A):
    """
    Расчет Kpr(t2) по формуле (14)
    """
    Kpr_max = calc_kpr_max_first_kz(t_kz1, Ta_ekv, Ts, phi_kz_rad, A)
    Kpr_t2 = Kpr_max * np.exp(-((t_bp+t_kz1) -t_kz2) / Ts)
    return Kpr_t2, Kpr_max

# ============================================================================
# ФОРМУЛА (13) - K''pr(t) ДЛЯ ВТОРОГО КЗ
# ============================================================================

def calc_kpr_second(t, Kpr_t2, Ta_ekv, Ts, phi_kz_rad):
    """
    Расчет K''pr(t) для второго КЗ (формула 13)
    t - время относительно начала второго КЗ
    """
    coeff = (omega * Ta_ekv * Ts) / (Ta_ekv - Ts)
    exp_term = np.exp(-t / Ta_ekv) - np.exp(-t / Ts)
    
    Kpr = (Kpr_t2 + 
           coeff * exp_term * np.cos(phi_kz_rad) + 
           np.sin(phi_kz_rad) * np.exp(-t / Ts) - 
           np.sin(omega * t + phi_kz_rad))
    
    return Kpr

# ============================================================================
# ПОИСК ВРЕМЕНИ ДО НАСЫЩЕНИЯ (ФОРМУЛА 15)
# ============================================================================

def find_saturation_time(t_array, Kpr_array, threshold):
    """
    Поиск времени до насыщения: Kpr(t_nas) = A·(1-Kr)
    """
    mask = Kpr_array >= threshold
    
    if np.any(mask):
        idx = np.argmax(mask)
        t_nas = t_array[idx] * 1000  # мс
        return t_nas, idx
    
    return None, None

# ============================================================================
# РАСЧЕТ ДЛЯ ПЕРВОГО КЗ
# ============================================================================

print("\n" + "="*70)
print("РЕЗУЛЬТАТЫ ДЛЯ ПЕРВОГО КЗ")
print("="*70)

# Трехфазное КЗ при φ = 10°
phi_3ph_deg = 10
phi_3ph_rad = np.deg2rad(phi_3ph_deg)
threshold_3ph = A_3ph * (1 - Kr)

t_array_3ph = np.linspace(0, 0.05, 10000)  # До 50 мс
Kpr_array_3ph = calc_kpr_first(t_array_3ph, Ta_ekv_3ph, Ts_3ph, phi_3ph_rad)
t_nas_3ph, idx_3ph = find_saturation_time(t_array_3ph, Kpr_array_3ph, threshold_3ph)

print(f"\nТРЕХФАЗНОЕ КЗ (φ = {phi_3ph_deg}°):")
if t_nas_3ph:
    print(f"  t'нас = {t_nas_3ph:.1f} мс (ожидается ~25.5 мс)")
    print(f"  Kpr в точке насыщения = {Kpr_array_3ph[idx_3ph]:.4f}")
else:
    print(f"  Насыщение не наступает")

# Однофазное КЗ при φ = 30°
phi_1ph_deg = 30
phi_1ph_rad = np.deg2rad(phi_1ph_deg)
threshold_1ph = A_1ph * (1 - Kr)

t_array_1ph = np.linspace(0, 0.035, 10000)  # До 35 мс
Kpr_array_1ph = calc_kpr_first(t_array_1ph, Ta_ekv_1ph, Ts_1ph, phi_1ph_rad)
t_nas_1ph, idx_1ph = find_saturation_time(t_array_1ph, Kpr_array_1ph, threshold_1ph)

print(f"\nОДНОФАЗНОЕ КЗ (φ = {phi_1ph_deg}°):")
if t_nas_1ph:
    print(f"  t'нас = {t_nas_1ph:.1f} мс (ожидается ~10.0 мс)")
    print(f"  Kpr в точке насыщения = {Kpr_array_1ph[idx_1ph]:.4f}")
else:
    print(f"  Насыщение не наступает")

# ============================================================================
# РАСЧЕТ ДЛЯ ВТОРОГО КЗ (С АПВ)
# ============================================================================

print("\n" + "="*70)
print("РЕЗУЛЬТАТЫ ДЛЯ ВТОРОГО КЗ (С АПВ)")
print("="*70)
print(f"\nВремя бестоковой паузы: {t_bp*1000:.0f} мс")
print(f"Время возникновения второго КЗ: t2 = {t2*1000:.0f} мс")

# Трехфазное КЗ при φ = 30° (для второго КЗ)
phi_3ph_2nd_deg = 30
phi_3ph_2nd_rad = np.deg2rad(phi_3ph_2nd_deg)

Kpr_t2_3ph, Kpr_max_3ph = calc_kpr_at_t2(t_kz1, t_bp, Ta_ekv_3ph, Ts_3ph, 
                                          phi_3ph_2nd_rad, A_3ph)

print(f"\nТРЕХФАЗНОЕ КЗ (φ = {phi_3ph_2nd_deg}°):")
print(f"  Kpr_max(t_kz1) = {Kpr_max_3ph:.4f}")
print(f"  Kpr(t2) = {Kpr_t2_3ph:.4f}")

t_array_3ph_2nd = np.linspace(0, 0.035, 10000)
Kpr_array_3ph_2nd = calc_kpr_second(t_array_3ph_2nd, Kpr_t2_3ph, Ta_ekv_3ph, 
                                     Ts_3ph, phi_3ph_2nd_rad)
t_nas_3ph_2nd, idx_3ph_2nd = find_saturation_time(t_array_3ph_2nd, 
                                                   Kpr_array_3ph_2nd, threshold_3ph)

if t_nas_3ph_2nd:
    print(f"  t''нас = {t_nas_3ph_2nd:.1f} мс (ожидается ~10.9 мс)")
    print(f"  Kpr в точке насыщения = {Kpr_array_3ph_2nd[idx_3ph_2nd]:.4f}")
else:
    print(f"  Насыщение не наступает")

# Однофазное КЗ при φ = 40° (для второго КЗ)
phi_1ph_2nd_deg = 40
phi_1ph_2nd_rad = np.deg2rad(phi_1ph_2nd_deg)

Kpr_t2_1ph, Kpr_max_1ph = calc_kpr_at_t2(t_kz1, t_bp, Ta_ekv_1ph, Ts_1ph, 
                                          phi_1ph_2nd_rad, A_1ph)

print(f"\nОДНОФАЗНОЕ КЗ (φ = {phi_1ph_2nd_deg}°):")
print(f"  Kpr_max(t_kz1) = {Kpr_max_1ph:.4f}")
print(f"  Kpr(t2) = {Kpr_t2_1ph:.4f}")

t_array_1ph_2nd = np.linspace(0, 0.035, 10000)
Kpr_array_1ph_2nd = calc_kpr_second(t_array_1ph_2nd, Kpr_t2_1ph, Ta_ekv_1ph, 
                                     Ts_1ph, phi_1ph_2nd_rad)
t_nas_1ph_2nd, idx_1ph_2nd = find_saturation_time(t_array_1ph_2nd, 
                                                   Kpr_array_1ph_2nd, threshold_1ph)

if t_nas_1ph_2nd:
    print(f"  t''нас = {t_nas_1ph_2nd:.1f} мс (ожидается ~8.6 мс)")
    print(f"  Kpr в точке насыщения = {Kpr_array_1ph_2nd[idx_1ph_2nd]:.4f}")
else:
    print(f"  Насыщение не наступает")

# ============================================================================
# ПОСТРОЕНИЕ ГРАФИКОВ
# ============================================================================

fig, axes = plt.subplots(2, 2, figsize=(16, 12))

# График 1: Первое КЗ - Трехфазное
ax1 = axes[0, 0]
ax1.plot(t_array_3ph * 1000, Kpr_array_3ph, 'b-', linewidth=2, 
         label=f"K'п.р.(t), φ={phi_3ph_deg}°")
ax1.axhline(y=threshold_3ph, color='r', linestyle='--', linewidth=1.5,
           label=f'A·(1-Kr) = {threshold_3ph:.3f}')
if t_nas_3ph:
    ax1.plot(t_nas_3ph, threshold_3ph, 'ro', markersize=10,
            label=f"t'нас = {t_nas_3ph:.1f} мс", zorder=5)
    ax1.axvline(x=t_nas_3ph, color='orange', linestyle=':', alpha=0.7, linewidth=1.5)
ax1.grid(True, alpha=0.3, linestyle='--')
ax1.set_xlabel('Время, мс', fontsize=11)
ax1.set_ylabel('Kпр', fontsize=11)
ax1.set_title('Первое трехфазное КЗ (БЕЗ АПВ)', fontsize=12, fontweight='bold')
ax1.legend(fontsize=10)
ax1.set_xlim(0, 50)
ax1.set_ylim(bottom=0)

# График 2: Первое КЗ - Однофазное
ax2 = axes[0, 1]
ax2.plot(t_array_1ph * 1000, Kpr_array_1ph, 'b-', linewidth=2,
         label=f"K'п.р.(t), φ={phi_1ph_deg}°")
ax2.axhline(y=threshold_1ph, color='r', linestyle='--', linewidth=1.5,
           label=f'A·(1-Kr) = {threshold_1ph:.3f}')
if t_nas_1ph:
    ax2.plot(t_nas_1ph, threshold_1ph, 'ro', markersize=10,
            label=f"t'нас = {t_nas_1ph:.1f} мс", zorder=5)
    ax2.axvline(x=t_nas_1ph, color='orange', linestyle=':', alpha=0.7, linewidth=1.5)
ax2.grid(True, alpha=0.3, linestyle='--')
ax2.set_xlabel('Время, мс', fontsize=11)
ax2.set_ylabel('Kпр', fontsize=11)
ax2.set_title('Первое однофазное КЗ (БЕЗ АПВ)', fontsize=12, fontweight='bold')
ax2.legend(fontsize=10)
ax2.set_xlim(0, 35)
ax2.set_ylim(bottom=0)

# График 3: Второе КЗ - Трехфазное
ax3 = axes[1, 0]
ax3.plot(t_array_3ph_2nd * 1000, Kpr_array_3ph_2nd, 'b-', linewidth=2,
         label=f"K''п.р.(t), φ={phi_3ph_2nd_deg}°")
ax3.axhline(y=threshold_3ph, color='r', linestyle='--', linewidth=1.5,
           label=f'A·(1-Kr) = {threshold_3ph:.3f}')
ax3.axhline(y=Kpr_t2_3ph, color='green', linestyle=':', linewidth=1.5,
           label=f'Kпр(t2) = {Kpr_t2_3ph:.3f}')
if t_nas_3ph_2nd:
    ax3.plot(t_nas_3ph_2nd, threshold_3ph, 'ro', markersize=10,
            label=f"t''нас = {t_nas_3ph_2nd:.1f} мс", zorder=5)
    ax3.axvline(x=t_nas_3ph_2nd, color='orange', linestyle=':', alpha=0.7, linewidth=1.5)
ax3.grid(True, alpha=0.3, linestyle='--')
ax3.set_xlabel('Время от начала второго КЗ, мс', fontsize=11)
ax3.set_ylabel('Kпр', fontsize=11)
ax3.set_title(f'Второе трехфазное КЗ (С АПВ, tбп={t_bp*1000:.0f} мс)', 
             fontsize=12, fontweight='bold')
ax3.legend(fontsize=10)
ax3.set_xlim(0, 35)
ax3.set_ylim(bottom=0)

# График 4: Второе КЗ - Однофазное
ax4 = axes[1, 1]
ax4.plot(t_array_1ph_2nd * 1000, Kpr_array_1ph_2nd, 'b-', linewidth=2,
         label=f"K''п.р.(t), φ={phi_1ph_2nd_deg}°")
ax4.axhline(y=threshold_1ph, color='r', linestyle='--', linewidth=1.5,
           label=f'A·(1-Kr) = {threshold_1ph:.3f}')
ax4.axhline(y=Kpr_t2_1ph, color='green', linestyle=':', linewidth=1.5,
           label=f'Kпр(t2) = {Kpr_t2_1ph:.3f}')
if t_nas_1ph_2nd:
    ax4.plot(t_nas_1ph_2nd, threshold_1ph, 'ro', markersize=10,
            label=f"t''нас = {t_nas_1ph_2nd:.1f} мс", zorder=5)
    ax4.axvline(x=t_nas_1ph_2nd, color='orange', linestyle=':', alpha=0.7, linewidth=1.5)
ax4.grid(True, alpha=0.3, linestyle='--')
ax4.set_xlabel('Время от начала второго КЗ, мс', fontsize=11)
ax4.set_ylabel('Kпр', fontsize=11)
ax4.set_title(f'Второе однофазное КЗ (С АПВ, tбп={t_bp*1000:.0f} мс)', 
             fontsize=12, fontweight='bold')
ax4.legend(fontsize=10)
ax4.set_xlim(0, 35)
ax4.set_ylim(bottom=0)

fig.suptitle('Графический метод определения времени до насыщения ТТ\n'
            'ГОСТ Р 71879-2024, Приложение Б.2',
            fontsize=14, fontweight='bold')

plt.tight_layout(rect=[0, 0, 1, 0.96])
plt.show()

# ============================================================================
# СВОДНАЯ ТАБЛИЦА РЕЗУЛЬТАТОВ
# ============================================================================

print("\n" + "="*70)
print("СВОДНАЯ ТАБЛИЦА РЕЗУЛЬТАТОВ")
print("="*70)
print(f"\n{'КЗ':<25} {'Трехфазное':<20} {'Однофазное':<20}")
print("-"*70)
print(f"{'ПЕРВОЕ КЗ (БЕЗ АПВ)':<25} {t_nas_3ph:.1f} мс (φ={phi_3ph_deg}°)    {t_nas_1ph:.1f} мс (φ={phi_1ph_deg}°)")
print(f"{'ВТОРОЕ КЗ (С АПВ)':<25} {t_nas_3ph_2nd:.1f} мс (φ={phi_3ph_2nd_deg}°)    {t_nas_1ph_2nd:.1f} мс (φ={phi_1ph_2nd_deg}°)")
print("\n" + "="*70)
print("ОЖИДАЕМЫЕ ЗНАЧЕНИЯ ИЗ ГОСТ (Таблица Б.1, стр. 17):")
print("-"*70)
print(f"{'ПЕРВОЕ КЗ':<25} {'25.5 мс':<20} {'10.0 мс':<20}")
print(f"{'ВТОРОЕ КЗ':<25} {'10.9 мс':<20} {'8.6 мс':<20}")
print("="*70)
import numpy as np
import math
from scipy.optimize import fsolve

omega = 314  # rad/s for 50 Hz

# Analytical method functions
def calculate_A(I1_nom, K_nom, K_pr_nom, R2, L2, Z_h_nom, phi_h_nom, I_kz, R_h_fact, X_h_fact):
    num_sqrt = (R2 + Z_h_nom * np.cos(np.deg2rad(phi_h_nom)))**2 + (omega * L2 + Z_h_nom * np.sin(np.deg2rad(phi_h_nom)))**2
    den_sqrt = (R2 + R_h_fact)**2 + (omega * L2 + X_h_fact)**2
    A = (I1_nom * K_nom * K_pr_nom * np.sqrt(num_sqrt)) / (I_kz * np.sqrt(den_sqrt))
    return A

def calculate_Ts(Ts_nom, R2, Z_h_nom, phi_h_nom, R_h_fact):
    Ts = Ts_nom * (R2 + Z_h_nom * np.cos(np.deg2rad(phi_h_nom))) / (R2 + R_h_fact)
    return Ts

def analytical_first_kz(A, K_r, Ts, T_a_ekv):
    T = min(T_a_ekv, Ts)
    omega_T = omega * T
    A_Kr_term = A * (1 - K_r)
    condition1 = omega_T + 1 > A_Kr_term
    condition2 = A_Kr_term > 1
    if condition1 and condition2:
        ln_arg = omega_T / (omega_T - A_Kr_term + 1)
        t_nac = T * np.log(ln_arg)
    else:
        t_nac = None  # Not applicable
    return t_nac, condition1, condition2

def analytical_second_kz(A, K_r, Ts, T_a_ekv, t2, t_kz1):
    T = min(T_a_ekv, Ts)
    omega_T = omega * T
    A_Kr = A * (1 - K_r)
    e_term = A * np.exp(-(t2 - t_kz1) / Ts)
    condition1 = omega_T + 1 > A_Kr - e_term
    condition2 = A_Kr - e_term > 1
    if condition1 and condition2:
        ln_arg = omega_T / (omega_T + e_term - A_Kr + 1)
        t_nac2 = T * np.log(ln_arg)
    else:
        t_nac2 = None
    return t_nac2, condition1, condition2

# Graphical methods
def K_pr_first_kz(t, Ts, T_a_ekv, phi_kz):
    phi_rad = np.deg2rad(phi_kz)
    factor = (omega * T_a_ekv) / (omega * Ts)
    term1 = factor * (np.exp(-t / T_a_ekv) - np.exp(-t / Ts)) * np.cos(phi_rad)
    term2 = np.sin(phi_rad) * np.exp(-t / Ts)
    term3 = -np.sin(omega * t + phi_rad)
    return term1 + term2 + term3

def K_pr_second_kz(t, t2, K_pr_t2, Ts, T_a_ekv, phi_kz):
    phi_rad = np.deg2rad(phi_kz)
    factor = (omega * T_a_ekv) / (omega * Ts)
    term1 = factor * (np.exp(-(t - t2) / T_a_ekv) - np.exp(-(t - t2) / Ts)) * np.cos(phi_rad)
    term2 = np.sin(phi_rad) * np.exp(-(t - t2) / Ts)
    term3 = -np.sin(omega * (t - t2) + phi_rad)
    return K_pr_t2 + term1 + term2 + term3

def calculate_K_pr_t2(K_pr_max_t_kz1, Ts, t_bp, A):
    K_pr_t2 = K_pr_max_t_kz1 * np.exp(-t_bp / Ts)
    if K_pr_t2 > A:
        K_pr_t2 = A
    return K_pr_t2

def find_t_nas_graphical(func, target_K_pr, t_start=0, t_end=1, A=0, K_r=0):
    def f(t_opt):
        if isinstance(t_opt, np.ndarray):
            t_opt = t_opt[0]
        return func(t_opt) - target_K_pr
    try:
        sol, info = fsolve(f, 0.1, full_output=True)
        if info['success']:
            return sol[0]
        else:
            return None
    except:
        return None

# Magnetization curve method
def U_from_VAH(VAH, I_target):
    # Assume VAH is list of tuples (I, U)
    for I_val, U_val in VAH:
        if I_val >= I_target:
            return U_val
    return VAH[-1][1] if VAH else None

def calculate_A_VAH(U_e, K_fakt, I2_nom, R2, L2, R_h_fact, X_h_fact):
    U2_sin = K_fakt * I2_nom * np.sqrt((R2 + R_h_fact)**2 + (omega * L2 + X_h_fact)**2)
    A = U_e / U2_sin
    return A, U2_sin

# additional
def get_formula_substituted_A(params):
    # Generate text with substituted values
    I1_nom, K_nom, K_pr_nom, R2, L2, Z_h_nom, phi_h_nom, I_kz, R_h_fact, X_h_fact = params
    text = f"A = ({I1_nom} * {K_nom} * {K_pr_nom} * sqrt(( {R2} + {Z_h_nom} * cos({phi_h_nom}))² + ({omega}*{L2} + {Z_h_nom} * sin({phi_h_nom}))²)) / ({I_kz} * sqrt(({R2} + {R_h_fact})² + ({omega}*{L2} + {X_h_fact})²)) = {calculate_A(*params)}"
    return text

# Similar for other formulas

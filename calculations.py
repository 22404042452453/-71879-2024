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

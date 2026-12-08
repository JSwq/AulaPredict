# -*- coding: utf-8 -*-
r"""
AulaPredict — Modelos matemáticos de riesgo de reprobación por etapas.

Sea k en {0, 1, 2, 3} el número de parciales concluidos y j en {1, 2, 3}
el parcial. La variable de interés es Y = 1_{C_1 + C_2 + C_3 < 18}.
El objetivo es estimar Pr(Y = 1 | I_k) con la información disponible
hasta la etapa k.

Variables y dominios:
    H   : Horas de trabajo semanales       [0, 48]   -> x_H = H / 48
    D   : Minutos de traslado de ida       [0, 180]  -> x_D = D / 180
    M   : Materias inscritas               [1, 6]    -> x_M = (M - 1) / 5
    R   : Recursamiento                    {0, 1}    -> x_R = R
    C_j : Calificación del parcial j       [0, 10]   -> x_{C_j} = 1 - C_j / 10
    A_j : Proporción de asistencia         [0, 1]    -> x_{A_j} = 1 - A_j
    T_j : Proporción de tareas entregadas  [0, 1]    -> x_{T_j} = 1 - T_j
    P_j : Proporción de participaciones    [0, 1]    -> x_{P_j} = 1 - P_j
    N_j : Toma de apuntes                  {0, 1}    -> x_{N_j} = 1 - N_j

Las funciones reciben las variables originales (con A_j, T_j y P_j en [0, 1],
no en porcentaje de 0 a 100) y devuelven la probabilidad estimada en [0, 1].
"""


# ----------------------------------------------------------------------------
# Funciones matemáticas comunes
# ----------------------------------------------------------------------------
def contexto(H, D, M, R):
    return (H / 48, D / 180, (M - 1) / 5, R)


def parcial(C, A, T, P, N):
    return (1 - C / 10, 1 - A, 1 - T, 1 - P, 1 - N)


def indice(x, w):
    return sum(a * b for a, b in zip(x, w))


def prob(r, n):
    return (r + 1) / (n + 2)


# ----------------------------------------------------------------------------
# Parcial 0 — Inicio del semestre (solo factores de contexto)
# ----------------------------------------------------------------------------
def riesgo_0(H, D, M, R):
    x = contexto(H, D, M, R)
    w = (0.186876, 0.146481, 0.192179, 0.474464)
    I = indice(x, w)
    if I < 0.197999:
        return prob(19, 160)
    if I < 0.241820:
        return prob(25, 161)
    if I < 0.293088:
        return prob(37, 158)
    if I < 0.406762:
        return prob(51, 161)
    return prob(66, 160)


# ----------------------------------------------------------------------------
# Parcial 1 — Primera evaluación
# ----------------------------------------------------------------------------
def riesgo_1(H, D, M, R, C1, A1, T1, P1, N1):
    x = contexto(H, D, M, R) + parcial(C1, A1, T1, P1, N1)
    w = (
        0.067689, 0.053058, 0.069610, 0.171858,
        0.278985, 0.083773, 0.109397, 0.110752, 0.054878,
    )
    I = indice(x, w)
    if C1 < 3:
        return prob(22, 23)
    if C1 < 5:
        return prob(38, 64) if I < 0.463146 else prob(43, 64)
    if C1 < 6:
        return prob(38, 95)
    if C1 < 7:
        return prob(18, 83) if I < 0.355293 else prob(22, 84)
    if C1 < 8:
        return prob(2, 61) if I < 0.281247 else prob(12, 60)
    return prob(1, 133) if I < 0.200530 else prob(2, 133)


# ----------------------------------------------------------------------------
# Parcial 2 — Segunda evaluación
# ----------------------------------------------------------------------------
def riesgo_2(H, D, M, R, C1, A1, T1, P1, N1, C2, A2, T2, P2, N2):
    s = round(C1 * 100) + round(C2 * 100)
    if s < 800:
        return 1.0
    if s >= 1800:
        return 0.0
    x = (
        contexto(H, D, M, R)
        + parcial(C1, A1, T1, P1, N1)
        + parcial(C2, A2, T2, P2, N2)
    )
    w = (
        0.042524, 0.033332, 0.043731, 0.107966,
        0.175265, 0.052628, 0.068726, 0.069577, 0.034475,
        0.174371, 0.041853, 0.046025, 0.053476, 0.056051,
    )
    I = indice(x, w)
    if s < 1000:
        return prob(73, 78)
    if s < 1200:
        return prob(60, 117)
    if s < 1400:
        return prob(11, 86) if I < 0.348803 else prob(20, 85)
    if s < 1600:
        return prob(0, 82) if I < 0.284121 else prob(3, 82)
    return prob(0, 147)


# ----------------------------------------------------------------------------
# Parcial 3 — Resultado final
# ----------------------------------------------------------------------------
def riesgo_3(C1, C2, C3):
    s = round(C1 * 100) + round(C2 * 100) + round(C3 * 100)
    return float(s < 1800)
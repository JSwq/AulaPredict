import sys
import tkinter as tk
from tkinter import ttk, messagebox

from aulapredict import riesgo_0, riesgo_1, riesgo_2, riesgo_3

# ----------------------------------------------------------------------------
# Paleta (guinda IPN)
# ----------------------------------------------------------------------------
GUINDA = "#6C1D45"
GUINDA_OSC = "#4E1432"
GUINDA_CLARO = "#8A2A5B"
FONDO = "#EEF0F3"
BLANCO = "#FFFFFF"
TEXTO = "#1A1A1A"
GRIS = "#6B6B6B"
BORDE = "#C9C2C6"
PISTA = "#E7E1E5"
VERDE = "#2E8B57"
AMBAR = "#D98E04"

# Rangos (los mismos que los CHECK de la tabla)
MAX_TRABAJO_H = 48
MAX_TRASLADO_MIN = 180
MIN_MATERIAS, MAX_MATERIAS = 1, 6

FUENTE = "Segoe UI" if sys.platform.startswith("win") else "Helvetica"


# ----------------------------------------------------------------------------
# Puente entre la interfaz y los modelos de aulapredict.py
# ----------------------------------------------------------------------------
def calcular_riesgo(datos):
    """Enruta los datos capturados al modelo de la etapa correspondiente
    y devuelve la probabilidad de reprobación en porcentaje [0, 100]."""
    ctx = (
        datos["horas_trabajo"],      # H
        datos["traslado_minutos"],   # D
        datos["cantidad_materias"],  # M
        datos["recursa"],            # R
    )

    if datos["parcial_3"] is not None:
        return riesgo_3(
            datos["parcial_1"],
            datos["parcial_2"],
            datos["parcial_3"],
        ) * 100

    if datos["parcial_2"] is not None:
        p1 = (
            datos["parcial_1"],
            datos["asistencia_1"],
            datos["tareas_1"],
            datos["participaciones_1"],
            datos["notas_1"],
        )
        p2 = (
            datos["parcial_2"],
            datos["asistencia_2"],
            datos["tareas_2"],
            datos["participaciones_2"],
            datos["notas_2"],
        )
        return riesgo_2(*ctx, *p1, *p2) * 100

    if datos["parcial_1"] is not None:
        p1 = (
            datos["parcial_1"],
            datos["asistencia_1"],
            datos["tareas_1"],
            datos["participaciones_1"],
            datos["notas_1"],
        )
        return riesgo_1(*ctx, *p1) * 100

    return riesgo_0(*ctx) * 100


def nivel_de_riesgo(pct):
    """Clasifica el porcentaje según los cortes visuales de la barra (30 % y 60 %)."""
    if pct < 30:
        return "Riesgo bajo", VERDE
    if pct < 60:
        return "Riesgo moderado", AMBAR
    return "Riesgo alto", GUINDA


# ----------------------------------------------------------------------------
# INTERFAZ
# ----------------------------------------------------------------------------
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("AulaPredict · Medición de riesgo de reprobación")
        self.geometry("1180x900")
        self.minsize(900, 600)
        self.configure(bg=FONDO)

        self._anim_id = None
        self._porcentaje_actual = 0.0
        self._color_barra = GUINDA

        self._estilos()
        self._variables()
        self._construir()

    # --- estilos ------------------------------------------------------------
    def _estilos(self):
        s = ttk.Style(self)
        try:
            s.theme_use("clam")
        except tk.TclError:
            pass
        for w in ("TEntry", "TSpinbox"):
            s.configure(w, fieldbackground=BLANCO, bordercolor=BORDE,
                        lightcolor=BORDE, darkcolor=BORDE, padding=4)
            s.map(w, bordercolor=[("focus", GUINDA)],
                  lightcolor=[("focus", GUINDA)],
                  darkcolor=[("focus", GUINDA)],
                  fieldbackground=[("disabled", "#F0EEF0")])
        s.configure("TSpinbox", arrowsize=12)
        s.configure("TScrollbar", troughcolor=FONDO, background="#C9C2C6",
                    bordercolor=FONDO, arrowcolor=GUINDA)

    # --- variables ----------------------------------------------------------
    def _variables(self):
        self.v = {
            "trabaja": tk.StringVar(value=""),
            "horas_trabajo": tk.StringVar(value="0"),
            "traslado_minutos": tk.StringVar(value="0"),
            "cantidad_materias": tk.StringVar(value="1"),
            "recursa": tk.StringVar(value=""),
        }
        for k in (1, 2, 3):
            for nombre in ("parcial", "asistencia", "tareas",
                           "participaciones"):
                self.v[f"{nombre}_{k}"] = tk.StringVar()
            self.v[f"notas_{k}"] = tk.StringVar(value="")

    # --- construcción general -----------------------------------------------
    def _construir(self):
        barra = tk.Frame(self, bg=GUINDA, height=52)
        barra.pack(fill="x")
        barra.pack_propagate(False)
        tk.Label(barra, text="AulaPredict", bg=GUINDA, fg=BLANCO,
                 font=(FUENTE, 16, "bold")).pack(side="left", padx=(24, 8))
        tk.Label(barra, text="Escuela Superior de Física y Matemáticas · IPN",
                 bg=GUINDA, fg="#E8CFDC", font=(FUENTE, 10)).pack(side="left")
        tk.Frame(self, bg=GUINDA_CLARO, height=3).pack(fill="x")

        cont = tk.Frame(self, bg=FONDO)
        cont.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(cont, bg=FONDO, highlightthickness=0)
        sb = ttk.Scrollbar(cont, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.interior = tk.Frame(self.canvas, bg=FONDO)
        self._win = self.canvas.create_window((0, 0), window=self.interior,
                                              anchor="n")
        self.interior.bind("<Configure>", self._ajustar_scroll)
        self.canvas.bind("<Configure>", self._ajustar_ancho)
        self._enlazar_rueda()

        main = tk.Frame(self.interior, bg=FONDO)
        main.pack(fill="both", expand=True, padx=28, pady=18)

        tk.Label(main, text="Medición de riesgo de reprobación", bg=FONDO,
                 fg=GUINDA_OSC, font=(FUENTE, 24, "bold")).pack(anchor="w")
        tk.Label(main, text="Captura los datos del alumno. No se guardan en "
                            "ninguna base de datos.",
                 bg=FONDO, fg=GRIS, font=(FUENTE, 11)
                 ).pack(anchor="w", pady=(2, 14))

        self._tarjeta_contexto(main).pack(fill="x")

        fila = tk.Frame(main, bg=FONDO)
        fila.pack(fill="x", pady=(14, 0))
        for i in range(3):
            fila.columnconfigure(i, weight=1, uniform="col")
        for i, k in enumerate((1, 2, 3)):
            self._tarjeta_parcial(fila, k).grid(
                row=0, column=i, sticky="nsew",
                padx=(0 if i == 0 else 7, 0 if i == 2 else 7))

        acc = self._card(main)
        acc.pack(fill="x", pady=(14, 0))
        botones = tk.Frame(acc.cuerpo, bg=BLANCO)
        botones.pack()
        self._boton(botones, "Procesar y calcular riesgo", self.procesar,
                    True).pack(side="left", padx=6)
        self._boton(botones, "Limpiar formulario", self.limpiar,
                    False).pack(side="left", padx=6)

        self.resultado = self._construir_resultado(main)

    # --- scroll -------------------------------------------------------------
    def _ajustar_scroll(self, _e=None):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _ajustar_ancho(self, e):
        self.canvas.itemconfigure(self._win, width=min(e.width, 1300))
        self.canvas.coords(self._win, e.width // 2, 0)

    def _enlazar_rueda(self):
        def rueda(e):
            if self.interior.winfo_height() <= self.canvas.winfo_height():
                return
            if e.num == 4:
                self.canvas.yview_scroll(-2, "units")
            elif e.num == 5:
                self.canvas.yview_scroll(2, "units")
            else:
                paso = -1 * (e.delta // 120) if sys.platform.startswith("win") \
                    else -1 * e.delta
                self.canvas.yview_scroll(paso * 2, "units")
        self.bind_all("<MouseWheel>", rueda)
        self.bind_all("<Button-4>", rueda)
        self.bind_all("<Button-5>", rueda)

    # --- componentes reutilizables -----------------------------------------
    def _card(self, padre, titulo=None, subtitulo=None):
        marco = tk.Frame(padre, bg=BLANCO, highlightthickness=1,
                         highlightbackground="#DDD6DA")
        tk.Frame(marco, bg=GUINDA, height=4).pack(fill="x")
        cuerpo = tk.Frame(marco, bg=BLANCO)
        cuerpo.pack(fill="both", expand=True, padx=18, pady=14)
        if titulo:
            tk.Label(cuerpo, text=titulo, bg=BLANCO, fg=GUINDA,
                     font=(FUENTE, 13, "bold")).pack(anchor="w")
            if subtitulo:
                tk.Label(cuerpo, text=subtitulo, bg=BLANCO, fg=GRIS,
                         font=(FUENTE, 9)).pack(anchor="w")
            tk.Frame(cuerpo, bg=BLANCO, height=8).pack()
        marco.cuerpo = cuerpo
        return marco

    def _etiqueta(self, padre, texto):
        return tk.Label(padre, text=texto, bg=BLANCO, fg=TEXTO,
                        font=(FUENTE, 9, "bold"), anchor="w")

    def _entrada(self, padre, texto, var):
        bloque = tk.Frame(padre, bg=BLANCO)
        self._etiqueta(bloque, texto).pack(fill="x", pady=(0, 2))
        ttk.Entry(bloque, textvariable=var, font=(FUENTE, 10)
                  ).pack(fill="x")
        return bloque

    def _spin(self, padre, texto, var, desde, hasta, paso=1):
        bloque = tk.Frame(padre, bg=BLANCO)
        self._etiqueta(bloque, texto).pack(fill="x", pady=(0, 2))
        sp = ttk.Spinbox(bloque, from_=desde, to=hasta, increment=paso,
                         textvariable=var, font=(FUENTE, 10))
        sp.pack(fill="x")
        bloque.spin = sp
        return bloque

    def _radio(self, padre, texto, var, comando=None):
        bloque = tk.Frame(padre, bg=BLANCO)
        self._etiqueta(bloque, texto).pack(fill="x", pady=(0, 2))
        fila = tk.Frame(bloque, bg=BLANCO)
        fila.pack(anchor="w")
        for etiqueta, valor in (("Sí", "1"), ("No", "0")):
            tk.Radiobutton(fila, text=etiqueta, value=valor, variable=var,
                           command=comando, bg=BLANCO, activebackground=BLANCO,
                           fg=TEXTO, selectcolor=BLANCO, font=(FUENTE, 10),
                           highlightthickness=0, bd=0, cursor="hand2",
                           activeforeground=GUINDA
                           ).pack(side="left", padx=(0, 14))
        return bloque

    def _boton(self, padre, texto, comando, primario):
        bg, fg, hov = (GUINDA, BLANCO, GUINDA_CLARO) if primario \
            else ("#ECE8EA", TEXTO, "#DDD6DA")
        b = tk.Button(padre, text=texto, command=comando, bg=bg, fg=fg,
                      activebackground=hov, activeforeground=fg,
                      font=(FUENTE, 10, "bold" if primario else "normal"),
                      relief="flat", bd=0, padx=22, pady=8, cursor="hand2")
        b.bind("<Enter>", lambda _e: b.configure(bg=hov))
        b.bind("<Leave>", lambda _e: b.configure(bg=bg))
        return b

    # --- tarjetas -----------------------------------------------------------
    def _tarjeta_contexto(self, padre):
        t = self._card(padre, "Factores de contexto")
        c = t.cuerpo
        v = self.v
        rej = tk.Frame(c, bg=BLANCO)
        rej.pack(fill="x")
        for i in range(4):
            rej.columnconfigure(i, weight=1, uniform="ctx")

        # ¿Trabaja? + horas solo si es afirmativo
        col0 = tk.Frame(rej, bg=BLANCO)
        col0.grid(row=0, column=0, sticky="new", padx=(0, 10))
        self._radio(col0, "¿Trabaja?", v["trabaja"], self._al_cambiar_trabajo
                    ).pack(fill="x")

        col1 = self._spin(rej, f"Horas de trabajo (0 - {MAX_TRABAJO_H})",
                          v["horas_trabajo"], 0, MAX_TRABAJO_H)
        col1.grid(row=0, column=1, sticky="new", padx=10)
        self.spin_horas = col1.spin
        self.spin_horas.configure(state="disabled")

        # Traslado: solo el tiempo, sin preguntar si se traslada
        self._spin(rej, f"Traslado en minutos (0 - {MAX_TRASLADO_MIN})",
                   v["traslado_minutos"], 0, MAX_TRASLADO_MIN, 5
                   ).grid(row=0, column=2, sticky="new", padx=10)

        self._spin(rej, f"Cantidad de materias ({MIN_MATERIAS} - {MAX_MATERIAS})",
                   v["cantidad_materias"], MIN_MATERIAS, MAX_MATERIAS
                   ).grid(row=0, column=3, sticky="new", padx=(10, 0))

        self._radio(c, "¿Recursa?", v["recursa"]).pack(anchor="w", pady=(12, 0))
        return t

    def _tarjeta_parcial(self, padre, k):
        t = self._card(padre, f"Parcial {k}",
                       "Déjalo vacío si aún no se aplica")
        c = t.cuerpo
        v = self.v
        campos = (
            ("Calificación (0 - 10)", f"parcial_{k}"),
            ("Asistencia (%)", f"asistencia_{k}"),
            ("Tareas entregadas (%)", f"tareas_{k}"),
            ("Participaciones (%)", f"participaciones_{k}"),
        )
        for texto, clave in campos:
            self._entrada(c, texto, v[clave]).pack(fill="x", pady=(0, 8))
        self._radio(c, "¿Tiene notas?", v[f"notas_{k}"]).pack(fill="x")
        return t

    # --- sección de resultados ---------------------------------------------
    def _construir_resultado(self, padre):
        marco = self._card(padre)
        c = marco.cuerpo

        tk.Label(c, text="Resultado del análisis", bg=BLANCO, fg=GUINDA,
                 font=(FUENTE, 13, "bold")).pack(anchor="w")
        self.lbl_resumen = tk.Label(c, text="", bg=BLANCO, fg=GRIS,
                                    font=(FUENTE, 10), anchor="w")
        self.lbl_resumen.pack(anchor="w", pady=(2, 10))

        tk.Label(c, text="Probabilidad de reprobar", bg=BLANCO, fg=TEXTO,
                 font=(FUENTE, 11)).pack()
        self.lbl_pct = tk.Label(c, text="0 %", bg=BLANCO, fg=GUINDA,
                                font=(FUENTE, 44, "bold"))
        self.lbl_pct.pack()
        self.lbl_nivel = tk.Label(c, text="", bg=BLANCO, fg=GUINDA,
                                  font=(FUENTE, 12, "bold"))
        self.lbl_nivel.pack(pady=(0, 10))

        self.barra = tk.Canvas(c, height=34, bg=BLANCO, highlightthickness=0)
        self.barra.pack(fill="x", padx=20)
        self.barra.bind("<Configure>", lambda _e: self._dibujar_barra())

        escala = tk.Frame(c, bg=BLANCO)
        escala.pack(fill="x", padx=20, pady=(2, 0))
        for i, t in enumerate(("0 %", "30 %", "60 %", "100 %")):
            escala.columnconfigure(i, weight=1)
            tk.Label(escala, text=t, bg=BLANCO, fg=GRIS, font=(FUENTE, 8)
                     ).grid(row=0, column=i,
                            sticky="w" if i == 0 else "e" if i == 3 else "")
        return marco   # sin empaquetar: oculto hasta presionar el botón

    def _dibujar_barra(self):
        cv = self.barra
        cv.delete("all")
        w = max(cv.winfo_width(), 10)
        h, r = 34, 12
        self._rect_redondeado(cv, 0, 0, w, h, r, PISTA)
        ancho = w * self._porcentaje_actual / 100
        if ancho > 1:
            self._rect_redondeado(cv, 0, 0, max(ancho, 2 * r), h, r,
                                  self._color_barra)
        for p in (30, 60):
            x = w * p / 100
            cv.create_line(x, 4, x, h - 4, fill=BLANCO, width=2)

    @staticmethod
    def _rect_redondeado(cv, x1, y1, x2, y2, r, color):
        r = min(r, (x2 - x1) / 2, (y2 - y1) / 2)
        for (a, b, c_, d_, ini) in (
                (x1, y1, x1 + 2 * r, y1 + 2 * r, 90),
                (x2 - 2 * r, y1, x2, y1 + 2 * r, 0),
                (x1, y2 - 2 * r, x1 + 2 * r, y2, 180),
                (x2 - 2 * r, y2 - 2 * r, x2, y2, 270)):
            cv.create_arc(a, b, c_, d_, start=ini, extent=90,
                          fill=color, outline=color)
        cv.create_rectangle(x1 + r, y1, x2 - r, y2, fill=color, outline=color)
        cv.create_rectangle(x1, y1 + r, x2, y2 - r, fill=color, outline=color)

    def _animar(self, objetivo, color):
        if self._anim_id:
            self.after_cancel(self._anim_id)
        self._color_barra = color
        self._porcentaje_actual = 0.0
        paso = max(objetivo / 40, 0.2)

        def tick():
            self._porcentaje_actual = min(self._porcentaje_actual + paso,
                                          objetivo)
            self.lbl_pct.configure(text=f"{self._porcentaje_actual:.1f} %")
            self._dibujar_barra()
            if self._porcentaje_actual < objetivo:
                self._anim_id = self.after(16, tick)
            else:
                self._anim_id = None
        tick()

    # --- lógica -------------------------------------------------------------
    def _al_cambiar_trabajo(self):
        if self.v["trabaja"].get() == "1":
            self.spin_horas.configure(state="normal")
            self.spin_horas.focus_set()
        else:
            self.v["horas_trabajo"].set("0")
            self.spin_horas.configure(state="disabled")

    def _num(self, clave, nombre, minimo, maximo, entero=False, obligatorio=True):
        txt = self.v[clave].get().strip().replace(",", ".")
        if txt == "":
            if obligatorio:
                raise ValueError(f"Falta el campo «{nombre}».")
            return None
        try:
            val = float(txt)
        except ValueError:
            raise ValueError(f"«{nombre}» debe ser un número.")
        if entero and val != int(val):
            raise ValueError(f"«{nombre}» debe ser un número entero.")
        if not (minimo <= val <= maximo):
            raise ValueError(f"«{nombre}» debe estar entre {minimo} y {maximo}.")
        return int(val) if entero else val

    def _recolectar(self):
        v = self.v
        if v["trabaja"].get() == "":
            raise ValueError("Selecciona una opción en «¿Trabaja?».")
        if v["recursa"].get() == "":
            raise ValueError("Selecciona una opción en «¿Recursa?».")

        d = {
            "horas_trabajo": 0,
            "traslado_minutos": self._num("traslado_minutos", "Traslado en minutos",
                                          0, MAX_TRASLADO_MIN, True),
            "cantidad_materias": self._num("cantidad_materias", "Cantidad de materias",
                                           MIN_MATERIAS, MAX_MATERIAS, True),
            "recursa": int(v["recursa"].get()),
        }
        if v["trabaja"].get() == "1":
            d["horas_trabajo"] = self._num("horas_trabajo", "Horas de trabajo",
                                           0, MAX_TRABAJO_H, True)

        parcial_vacio_encontrado = False
        for k in (1, 2, 3):
            parcial = self._num(f"parcial_{k}", f"Parcial {k}: calificación",
                                0, 10, obligatorio=False)
            otros_llenos = any(
                v[f"{n}_{k}"].get().strip() != ""
                for n in ("asistencia", "tareas", "participaciones", "notas")
            )

            if parcial is None:
                if otros_llenos:
                    raise ValueError(
                        f"Parcial {k}: capturaste otros campos, pero falta la calificación."
                    )
                parcial_vacio_encontrado = True
                for n in ("parcial", "asistencia", "tareas", "participaciones", "notas"):
                    d[f"{n}_{k}"] = None
                continue

            if parcial_vacio_encontrado:
                raise ValueError(
                    f"No puedes capturar el Parcial {k} si dejaste vacío un parcial anterior."
                )

            d[f"parcial_{k}"] = parcial
            for n, etq in (("asistencia", "asistencia"),
                           ("tareas", "tareas entregadas"),
                           ("participaciones", "participaciones")):
                pct = self._num(f"{n}_{k}", f"Parcial {k}: {etq} (%)", 0, 100)
                d[f"{n}_{k}"] = round(pct / 100, 4)      # al modelo va en [0, 1]
            if v[f"notas_{k}"].get() == "":
                raise ValueError(f"Parcial {k}: selecciona una opción en «¿Tiene notas?».")
            d[f"notas_{k}"] = int(v[f"notas_{k}"].get())

        return d

    def procesar(self):
        try:
            datos = self._recolectar()
        except ValueError as err:
            messagebox.showwarning("Datos incompletos", str(err))
            return
        try:
            pct = float(calcular_riesgo(datos))
        except Exception as err:  # noqa: BLE001
            messagebox.showerror("Error en el cálculo", str(err))
            return
        pct = min(max(pct, 0.0), 100.0)

        nivel, color = nivel_de_riesgo(pct)
        capturados = [str(k) for k in (1, 2, 3) if datos[f"parcial_{k}"] is not None]
        if not capturados:
            partes = ["Etapa: inicio de semestre (solo factores de contexto)"]
        else:
            partes = [f"Parciales capturados: {', '.join(capturados)}"]

        if len(capturados) == 3:
            suma_cent = sum(round(datos[f"parcial_{k}"] * 100) for k in (1, 2, 3))
            partes.append(f"promedio final: {suma_cent / 300:.2f}")
            partes.append("reprobado" if suma_cent < 1800 else "aprobado")

        self.lbl_resumen.configure(text="  ·  ".join(partes))
        self.lbl_nivel.configure(text=nivel, fg=color)
        self.lbl_pct.configure(fg=color)

        if not self.resultado.winfo_ismapped():
            self.resultado.pack(fill="x", pady=(14, 0))
        self.update_idletasks()
        self._animar(pct, color)
        self.after(60, lambda: self.canvas.yview_moveto(1.0))

    def limpiar(self):
        for var in self.v.values():
            var.set("")
        self.v["horas_trabajo"].set("0")
        self.v["traslado_minutos"].set("0")
        self.v["cantidad_materias"].set("1")
        self.spin_horas.configure(state="disabled")
        if self._anim_id:
            self.after_cancel(self._anim_id)
            self._anim_id = None
        self.resultado.pack_forget()
        self.canvas.yview_moveto(0)


if __name__ == "__main__":
    App().mainloop()
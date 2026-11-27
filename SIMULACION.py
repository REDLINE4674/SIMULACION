import tkinter as tk
from tkinter import ttk

# ==============================================================================
# SIMULADOR VISUAL ESTILO JFLAP — AUTÓMATA DE DOS PILAS (2-PDA)
# Lenguaje: L = { I P^|w| w V w^-1 F | w ∈ {0, 1}+ }
# ==============================================================================

ALERTAS_CLIMA = {
    "00": ("RUTINA", "Todo normal / clima estable"),
    "01": ("RUTINA", "Humedad elevada"),
    "101": ("ADVERTENCIA", "Tormenta detectada"),
    "110": ("ADVERTENCIA", "Vientos fuertes"),
    "0001": ("CRÍTICO", "Temperatura muy alta"),
    "00010": ("CRÍTICO", "Temperatura muy baja"),
}


class TwoStackPDASimulator:
    def __init__(self):
        self.reset("")

    def reset(self, input_str: str):
        self.input_str = input_str.strip()
        self.pos = 0
        self.state = "q0"
        self.stack1 = ["Z1"]  # Fondo en índice 0, cima en -1
        self.stack2 = ["Z2"]  # Fondo en índice 0, cima en -1
        self.status = "EN_CURSO"  # EN_CURSO, ACEPTADA, RECHAZADA
        self.last_edge = None     # (origen, destino)
        self.last_rule = "Estado inicial q0 listo. Presiona 'Paso >' para iniciar."
        self.extracted_w = ""
        self.history = []

    def step(self):
        if self.status != "EN_CURSO":
            return False

        # Verificar fin de cadena
        if self.pos >= len(self.input_str):
            if self.state == "qA" and self.stack1 == ["Z1"] and self.stack2 == ["Z2"]:
                self.status = "ACEPTADA"
                self.last_rule = "Cadena consumida completamente en estado de aceptación qA."
            else:
                self.status = "RECHAZADA"
                self.last_edge = None
                self.last_rule = f"RECHAZO: Fin inesperado de cadena en estado {self.state} (no se alcanzó qA)."
            return True

        ch = self.input_str[self.pos]
        top1 = self.stack1[-1]
        top2 = self.stack2[-1]

        prev_state = self.state
        rule_desc = None
        next_state = None

        # Reglas de transición δ (idénticas al diagrama JFLAP)
        if self.state == "q0":
            if ch == "I" and top1 == "Z1" and top2 == "Z2":
                next_state = "qP"
                rule_desc = "δ(q0, I, Z1, Z2) → (qP, Z1, Z2)   |   I, Z1; Z1 | Z2; Z2"

        elif self.state == "qP":
            if ch == "P" and top1 == "Z1" and top2 == "Z2":
                self.stack1.append("X")
                next_state = "qP"
                rule_desc = "δ(qP, P, Z1, Z2) → (qP, XZ1, Z2)   |   P, Z1; XZ1 | Z2; Z2"
            elif ch == "P" and top1 == "X" and top2 == "Z2":
                self.stack1.append("X")
                next_state = "qP"
                rule_desc = "δ(qP, P, X, Z2) → (qP, XX, Z2)   |   P, X; XX | Z2; Z2"
            elif ch in ("0", "1") and top1 == "X" and top2 == "Z2":
                self.stack1.pop()  # λ
                self.stack2.append(ch)
                self.extracted_w += ch
                next_state = "qD"
                rule_desc = f"δ(qP, {ch}, X, Z2) → (qD, λ, {ch}Z2)   |   {ch}, X; λ | Z2; {ch}Z2"

        elif self.state == "qD":
            if ch in ("0", "1") and top1 == "X" and top2 in ("0", "1"):
                self.stack1.pop()  # λ
                self.stack2.append(ch)
                self.extracted_w += ch
                next_state = "qD"
                rule_desc = f"δ(qD, {ch}, X, {top2}) → (qD, λ, {ch}{top2})   |   {ch}, X; λ | {top2}; {ch}{top2}"
            elif ch == "V" and top1 == "Z1" and top2 in ("0", "1"):
                next_state = "qV"
                rule_desc = f"δ(qD, V, Z1, {top2}) → (qV, Z1, {top2})   |   V, Z1; Z1 | {top2}; {top2}"

        elif self.state == "qV":
            if ch in ("0", "1") and top1 == "Z1" and top2 == ch:
                self.stack2.pop()  # λ
                next_state = "qV"
                rule_desc = f"δ(qV, {ch}, Z1, {ch}) → (qV, Z1, λ)   |   {ch}, Z1; Z1 | {ch}; λ"
            elif ch == "F" and top1 == "Z1" and top2 == "Z2":
                next_state = "qA"
                rule_desc = "δ(qV, F, Z1, Z2) → (qA, Z1, Z2)   |   F, Z1; Z1 | Z2; Z2"

        # Evaluar resultado del paso
        if next_state is not None:
            self.pos += 1
            self.state = next_state
            self.last_edge = (prev_state, next_state)
            self.last_rule = rule_desc
            self.history.append((
                len(self.history) + 1,
                ch,
                f"{prev_state} → {next_state}",
                "".join(reversed(self.stack1)),
                "".join(reversed(self.stack2)),
                rule_desc.split("|")[-1].strip()
            ))
            # Si ya llegó a qA y no quedan más caracteres, aceptar de inmediato
            if self.state == "qA" and self.pos == len(self.input_str):
                self.status = "ACEPTADA"
            elif self.state == "qA" and self.pos < len(self.input_str):
                self.status = "RECHAZADA"
                self.last_rule = f"RECHAZO: Sobran símbolos después de 'F' ('{self.input_str[self.pos:]}')."
        else:
            self.status = "RECHAZADA"
            self.last_edge = None
            self.last_rule = (
                f"RECHAZO en {prev_state}: No existe transición para leer '{ch}' "
                f"con cima Pila 1 = '{top1}' y cima Pila 2 = '{top2}'."
            )
        return True


class JFLAPStyleApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Simulador JFLAP — Autómata de Dos Pilas (Telemetría Satelital)")
        self.geometry("1180x760")
        self.configure(bg="#F8FAFC")
        self.minsize(1050, 700)

        self.sim = TwoStackPDASimulator()
        self.auto_running = False

        self._build_ui()
        self.load_input("IPPP110V011F")

    def _build_ui(self):
        # 1. Barra superior de controles (estilo JFLAP)
        top_bar = tk.Frame(self, bg="#0F172A", pady=10, padx=14)
        top_bar.pack(fill=tk.X)

        tk.Label(top_bar, text="Cadena de entrada:", fg="white", bg="#0F172A",
                 font=("Segoe UI", 10, "bold")).pack(side=tk.LEFT)

        self.entry_var = tk.StringVar(value="IPPP110V011F")
        self.entry = tk.Entry(top_bar, textvariable=self.entry_var, width=22,
                              font=("Consolas", 12, "bold"), bg="#FFFFFF", fg="#0F172A")
        self.entry.pack(side=tk.LEFT, padx=(8, 10))
        self.entry.bind("<Return>", lambda e: self.load_input(self.entry_var.get()))

        tk.Button(top_bar, text="Cargar / Reiniciar", command=lambda: self.load_input(self.entry_var.get()),
                  bg="#334155", fg="white", font=("Segoe UI", 9, "bold"), relief=tk.FLAT, padx=10, pady=4).pack(side=tk.LEFT, padx=3)

        self.btn_step = tk.Button(top_bar, text="Paso > (Step)", command=self.do_step,
                                  bg="#0284C7", fg="white", font=("Segoe UI", 9, "bold"), relief=tk.FLAT, padx=12, pady=4)
        self.btn_step.pack(side=tk.LEFT, padx=3)

        self.btn_run = tk.Button(top_bar, text="Ejecutar Todo >>", command=self.do_run_animated,
                                 bg="#16A34A", fg="white", font=("Segoe UI", 9, "bold"), relief=tk.FLAT, padx=12, pady=4)
        self.btn_run.pack(side=tk.LEFT, padx=3)

        # Ejemplos rápidos a la derecha
        presets_frame = tk.Frame(top_bar, bg="#0F172A")
        presets_frame.pack(side=tk.RIGHT)
        tk.Label(presets_frame, text="Pruebas:", fg="#94A3B8", bg="#0F172A", font=("Segoe UI", 9)).pack(side=tk.LEFT, padx=(0, 4))

        presets = [
            ("Válida (110)", "IPPP110V011F"),
            ("Crítica (00010)", "IPPPPP00010V01000F"),
            ("Bit dañado", "IPP01V01F"),
            ("P sobrante", "IPPP01V10F"),
        ]
        for label, code in presets:
            tk.Button(presets_frame, text=label, command=lambda c=code: self.load_input(c),
                      bg="#1E293B", fg="#E2E8F0", font=("Segoe UI", 9), relief=tk.FLAT, padx=7, pady=3).pack(side=tk.LEFT, padx=2)

        # 2. Cinta de entrada visual + Banner de transición actual
        tape_frame = tk.Frame(self, bg="#FFFFFF", bd=1, relief=tk.SOLID)
        tape_frame.pack(fill=tk.X, padx=12, pady=(10, 6))

        self.tape_canvas = tk.Canvas(tape_frame, height=68, bg="#FFFFFF", highlightthickness=0)
        self.tape_canvas.pack(fill=tk.X, padx=8, pady=4)

        self.rule_banner = tk.Label(self, text="", bg="#E0F2FE", fg="#0C4A6E",
                                    font=("Consolas", 11, "bold"), pady=7, padx=12, anchor="w", relief=tk.GROOVE, bd=1)
        self.rule_banner.pack(fill=tk.X, padx=12, pady=(0, 8))

        # 3. Zona central: Izquierda = Diagrama JFLAP, Derecha = Pila 1 y Pila 2
        mid_frame = tk.Frame(self, bg="#F8FAFC")
        mid_frame.pack(fill=tk.BOTH, expand=True, padx=12)

        # Canvas del Diagrama JFLAP
        diag_container = tk.LabelFrame(mid_frame, text=" Diagrama de Estados (Modelo JFLAP) ",
                                       bg="#FFFFFF", fg="#1E293B", font=("Segoe UI", 10, "bold"))
        diag_container.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 8))

        self.diag_canvas = tk.Canvas(diag_container, bg="#FFFFFF", highlightthickness=0)
        self.diag_canvas.pack(fill=tk.BOTH, expand=True)
        self.diag_canvas.bind("<Configure>", lambda e: self.draw_diagram())

        # Panel de las Dos Pilas
        stacks_container = tk.LabelFrame(mid_frame, text=" Memoria: Dos Pilas ",
                                         bg="#FFFFFF", fg="#1E293B", font=("Segoe UI", 10, "bold"), width=300)
        stacks_container.pack(side=tk.RIGHT, fill=tk.Y)
        stacks_container.pack_propagate(False)

        self.stacks_canvas = tk.Canvas(stacks_container, bg="#FFFFFF", highlightthickness=0)
        self.stacks_canvas.pack(fill=tk.BOTH, expand=True)
        self.stacks_canvas.bind("<Configure>", lambda e: self.draw_stacks())

        # 4. Tabla inferior con historial de pasos
        hist_container = tk.LabelFrame(self, text=" Traza de Ejecución Paso a Paso ",
                                       bg="#FFFFFF", fg="#1E293B", font=("Segoe UI", 10, "bold"))
        hist_container.pack(fill=tk.BOTH, padx=12, pady=(8, 12), ipady=2)

        cols = ("paso", "leido", "transicion", "pila1", "pila2", "regla")
        self.tree = ttk.Treeview(hist_container, columns=cols, show="headings", height=6)
        self.tree.heading("paso", text="Paso")
        self.tree.heading("leido", text="Símbolo")
        self.tree.heading("transicion", text="Estado")
        self.tree.heading("pila1", text="Pila 1 (Cima→Fondo)")
        self.tree.heading("pila2", text="Pila 2 (Cima→Fondo)")
        self.tree.heading("regla", text="Etiqueta JFLAP Aplicada")

        self.tree.column("paso", width=55, anchor="center")
        self.tree.column("leido", width=70, anchor="center")
        self.tree.column("transicion", width=110, anchor="center")
        self.tree.column("pila1", width=170, anchor="center")
        self.tree.column("pila2", width=170, anchor="center")
        self.tree.column("regla", width=360, anchor="w")

        scrollbar = ttk.Scrollbar(hist_container, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    def load_input(self, text: str):
        self.auto_running = False
        self.entry_var.set(text)
        self.sim.reset(text)
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.refresh_all()

    def do_step(self):
        if self.sim.status != "EN_CURSO":
            return
        self.sim.step()
        if self.sim.history:
            last = self.sim.history[-1]
            if len(self.tree.get_children()) < len(self.sim.history):
                self.tree.insert("", tk.END, values=last)
                self.tree.yview_moveto(1.0)
        self.refresh_all()

    def do_run_animated(self):
        if self.sim.status != "EN_CURSO":
            self.load_input(self.entry_var.get())
        self.auto_running = True
        self._animate_tick()

    def _animate_tick(self):
        if not self.auto_running or self.sim.status != "EN_CURSO":
            self.auto_running = False
            return
        self.do_step()
        if self.sim.status == "EN_CURSO":
            self.after(420, self._animate_tick)
        else:
            self.auto_running = False

    def refresh_all(self):
        self.draw_tape()
        self.draw_diagram()
        self.draw_stacks()
        self.update_banner()

    def update_banner(self):
        if self.sim.status == "ACEPTADA":
            alerta = ALERTAS_CLIMA.get(self.sim.extracted_w)
            if alerta:
                msg_clima = f"  |  CLIMA DECODIFICADO (w={self.sim.extracted_w}): [{alerta[0]}] {alerta[1]}"
            else:
                msg_clima = f"  |  Trama válida (w={self.sim.extracted_w} no registrado en catálogo)"
            self.rule_banner.config(text=f"✔ CADENA ACEPTADA EN qA{msg_clima}", bg="#DCFCE7", fg="#14532D")
        elif self.sim.status == "RECHAZADA":
            self.rule_banner.config(text=f"✖ CADENA RECHAZADA — {self.sim.last_rule}", bg="#FEE2E2", fg="#7F1D1D")
        else:
            self.rule_banner.config(text=f"▶ {self.sim.last_rule}", bg="#E0F2FE", fg="#0C4A6E")

    def draw_tape(self):
        c = self.tape_canvas
        c.delete("all")
        s = self.sim.input_str
        c.create_text(14, 14, text="CINTA DE ENTRADA:", anchor="w", font=("Segoe UI", 9, "bold"), fill="#64748B")

        box_w = 34
        start_x = 14
        y0, y1 = 26, 60

        for idx, ch in enumerate(s):
            x0 = start_x + idx * (box_w + 4)
            x1 = x0 + box_w
            if idx < self.sim.pos:
                fill, outline, txt_col = "#E2E8F0", "#94A3B8", "#64748B"  # Ya leído
            elif idx == self.sim.pos and self.sim.status == "EN_CURSO":
                fill, outline, txt_col = "#FEF08A", "#CA8A04", "#0F172A"  # Cabezal actual
            else:
                fill, outline, txt_col = "#FFFFFF", "#CBD5E1", "#0F172A"  # Pendiente

            c.create_rectangle(x0, y0, x1, y1, fill=fill, outline=outline, width=2 if idx == self.sim.pos else 1)
            c.create_text((x0 + x1) / 2, (y0 + y1) / 2, text=ch, font=("Consolas", 13, "bold"), fill=txt_col)

        # Indicador de fin de cinta (λ)
        end_x0 = start_x + len(s) * (box_w + 4)
        is_end = (self.sim.pos == len(s))
        c.create_rectangle(end_x0, y0, end_x0 + box_w, y1,
                           fill="#DCFCE7" if (is_end and self.sim.status == "ACEPTADA") else "#F1F5F9",
                           outline="#16A34A" if is_end else "#CBD5E1", width=2 if is_end else 1)
        c.create_text(end_x0 + box_w / 2, (y0 + y1) / 2, text="λ", font=("Consolas", 12, "italic"), fill="#64748B")

    def draw_diagram(self):
        c = self.diag_canvas
        c.delete("all")
        w = max(c.winfo_width(), 760)
        h = max(c.winfo_height(), 320)

        cy = h * 0.62
        r = 28
        xs = {
            "q0": w * 0.11,
            "qP": w * 0.31,
            "qD": w * 0.51,
            "qV": w * 0.71,
            "qA": w * 0.90,
        }

        # Triángulo inicial en q0
        x0 = xs["q0"]
        c.create_polygon(x0 - r - 22, cy - 14, x0 - r - 22, cy + 14, x0 - r, cy,
                         fill="#E2E8F0", outline="#1E293B", width=1.5)

        # Transiciones horizontales
        edges = [
            ("q0", "qP", "I, Z1; Z1 | Z2; Z2"),
            ("qP", "qD", "0, X; λ | Z2; 0Z2\n1, X; λ | Z2; 1Z2"),
            ("qD", "qV", "V, Z1; Z1 | t; t"),
            ("qV", "qA", "F, Z1; Z1 | Z2; Z2"),
        ]
        for u, v, lbl in edges:
            active = (self.sim.last_edge == (u, v))
            col = "#16A34A" if active else "#334155"
            lw = 3.0 if active else 1.6
            c.create_line(xs[u] + r, cy, xs[v] - r, cy, arrow=tk.LAST, fill=col, width=lw)
            mx = (xs[u] + xs[v]) / 2
            c.create_text(mx, cy - 28, text=lbl, font=("Consolas", 9, "bold" if active else "normal"),
                          fill="#15803D" if active else "#1E293B", justify=tk.CENTER)

        # Bucles superiores (self-loops)
        loops = [
            ("qP", "P, Z1; XZ1 | Z2; Z2\nP, X; XX | Z2; Z2"),
            ("qD", "0, X; λ | t; 0t\n1, X; λ | t; 1t"),
            ("qV", "0, Z1; Z1 | 0; λ\n1, Z1; Z1 | 1; λ"),
        ]
        for st, lbl in loops:
            active = (self.sim.last_edge == (st, st))
            col = "#16A34A" if active else "#334155"
            lw = 3.0 if active else 1.6
            cx = xs[st]
            c.create_arc(cx - 18, cy - r - 38, cx + 18, cy - r + 10, start=0, extent=180,
                         style=tk.ARC, outline=col, width=lw)
            c.create_line(cx + 18, cy - r - 12, cx + 15, cy - r + 2, arrow=tk.LAST, fill=col, width=lw)
            c.create_text(cx, cy - r - 58, text=lbl, font=("Consolas", 9, "bold" if active else "normal"),
                          fill="#15803D" if active else "#1E293B", justify=tk.CENTER)

        # Dibujar círculos de estados
        names = {"q0": "q₀", "qP": "q_P", "qD": "q_D", "qV": "q_V", "qA": "q_A"}
        for st, cx in xs.items():
            is_curr = (self.sim.state == st)
            if is_curr and self.sim.status == "RECHAZADA":
                fill_col = "#FCA5A5"
            elif is_curr:
                fill_col = "#86EFAC"  # Verde activo estilo JFLAP
            else:
                fill_col = "#FFFFB4"  # Amarillo clásico JFLAP

            c.create_oval(cx - r, cy - r, cx + r, cy + r, fill=fill_col, outline="#0F172A", width=2.2 if is_curr else 1.6)
            if st == "qA":
                c.create_oval(cx - r + 5, cy - r + 5, cx + r - 5, cy + r - 5, outline="#0F172A", width=1.4)
            c.create_text(cx, cy, text=names[st], font=("Cambria Math", 13, "bold"), fill="#0F172A")

        c.create_text(w / 2, h - 18,
                      text="Notación: entrada, cima_P1; reemp_P1 | cima_P2; reemp_P2   (λ = desapilar, t ∈ {0,1})",
                      font=("Segoe UI", 9), fill="#64748B")

    def draw_stacks(self):
        c = self.stacks_canvas
        c.delete("all")
        w = max(c.winfo_width(), 290)
        h = max(c.winfo_height(), 320)

        cols_info = [
            ("PILA 1\n(Contador |w|)", self.sim.stack1, w * 0.28, "#0284C7"),
            ("PILA 2\n(Espejo w⁻¹)", self.sim.stack2, w * 0.72, "#0D9488"),
        ]

        base_y = h - 32
        cell_w = 72
        cell_h = 28

        for title, stk, cx, color in cols_info:
            c.create_text(cx, 24, text=title, font=("Segoe UI", 9, "bold"), fill="#1E293B", justify=tk.CENTER)
            c.create_line(cx - cell_w / 2 - 8, base_y + 2, cx + cell_w / 2 + 8, base_y + 2, width=3, fill="#334155")

            for idx, sym in enumerate(stk):
                y1 = base_y - idx * (cell_h + 3)
                y0 = y1 - cell_h
                is_top = (idx == len(stk) - 1)
                is_bottom = sym in ("Z1", "Z2")
                fill = "#64748B" if is_bottom else color
                c.create_rectangle(cx - cell_w / 2, y0, cx + cell_w / 2, y1,
                                   fill=fill, outline="#FACC15" if is_top else "#FFFFFF",
                                   width=2.5 if is_top else 1)
                c.create_text(cx, (y0 + y1) / 2, text=sym, font=("Consolas", 11, "bold"), fill="white")
                if is_top:
                    c.create_text(cx - cell_w / 2 - 22, (y0 + y1) / 2, text="cima→",
                                  font=("Segoe UI", 8, "bold"), fill="#B45309")


if __name__ == "__main__":
    app = JFLAPStyleApp()
    app.mainloop()
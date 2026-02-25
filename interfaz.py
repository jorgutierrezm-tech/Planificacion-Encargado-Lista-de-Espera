import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime, timedelta
from tkcalendar import DateEntry
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from modelos import Tarea, Configuracion
from datos import GestorDatos

class GestorProductividadApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Sistema Planificación Encargado Unidad Lista de Espera no GES - Hospital Las Higueras")
        self.root.geometry("1500x900")
        
        self.gestor = GestorDatos()
        self.db_tareas = self.gestor.cargar_tareas()
        self.config = self.gestor.cargar_configuracion()
        
        self.db_tipo_tarea = ["Análisis de Datos", "Gestión del Personal", "Mediana Medica", "Mediana Odontologica", "Administrativo"]
        self.db_roles = ["Servicio de Salud", "Jefatura", "Encargado de Unidad", "Otro Encargado de Unidad", "Funcionario Administrativo", "Ninguno"]
        self.dias_semana = ["L", "M", "X", "J", "V", "S", "D"]

        style = ttk.Style()
        style.theme_use('clam')
        style.configure("TNotebook.Tab", padding=[15, 5], font=('Segoe UI', 10, 'bold'))
        style.configure("Treeview.Heading", font=('Segoe UI', 10, 'bold'), background="#d9d9d9")
        style.configure("Treeview", rowheight=28, font=('Segoe UI', 10))
        
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill='both', expand=True, padx=10, pady=10)

        self.tabs = {}
        nombres_pestanas = ["Central de Tareas", "Dashboard Diario", "Matriz Eisenhower", "Matriz Impacto vs Esfuerzo", "Bloque Semanal", "Histórico (Archivo)"]
        for nombre in nombres_pestanas:
            frame = ttk.Frame(self.notebook)
            self.tabs[nombre] = frame
            self.notebook.add(frame, text=nombre)

        self.build_central()
        self.build_dashboard()
        self.build_eisenhower()
        self.build_impacto_esfuerzo()
        self.build_bloque_semanal()
        self.build_historico()
        
        self.notebook.bind("<<NotebookTabChanged>>", lambda e: self.refresh_all_views())
        self.root.bind('<Control-n>', lambda e: self.abrir_modal_tarea())

        self.refresh_all_views()

    def sort_treeview(self, tree, col, descender):
        datos = [(tree.set(child, col), child) for child in tree.get_children('')]
        try: datos.sort(key=lambda t: float(t[0]), reverse=descender)
        except ValueError: datos.sort(reverse=descender)
        
        for indice, (val, child) in enumerate(datos):
            tree.move(child, '', indice)
        tree.heading(col, command=lambda: self.sort_treeview(tree, col, not descender))

    def aplicar_sorting(self, tree):
        for col in tree["columns"]:
            tree.heading(col, command=lambda c=col: self.sort_treeview(tree, c, False))

    def abrir_modal_config(self):
        modal = tk.Toplevel(self.root)
        modal.title("⚙️ Configuración de Capacidad y Feriados")
        modal.geometry("400x300")
        modal.transient(self.root)
        modal.grab_set()

        ttk.Label(modal, text="Horas Efectivas (Lun-Jue):").pack(pady=5)
        sp_lj = ttk.Spinbox(modal, from_=1.0, to=12.0, increment=0.5); sp_lj.set(self.config.horas_lunes_jueves); sp_lj.pack()
        
        ttk.Label(modal, text="Horas Efectivas (Viernes):").pack(pady=5)
        sp_v = ttk.Spinbox(modal, from_=1.0, to=12.0, increment=0.5); sp_v.set(self.config.horas_viernes); sp_v.pack()

        ttk.Label(modal, text="Feriados (formato dd-mm-yyyy separados por coma):").pack(pady=5)
        ent_feriados = ttk.Entry(modal, width=40); ent_feriados.insert(0, ",".join(self.config.feriados)); ent_feriados.pack()

        def guardar_config():
            self.config.horas_lunes_jueves = float(sp_lj.get())
            self.config.horas_viernes = float(sp_v.get())
            self.config.feriados = [f.strip() for f in ent_feriados.get().split(",") if f.strip()]
            self.gestor.guardar_configuracion(self.config)
            self.refresh_all_views()
            modal.destroy()

        ttk.Button(modal, text="Guardar Configuración", command=guardar_config).pack(pady=20)

    def abrir_modal_tarea(self, tarea_editar: Tarea = None):
        modal = tk.Toplevel(self.root)
        modal.title("✏️ Editar Tarea RACI" if tarea_editar else "➕ Nueva Tarea Avanzada (RACI)")
        modal.geometry("850x500")
        modal.transient(self.root)
        modal.grab_set()

        frame = ttk.Frame(modal, padding=15); frame.pack(fill='both', expand=True)

        ttk.Label(frame, text="Acción:").grid(row=0, column=0, sticky="e", pady=5)
        ent_nombre = ttk.Entry(frame, width=50); ent_nombre.grid(row=0, column=1, columnspan=3, sticky="w", pady=5)
        
        ttk.Label(frame, text="TIPO DE TAREA:").grid(row=1, column=0, sticky="e", pady=5)
        cb_tipo = ttk.Combobox(frame, values=self.db_tipo_tarea, state="readonly"); cb_tipo.grid(row=1, column=1, sticky="w", pady=5)
        
        # Módulo RACI
        lf_raci = ttk.LabelFrame(frame, text="Asignación RACI")
        lf_raci.grid(row=2, column=0, columnspan=4, sticky="ew", pady=10)
        
        ttk.Label(lf_raci, text="(R) Ejecuta:").grid(row=0, column=0, padx=5, pady=5)
        cb_r = ttk.Combobox(lf_raci, values=self.db_roles, state="readonly", width=18); cb_r.grid(row=0, column=1, padx=5)
        
        ttk.Label(lf_raci, text="(A) Aprueba:").grid(row=0, column=2, padx=5, pady=5)
        cb_a = ttk.Combobox(lf_raci, values=self.db_roles, state="readonly", width=18); cb_a.grid(row=0, column=3, padx=5)
        
        ttk.Label(lf_raci, text="(C) Consultado:").grid(row=1, column=0, padx=5, pady=5)
        cb_c = ttk.Combobox(lf_raci, values=self.db_roles, state="readonly", width=18); cb_c.grid(row=1, column=1, padx=5)
        
        ttk.Label(lf_raci, text="(I) Informado:").grid(row=1, column=2, padx=5, pady=5)
        cb_i = ttk.Combobox(lf_raci, values=self.db_roles, state="readonly", width=18); cb_i.grid(row=1, column=3, padx=5)

        ttk.Label(frame, text="Urg/Imp/Esf:").grid(row=3, column=0, sticky="e", pady=5)
        f_clas = ttk.Frame(frame); f_clas.grid(row=3, column=1, sticky="w", pady=5)
        cb_urg = ttk.Combobox(f_clas, values=["Alta", "Baja"], width=5, state="readonly"); cb_urg.pack(side="left", padx=1)
        cb_imp = ttk.Combobox(f_clas, values=["Alto", "Bajo"], width=5, state="readonly"); cb_imp.pack(side="left", padx=1)
        cb_esf = ttk.Combobox(f_clas, values=["Alto", "Bajo"], width=5, state="readonly"); cb_esf.pack(side="left", padx=1)

        ttk.Label(frame, text="Tiempo (Hrs):").grid(row=3, column=2, sticky="e", pady=5)
        sp_tiempo = ttk.Spinbox(frame, from_=0.1, to=8.0, increment=0.5, width=10); sp_tiempo.grid(row=3, column=3, sticky="w", pady=5)

        ttk.Label(frame, text="Rango Fecha:").grid(row=4, column=0, sticky="e", pady=5)
        f_fec = ttk.Frame(frame); f_fec.grid(row=4, column=1, sticky="w", pady=5)
        ent_ini = DateEntry(f_fec, width=10, date_pattern='dd-mm-yyyy'); ent_ini.pack(side="left")
        ttk.Label(f_fec, text=" a ").pack(side="left")
        ent_fin = DateEntry(f_fec, width=10, date_pattern='dd-mm-yyyy'); ent_fin.pack(side="left")

        ttk.Label(frame, text="Días Repetición:").grid(row=5, column=0, sticky="e", pady=5)
        f_dias = ttk.Frame(frame); f_dias.grid(row=5, column=1, columnspan=3, sticky="w", pady=5)
        vars_dias = []
        for i, d in enumerate(self.dias_semana):
            var = tk.IntVar(value=1 if i < 5 else 0)
            vars_dias.append(var)
            ttk.Checkbutton(f_dias, text=d, variable=var).pack(side="left", padx=5)

        ttk.Label(frame, text="Detalles/Notas:").grid(row=6, column=0, sticky="ne", pady=5)
        txt_notas = tk.Text(frame, width=50, height=3); txt_notas.grid(row=6, column=1, columnspan=3, sticky="w", pady=5)

        if tarea_editar:
            ent_nombre.insert(0, tarea_editar.tarea)
            cb_tipo.set(tarea_editar.tipo_tarea)
            cb_r.set(tarea_editar.raci_r); cb_a.set(tarea_editar.raci_a)
            cb_c.set(tarea_editar.raci_c); cb_i.set(tarea_editar.raci_i)
            cb_urg.set(tarea_editar.urgencia); cb_imp.set(tarea_editar.impacto); cb_esf.set(tarea_editar.esfuerzo)
            sp_tiempo.set(tarea_editar.tiempo_estimado)
            ent_ini.set_date(datetime.strptime(tarea_editar.fecha_inicio, "%d-%m-%Y").date())
            ent_fin.set_date(datetime.strptime(tarea_editar.fecha_fin, "%d-%m-%Y").date())
            txt_notas.insert("1.0", tarea_editar.subtareas)
            dias_edit = tarea_editar.dias_repeticion.split(",")
            for i, v in enumerate(vars_dias): v.set(1 if str(i) in dias_edit else 0)
        else:
            cb_tipo.current(0)
            cb_r.current(2); cb_a.current(1); cb_c.set("Ninguno"); cb_i.set("Ninguno")
            cb_urg.set("Alta"); cb_imp.set("Alto"); cb_esf.set("Bajo"); sp_tiempo.set("1.0")

        def guardar():
            if not ent_nombre.get(): return messagebox.showwarning("Aviso", "Nombre requerido")
            d_sel = ",".join([str(i) for i, var in enumerate(vars_dias) if var.get() == 1])
            
            if tarea_editar:
                tarea_editar.tarea = ent_nombre.get()
                tarea_editar.subtareas = txt_notas.get("1.0", tk.END).strip()
                tarea_editar.tipo_tarea = cb_tipo.get()
                tarea_editar.raci_r = cb_r.get(); tarea_editar.raci_a = cb_a.get()
                tarea_editar.raci_c = cb_c.get(); tarea_editar.raci_i = cb_i.get()
                tarea_editar.urgencia = cb_urg.get(); tarea_editar.impacto = cb_imp.get(); tarea_editar.esfuerzo = cb_esf.get()
                tarea_editar.fecha_inicio = ent_ini.get(); tarea_editar.fecha_fin = ent_fin.get()
                tarea_editar.dias_repeticion = d_sel
                tarea_editar.tiempo_estimado = float(sp_tiempo.get())
                self.gestor.actualizar_tarea(tarea_editar)
            else:
                nueva = Tarea(
                    id=0, check="[ ]", tarea=ent_nombre.get(), subtareas=txt_notas.get("1.0", tk.END).strip(),
                    tipo_tarea=cb_tipo.get(), estado="Pendiente", 
                    raci_r=cb_r.get(), raci_a=cb_a.get(), raci_c=cb_c.get(), raci_i=cb_i.get(),
                    urgencia=cb_urg.get(), impacto=cb_imp.get(), esfuerzo=cb_esf.get(),
                    fecha_inicio=ent_ini.get(), fecha_fin=ent_fin.get(), dias_repeticion=d_sel,
                    horario="Ambos", tiempo_estimado=float(sp_tiempo.get()), fechas_completadas=[]
                )
                t_insertada = self.gestor.insertar_tarea(nueva)
                self.db_tareas.append(t_insertada)
                
            self.refresh_all_views()
            modal.destroy()

        ttk.Button(frame, text="💾 Guardar Tarea RACI", command=guardar).grid(row=7, column=0, columnspan=4, pady=15)

    def mostrar_menu_contextual(self, event, tree):
        item_id = tree.identify_row(event.y)
        if item_id:
            tree.selection_set(item_id)
            tarea_id = int(tree.item(item_id, "tags")[1])
            tarea = next((t for t in self.db_tareas if t.id == tarea_id), None)
            
            menu = tk.Menu(self.root, tearoff=0)
            menu.add_command(label="✏️ Editar Tarea RACI", command=lambda: self.abrir_modal_tarea(tarea))
            menu.add_separator()
            menu.add_command(label="🗑️ Eliminar Tarea", command=lambda: self.eliminar_tarea(tarea))
            menu.post(event.x_root, event.y_root)

    def eliminar_tarea(self, tarea: Tarea):
        if messagebox.askyesno("Confirmar", f"¿Eliminar permanentemente '{tarea.tarea}'?"):
            self.gestor.eliminar_tarea(tarea.id)
            self.db_tareas.remove(tarea)
            self.refresh_all_views()

    def es_activa_en_fecha(self, tarea, fecha_evaluar: datetime.date):
        if tarea.estado == "Completada": return False 
        try:
            inicio = datetime.strptime(tarea.fecha_inicio, "%d-%m-%Y").date()
            fin = datetime.strptime(tarea.fecha_fin, "%d-%m-%Y").date()
            if inicio <= fecha_evaluar <= fin:
                dias = [int(d) for d in tarea.dias_repeticion.split(",") if d.strip()]
                if fecha_evaluar.weekday() in dias and fecha_evaluar.strftime("%d-%m-%Y") not in self.config.feriados:
                    return True
        except ValueError: pass 
        return False

    def obtener_incumplimientos(self, tarea, hoy_date: datetime.date):
        incumplimientos = 0
        try:
            inicio = datetime.strptime(tarea.fecha_inicio, "%d-%m-%Y").date()
            delta = (hoy_date - inicio).days
            for i in range(min(delta, 30)): 
                f_eval = inicio + timedelta(days=i)
                if f_eval < hoy_date and self.es_activa_en_fecha(tarea, f_eval):
                    f_str = f_eval.strftime("%d-%m-%Y")
                    if f_str not in tarea.fechas_completadas:
                        incumplimientos += 1
        except: pass
        return incumplimientos

    def build_central(self):
        tab = self.tabs["Central de Tareas"]
        
        f_top = ttk.Frame(tab)
        f_top.pack(fill='x', padx=5, pady=10)
        ttk.Button(f_top, text="➕ Nueva Tarea RACI (Ctrl+N)", command=self.abrir_modal_tarea).pack(side="left", padx=5)
        ttk.Button(f_top, text="⚙️ Configurar Capacidad", command=self.abrir_modal_config).pack(side="left", padx=5)
        ttk.Button(f_top, text="📊 Exportar BI (.csv)", command=lambda: self.gestor.exportar_excel(filedialog.asksaveasfilename(defaultextension=".csv"))).pack(side="right", padx=5)
        
        ttk.Label(f_top, text="Filtro (Ejecutor):").pack(side="right", padx=5)
        self.cb_filtro = ttk.Combobox(f_top, values=["Todos"] + self.db_roles, state="readonly"); self.cb_filtro.set("Todos")
        self.cb_filtro.pack(side="right", padx=5)
        self.cb_filtro.bind("<<ComboboxSelected>>", lambda e: self.refresh_central_view())

        cols = ("✔", "TAREA MAESTRA", "TIPO", "RACI (R/A)", "INICIO", "FIN", "HRS")
        self.tree_central = ttk.Treeview(tab, columns=cols, show="headings")
        self.tree_central.heading("✔", text="✔"); self.tree_central.column("✔", width=40, anchor="center", stretch=False)
        self.tree_central.heading("TAREA MAESTRA", text="TAREA MAESTRA"); self.tree_central.column("TAREA MAESTRA", width=350)
        self.tree_central.heading("TIPO", text="TIPO DE TAREA"); self.tree_central.column("TIPO", width=150, anchor="center")
        self.tree_central.heading("RACI (R/A)", text="RACI (Ejecuta/Aprueba)"); self.tree_central.column("RACI (R/A)", width=200, anchor="center")
        self.tree_central.heading("INICIO", text="FECHA INICIO"); self.tree_central.column("INICIO", width=100, anchor="center")
        self.tree_central.heading("FIN", text="FECHA FIN"); self.tree_central.column("FIN", width=100, anchor="center")
        self.tree_central.heading("HRS", text="HRS"); self.tree_central.column("HRS", width=60, anchor="center")
        
        self.tree_central.tag_configure('completada', background='#e6ffe6', foreground='#006400')
        self.tree_central.pack(fill='both', expand=True, padx=5, pady=5)
        
        self.aplicar_sorting(self.tree_central)
        self.tree_central.bind("<ButtonRelease-1>", self.toggle_check_global)
        self.tree_central.bind("<Button-3>", lambda e: self.mostrar_menu_contextual(e, self.tree_central))

    def toggle_check_global(self, event):
        region = self.tree_central.identify("region", event.x, event.y)
        if region == "cell" and self.tree_central.identify_column(event.x) == "#1":
            item_id = self.tree_central.focus()
            if item_id:
                tarea_id = int(self.tree_central.item(item_id, "tags")[1])
                tarea = next((t for t in self.db_tareas if t.id == tarea_id), None)
                if tarea:
                    if tarea.estado == "Pendiente":
                        tarea.estado = "Completada"; tarea.check = "[✓]"
                    else:
                        tarea.estado = "Pendiente"; tarea.check = "[ ]"
                    self.gestor.actualizar_tarea(tarea)
                    
                    raci_display = f"R: {tarea.raci_r[:10]} / A: {tarea.raci_a[:10]}"
                    self.tree_central.item(item_id, values=(tarea.check, tarea.tarea, tarea.tipo_tarea, raci_display, tarea.fecha_inicio, tarea.fecha_fin, tarea.tiempo_estimado), tags=('completada' if tarea.estado == "Completada" else 'normal', str(tarea.id)))
                    self.refresh_all_views(ignorar_central=True)

    def refresh_central_view(self):
        self.tree_central.delete(*self.tree_central.get_children())
        filtro = self.cb_filtro.get()
        for t in self.db_tareas:
            if t.estado == "Completada": continue 
            if filtro != "Todos" and t.raci_r != filtro: continue
            tags = ('completada' if t.check == "[✓]" else 'normal', str(t.id))
            raci_display = f"R: {t.raci_r[:10]} / A: {t.raci_a[:10]}"
            self.tree_central.insert("", "end", values=(t.check, t.tarea, t.tipo_tarea, raci_display, t.fecha_inicio, t.fecha_fin, t.tiempo_estimado), tags=tags)

    def build_dashboard(self):
        tab = self.tabs["Dashboard Diario"]
        paned = ttk.PanedWindow(tab, orient=tk.VERTICAL)
        paned.pack(fill='both', expand=True, padx=5, pady=5)
        
        frame_top = ttk.Frame(paned); paned.add(frame_top, weight=1)
        self.lbl_capacidad = ttk.Label(frame_top, text="Cálculo...", font=('Segoe UI', 13, 'bold'))
        self.lbl_capacidad.pack(side="left", padx=20, pady=20)

        self.fig, self.ax = plt.subplots(figsize=(5, 3), dpi=100)
        self.fig.patch.set_facecolor('#f4f4f4')
        self.canvas = FigureCanvasTkAgg(self.fig, master=frame_top)
        self.canvas.get_tk_widget().pack(side="right", fill="both", expand=True)

        frame_bottom = ttk.LabelFrame(paned, text="📋 Checklist Operativo de HOY (Click Izq: Completar | Click Der: Opciones)")
        paned.add(frame_bottom, weight=2)
        
        cols = ("✔", "TAREA", "INCUMPLIMIENTOS", "EJECUTOR (R)", "HRS", "ESTADO")
        self.tree_hoy = ttk.Treeview(frame_bottom, columns=cols, show="headings")
        self.tree_hoy.heading("✔", text="✔"); self.tree_hoy.column("✔", width=40, anchor="center", stretch=False)
        self.tree_hoy.heading("TAREA", text="TAREA PROGRAMADA"); self.tree_hoy.column("TAREA", width=350, anchor="w")
        self.tree_hoy.heading("INCUMPLIMIENTOS", text="FALLAS PASADAS"); self.tree_hoy.column("INCUMPLIMIENTOS", width=150, anchor="center")
        self.tree_hoy.heading("EJECUTOR (R)", text="EJECUTOR (R)"); self.tree_hoy.column("EJECUTOR (R)", width=150, anchor="center")
        self.tree_hoy.heading("HRS", text="HRS"); self.tree_hoy.column("HRS", width=60, anchor="center")
        self.tree_hoy.heading("ESTADO", text="ESTADO"); self.tree_hoy.column("ESTADO", width=100, anchor="center")
        
        self.tree_hoy.tag_configure('pendiente', background='#fff8e1') 
        self.tree_hoy.tag_configure('completada', background='#d4edda', foreground='#155724') 
        self.tree_hoy.tag_configure('alerta', background='#ffe6e6', foreground='#8b0000') 
        self.tree_hoy.pack(fill='both', expand=True, padx=5, pady=5)
        
        self.aplicar_sorting(self.tree_hoy)
        self.tree_hoy.bind("<ButtonRelease-1>", self.on_check_hoy)
        self.tree_hoy.bind("<Button-3>", lambda e: self.mostrar_menu_contextual(e, self.tree_hoy))

    def on_check_hoy(self, event):
        region = self.tree_hoy.identify("region", event.x, event.y)
        if region == "cell" and self.tree_hoy.identify_column(event.x) == "#1":
            item_id = self.tree_hoy.focus()
            if item_id:
                tarea_id = int(self.tree_hoy.item(item_id, "tags")[1])
                hoy_str = datetime.now().date().strftime("%d-%m-%Y")
                agregado = self.gestor.toggle_ejecucion(tarea_id, hoy_str)
                
                tarea = next((t for t in self.db_tareas if t.id == tarea_id), None)
                if agregado: tarea.fechas_completadas.append(hoy_str)
                else: tarea.fechas_completadas.remove(hoy_str)
                
                self.refresh_dashboard()

    def refresh_dashboard(self):
        hoy_date = datetime.now().date()
        hoy_str = hoy_date.strftime("%d-%m-%Y")
        
        items_existentes = {int(self.tree_hoy.item(child, "tags")[1]): child for child in self.tree_hoy.get_children('')}
        tareas_hoy_procesadas = []

        horas_pend = 0.0; horas_comp = 0.0; horas_por_tipo = {}; total_fallas = 0

        for t in self.db_tareas:
            if not self.es_activa_en_fecha(t, hoy_date): continue
            
            tareas_hoy_procesadas.append(t.id)
            completada = hoy_str in t.fechas_completadas
            fallas = self.obtener_incumplimientos(t, hoy_date)
            total_fallas += fallas

            estado_txt = "EJECUTADA" if completada else "Pendiente"
            check_txt = "[✓]" if completada else "[ ]"
            
            if completada: tags = ('completada', str(t.id))
            elif fallas > 0: tags = ('alerta', str(t.id))
            else: tags = ('pendiente', str(t.id))

            if completada: horas_comp += t.tiempo_estimado
            else:
                horas_pend += t.tiempo_estimado
                horas_por_tipo[t.tipo_tarea] = horas_por_tipo.get(t.tipo_tarea, 0) + t.tiempo_estimado
            
            vals = (check_txt, t.tarea, f"{fallas} días perdidos" if fallas>0 else "-", t.raci_r, t.tiempo_estimado, estado_txt)
            
            if t.id in items_existentes: self.tree_hoy.item(items_existentes[t.id], values=vals, tags=tags)
            else: self.tree_hoy.insert("", "end", values=vals, tags=tags)

        for t_id, child in items_existentes.items():
            if t_id not in tareas_hoy_procesadas: self.tree_hoy.delete(child)

        if hoy_str in self.config.feriados: cap_max = 0.0
        elif hoy_date.weekday() < 4: cap_max = self.config.horas_lunes_jueves
        elif hoy_date.weekday() == 4: cap_max = self.config.horas_viernes
        else: cap_max = 0.0

        t_asignado = horas_pend + horas_comp
        color = "red" if t_asignado > cap_max or total_fallas > 0 else "green"

        txt = (f"Capacidad Hoy: {cap_max} hrs | Asignado: {t_asignado} hrs\n"
               f"➔ Ejecutadas: {horas_comp} hrs | Pendientes: {horas_pend} hrs\n"
               f"⚠️ Alerta Operativa: {total_fallas} incumplimientos históricos detectados.")
        self.lbl_capacidad.config(text=txt, foreground=color)

        self.ax.clear()
        if horas_por_tipo:
            self.ax.pie(list(horas_por_tipo.values()), labels=list(horas_por_tipo.keys()), autopct='%1.1f%%', startangle=90, textprops={'fontsize': 8})
            self.ax.set_title("Esfuerzo Pendiente Hoy", fontsize=10, fontweight='bold')
        else: self.ax.text(0.5, 0.5, "Turno Libre o Completado", ha='center', va='center')
        self.canvas.draw()

    def build_eisenhower(self):
        tab = self.tabs["Matriz Eisenhower"]
        for i in range(2): tab.columnconfigure(i, weight=1); tab.rowconfigure(i, weight=1)
        self.lst_q1 = self._crear_cuadrante(tab, "HACER AHORA (Vence Hoy / Alto Impacto)", 0, 0, "#ffe6e6")
        self.lst_q2 = self._crear_cuadrante(tab, "PLANIFICAR (A largo plazo / Alto Impacto)", 0, 1, "#e6ffe6")
        self.lst_q3 = self._crear_cuadrante(tab, "DELEGAR (Alta Urgencia / Bajo Impacto)", 1, 0, "#ffffe6")
        self.lst_q4 = self._crear_cuadrante(tab, "ELIMINAR (Baja Urgencia / Bajo Impacto)", 1, 1, "#f2f2f2")

    def build_impacto_esfuerzo(self):
        tab = self.tabs["Matriz Impacto vs Esfuerzo"]
        for i in range(2): tab.columnconfigure(i, weight=1); tab.rowconfigure(i, weight=1)
        self.lst_ie_q1 = self._crear_cuadrante(tab, "VICTORIAS RÁPIDAS (Alto Impacto / Bajo Esfuerzo)", 0, 0, "#d4edda")
        self.lst_ie_q2 = self._crear_cuadrante(tab, "PROYECTOS MAYORES (Alto Impacto / Alto Esfuerzo)", 0, 1, "#fff3cd")
        self.lst_ie_q3 = self._crear_cuadrante(tab, "TAREAS DE RELLENO (Bajo Impacto / Bajo Esfuerzo)", 1, 0, "#e2e3e5")
        self.lst_ie_q4 = self._crear_cuadrante(tab, "TAREAS INGRATAS (Bajo Impacto / Alto Esfuerzo)", 1, 1, "#f8d7da")

    def _crear_cuadrante(self, parent, titulo, row, col, bg_color):
        f = ttk.LabelFrame(parent, text=titulo); f.grid(row=row, column=col, sticky="nsew", padx=5, pady=5)
        l = tk.Listbox(f, bg=bg_color, font=('Segoe UI', 11)); l.pack(fill='both', expand=True, padx=5, pady=5)
        return l

    def build_bloque_semanal(self):
        tab = self.tabs["Bloque Semanal"]
        self.tree_semana = ttk.Treeview(tab, columns=("FECHA", "TAREA", "EJECUTOR (R)", "TIEMPO"), show="headings")
        self.tree_semana.heading("FECHA", text="FECHA"); self.tree_semana.column("FECHA", width=150)
        self.tree_semana.heading("TAREA", text="TAREA A EJECUTAR"); self.tree_semana.column("TAREA", width=400)
        self.tree_semana.heading("EJECUTOR (R)", text="EJECUTOR (R)"); self.tree_semana.column("EJECUTOR (R)", width=150, anchor="center")
        self.tree_semana.heading("TIEMPO", text="HRS"); self.tree_semana.column("TIEMPO", width=80, anchor="center")
        self.tree_semana.pack(fill='both', expand=True, padx=10, pady=10)
        self.aplicar_sorting(self.tree_semana)
        self.tree_semana.bind("<Button-3>", lambda e: self.mostrar_menu_contextual(e, self.tree_semana))

    def build_historico(self):
        tab = self.tabs["Histórico (Archivo)"]
        self.tree_hist = ttk.Treeview(tab, columns=("TAREA", "TIPO", "APROBADOR (A)", "FIN"), show="headings")
        self.tree_hist.heading("TAREA", text="TAREA MAESTRA"); self.tree_hist.column("TAREA", width=400)
        self.tree_hist.heading("TIPO", text="TIPO DE TAREA"); self.tree_hist.column("TIPO", width=200, anchor="center")
        self.tree_hist.heading("APROBADOR (A)", text="APROBÓ (A)"); self.tree_hist.column("APROBADOR (A)", width=200, anchor="center")
        self.tree_hist.heading("FIN", text="FECHA CIERRE"); self.tree_hist.column("FIN", width=120, anchor="center")
        self.tree_hist.pack(fill='both', expand=True, padx=10, pady=10)
        self.aplicar_sorting(self.tree_hist)
        self.tree_hist.bind("<Button-3>", lambda e: self.mostrar_menu_contextual(e, self.tree_hist))

    def refresh_all_views(self, ignorar_central=False):
        if not ignorar_central: self.refresh_central_view()
        self.refresh_dashboard()
        
        hoy_date = datetime.now().date()
        activas = [t for t in self.db_tareas if t.estado != "Completada"]
        
        self.tree_hist.delete(*self.tree_hist.get_children())
        for t in [t for t in self.db_tareas if t.estado == "Completada"]:
            self.tree_hist.insert("", "end", values=(t.tarea, t.tipo_tarea, t.raci_a, t.fecha_fin), tags=('normal', str(t.id)))

        self.lst_q1.delete(0, tk.END); self.lst_q2.delete(0, tk.END)
        self.lst_q3.delete(0, tk.END); self.lst_q4.delete(0, tk.END)
        self.lst_ie_q1.delete(0, tk.END); self.lst_ie_q2.delete(0, tk.END)
        self.lst_ie_q3.delete(0, tk.END); self.lst_ie_q4.delete(0, tk.END)

        for t in activas:
            u, i, e = t.urgencia, t.impacto, t.esfuerzo
            es_vencida = False
            try:
                if datetime.strptime(t.fecha_fin, "%d-%m-%Y").date() <= hoy_date: es_vencida = True
            except: pass
            
            txt = f"[{t.tiempo_estimado}h] {t.tarea}"
            if es_vencida: self.lst_q1.insert(tk.END, f"🔥 {txt}")
            elif u == "Alta" and i == "Alto": self.lst_q1.insert(tk.END, txt)
            elif u == "Baja" and i == "Alto": self.lst_q2.insert(tk.END, txt)
            elif u == "Alta" and i == "Bajo": self.lst_q3.insert(tk.END, f"{txt} -> {t.raci_r}")
            else: self.lst_q4.insert(tk.END, txt)

            if i == "Alto" and e == "Bajo": self.lst_ie_q1.insert(tk.END, txt)
            elif i == "Alto" and e == "Alto": self.lst_ie_q2.insert(tk.END, txt)
            elif i == "Bajo" and e == "Bajo": self.lst_ie_q3.insert(tk.END, txt)
            else: self.lst_ie_q4.insert(tk.END, txt)

        self.tree_semana.delete(*self.tree_semana.get_children())
        dias = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
        for offset in range(7):
            f_eval = hoy_date + timedelta(days=offset)
            t_dia = [t for t in activas if self.es_activa_en_fecha(t, f_eval)]
            for t in t_dia:
                if not self.esta_completada_en_fecha(t, f_eval):
                    f_str = f"{dias[f_eval.weekday()]} ({f_eval.strftime('%d-%m-%Y')})"
                    self.tree_semana.insert("", "end", values=(f_str, t.tarea, t.raci_r, t.tiempo_estimado), tags=('normal', str(t.id)))
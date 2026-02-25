import sqlite3
import pandas as pd
import os
from datetime import datetime
from tkinter import messagebox
from modelos import Tarea, Configuracion
from dataclasses import asdict

class GestorDatos:
    def __init__(self, db_path="productividad_erp.db"):
        self.db_path = db_path
        self.crear_tablas()

    def conectar(self):
        return sqlite3.connect(self.db_path)

    def crear_tablas(self):
        conexion = self.conectar()
        cursor = conexion.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS tareas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tarea TEXT, subtareas TEXT, tipo_tarea TEXT,
                estado TEXT, raci_r TEXT, raci_a TEXT, raci_c TEXT, raci_i TEXT, 
                urgencia TEXT, impacto TEXT, esfuerzo TEXT, fecha_inicio TEXT,
                fecha_fin TEXT, dias_repeticion TEXT, horario TEXT,
                tiempo_estimado REAL
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS ejecuciones (
                tarea_id INTEGER,
                fecha TEXT,
                PRIMARY KEY (tarea_id, fecha),
                FOREIGN KEY (tarea_id) REFERENCES tareas (id) ON DELETE CASCADE
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS config (
                clave TEXT PRIMARY KEY, valor TEXT
            )
        ''')
        conexion.commit()
        conexion.close()

    def cargar_configuracion(self):
        conexion = self.conectar()
        cursor = conexion.cursor()
        cursor.execute("SELECT clave, valor FROM config")
        filas = cursor.fetchall()
        conexion.close()

        config = Configuracion()
        for clave, valor in filas:
            if clave == "horas_l_j": config.horas_lunes_jueves = float(valor)
            elif clave == "horas_v": config.horas_viernes = float(valor)
            elif clave == "feriados": config.feriados = valor.split(",") if valor else []
        return config

    def guardar_configuracion(self, config: Configuracion):
        conexion = self.conectar()
        cursor = conexion.cursor()
        feriados_str = ",".join(config.feriados)
        cursor.execute("REPLACE INTO config (clave, valor) VALUES ('horas_l_j', ?)", (str(config.horas_lunes_jueves),))
        cursor.execute("REPLACE INTO config (clave, valor) VALUES ('horas_v', ?)", (str(config.horas_viernes),))
        cursor.execute("REPLACE INTO config (clave, valor) VALUES ('feriados', ?)", (feriados_str,))
        conexion.commit()
        conexion.close()

    def cargar_tareas(self):
        conexion = self.conectar()
        cursor = conexion.cursor()
        cursor.execute("SELECT * FROM tareas")
        filas = cursor.fetchall()
        
        db_tareas = []
        for f in filas:
            cursor.execute("SELECT fecha FROM ejecuciones WHERE tarea_id = ?", (f[0],))
            fechas = [row[0] for row in cursor.fetchall()]
            
            estado_calc = f[4]
            check_calc = "[✓]" if estado_calc == "Completada" else "[ ]"
            
            t = Tarea(
                id=f[0], check=check_calc, tarea=f[1], subtareas=f[2], tipo_tarea=f[3],
                estado=estado_calc, raci_r=f[5], raci_a=f[6], raci_c=f[7], raci_i=f[8], 
                urgencia=f[9], impacto=f[10], esfuerzo=f[11], fecha_inicio=f[12], 
                fecha_fin=f[13], dias_repeticion=f[14], horario=f[15], 
                tiempo_estimado=f[16], fechas_completadas=fechas
            )
            db_tareas.append(t)
        conexion.close()
        return db_tareas

    def insertar_tarea(self, t: Tarea):
        conexion = self.conectar()
        cursor = conexion.cursor()
        cursor.execute('''
            INSERT INTO tareas (tarea, subtareas, tipo_tarea, estado, raci_r, raci_a, raci_c, raci_i, urgencia, impacto, esfuerzo, fecha_inicio, fecha_fin, dias_repeticion, horario, tiempo_estimado)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (t.tarea, t.subtareas, t.tipo_tarea, t.estado, t.raci_r, t.raci_a, t.raci_c, t.raci_i, t.urgencia, t.impacto, t.esfuerzo, t.fecha_inicio, t.fecha_fin, t.dias_repeticion, t.horario, t.tiempo_estimado))
        t.id = cursor.lastrowid
        conexion.commit()
        conexion.close()
        return t

    def actualizar_tarea(self, t: Tarea):
        conexion = self.conectar()
        cursor = conexion.cursor()
        cursor.execute('''
            UPDATE tareas SET tarea=?, subtareas=?, tipo_tarea=?, estado=?, raci_r=?, raci_a=?, raci_c=?, raci_i=?, urgencia=?, impacto=?, esfuerzo=?, fecha_inicio=?, fecha_fin=?, dias_repeticion=?, horario=?, tiempo_estimado=?
            WHERE id=?
        ''', (t.tarea, t.subtareas, t.tipo_tarea, t.estado, t.raci_r, t.raci_a, t.raci_c, t.raci_i, t.urgencia, t.impacto, t.esfuerzo, t.fecha_inicio, t.fecha_fin, t.dias_repeticion, t.horario, t.tiempo_estimado, t.id))
        conexion.commit()
        conexion.close()

    def eliminar_tarea(self, tarea_id):
        conexion = self.conectar()
        cursor = conexion.cursor()
        cursor.execute("PRAGMA foreign_keys = ON")
        cursor.execute("DELETE FROM tareas WHERE id=?", (tarea_id,))
        conexion.commit()
        conexion.close()

    def toggle_ejecucion(self, tarea_id: int, fecha_str: str):
        conexion = self.conectar()
        cursor = conexion.cursor()
        cursor.execute("SELECT 1 FROM ejecuciones WHERE tarea_id=? AND fecha=?", (tarea_id, fecha_str))
        existe = cursor.fetchone()
        
        if existe:
            cursor.execute("DELETE FROM ejecuciones WHERE tarea_id=? AND fecha=?", (tarea_id, fecha_str))
            agregado = False
        else:
            cursor.execute("INSERT INTO ejecuciones (tarea_id, fecha) VALUES (?, ?)", (tarea_id, fecha_str))
            agregado = True
        conexion.commit()
        conexion.close()
        return agregado

    def exportar_excel(self, ruta_destino):
        try:
            conexion = self.conectar()
            query = "SELECT * FROM tareas"
            df = pd.read_sql_query(query, conexion)
            conexion.close()
            df.to_csv(ruta_destino, index=False, sep=";", encoding="utf-8-sig")
            messagebox.showinfo("Éxito", "Exportado a Power BI correctamente.")
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo exportar:\n{e}")
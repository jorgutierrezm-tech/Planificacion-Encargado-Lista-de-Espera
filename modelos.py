from dataclasses import dataclass, field
from typing import List

@dataclass
class Tarea:
    id: int
    check: str             
    tarea: str
    subtareas: str
    tipo_tarea: str
    estado: str            
    raci_r: str            # Responsable (Ejecuta)
    raci_a: str            # Aprobador (Rinde cuentas)
    raci_c: str            # Consultado (Asesor)
    raci_i: str            # Informado (Notificado)
    urgencia: str
    impacto: str
    esfuerzo: str
    fecha_inicio: str      
    fecha_fin: str         
    dias_repeticion: str   
    horario: str           
    tiempo_estimado: float
    fechas_completadas: List[str] = field(default_factory=list)

@dataclass
class Configuracion:
    horas_lunes_jueves: float = 8.5
    horas_viernes: float = 7.5
    feriados: List[str] = field(default_factory=list)
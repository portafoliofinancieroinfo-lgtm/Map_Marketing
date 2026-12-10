"""Servidor HTTP FastAPI de Map_Marketing."""

from contextlib import asynccontextmanager
from pathlib import Path
import re
from typing import Any, Literal
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, field_validator

from Backend import base_datos, cola_gpu, colores, configuracion, rutas
from Modulos.Diseno import gestor_plantillas, marcas_piezas, tendencias_redes, tokens
from Modulos.Flujos import kanban
from Modulos.Ia import motores
from Modulos.Multimedia import generador_visual, procesador
from Modulos.Publicacion import canales
from Modulos.Redaccion import cliente_ollama
from Modulos.Render import exportador


@asynccontextmanager
async def ciclo_vida(_app: FastAPI):
    """Inicializa directorios y base SQLite al arrancar el servidor."""
    base_datos.inicializar_bd()
    yield


app = FastAPI(
    title="Map_Marketing API",
    version="0.1.0",
    lifespan=ciclo_vida,
)

# Defensa contra DNS rebinding: solo Host local ("testserver" es el del TestClient).
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"])
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5174",
        "http://127.0.0.1:5174",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(ValueError)
async def _valor_invalido(_peticion: Request, exc: ValueError) -> JSONResponse:
    return JSONResponse(status_code=400, content={"detail": str(exc)})


@app.exception_handler(LookupError)
@app.exception_handler(FileNotFoundError)
async def _no_encontrado(_peticion: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.exception_handler(RuntimeError)
async def _servicio_no_disponible(_peticion: Request, exc: RuntimeError) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": str(exc)})


class TareaEntrada(BaseModel):
    titulo: str = Field(..., min_length=1)
    descripcion: str = Field(default="")
    estado: str = Field(default="idea")
    prioridad: int = Field(default=2, ge=1, le=5)
    webhook_n8n: str = Field(default="")
    fecha_programada: str = Field(default="")


class TareaEstadoEntrada(BaseModel):
    estado: str
    notificar_n8n: bool = True
    fecha_programada: str | None = Field(default=None)


class MarcaEntrada(BaseModel):
    nombre: str = Field(..., min_length=1)
    paleta: dict[str, str] = Field(default_factory=dict)
    tipografia: dict[str, str] = Field(default_factory=dict)


class PiezaGuardarEntrada(BaseModel):
    titulo: str = Field(..., min_length=1)
    formato: str = Field(default="4:5")
    contenido: dict[str, Any] = Field(default_factory=dict)
    marca_id: int | None = Field(default=None)
    ruta_salida: str = Field(default="")


class RenderEntrada(BaseModel):
    plantilla_codigo: str = Field(default="fusion_m13", min_length=1)
    formato: str = Field(default="4:5")
    titular: str = Field(..., min_length=1)
    subtitulo: str = Field(default="")
    cta: str = Field(default="")
    etiqueta: str = Field(default="")
    variante: Literal["A", "B"] = Field(default="A")
    tema: Literal["oscuro", "claro"] = Field(default="oscuro")
    tipo_imagen: Literal["png", "webp"] = Field(default="png")
    nombre_archivo: str | None = Field(default=None)
    device_scale_factor: int = Field(default=1, ge=1, le=3)
    colores: dict[str, str] | None = Field(default=None)

    @field_validator("colores")
    @classmethod
    def _validar_colores(cls, valor: dict[str, str] | None) -> dict[str, str] | None:
        if valor is None:
            return None
        for clave, hexa in valor.items():
            if clave not in colores.CLAVES_COLOR_PIEZA or colores.normalizar_hex(hexa) is None:
                raise ValueError(f"Color invalido '{clave}': usa fondo, texto, primario o acento en #RRGGBB.")
        return valor


class CopyEntrada(BaseModel):
    tema: str = Field(..., min_length=1)
    formato: str = Field(default="4:5")
    tono: str = Field(default="directo")
    modelo: str = Field(default=configuracion.MODELO_REDACCION_DEFECTO)


class ValidacionMarcaEntrada(BaseModel):
    titular: str = Field(default="")
    subtitulo: str = Field(default="")
    cta: str = Field(default="")
    hashtags: list[str] | None = Field(default=None)
    max_hashtags: int = Field(default=5, ge=0, le=30)


class RepurposingEntrada(BaseModel):
    tema: str = Field(..., min_length=1)
    canales: list[str] | None = Field(default=None)
    webhook_n8n: str = Field(default="")


class IterarPiezaEntrada(BaseModel):
    tema: str = Field(..., min_length=1)
    formato: str = Field(default="4:5")
    tono: str = Field(default="directo")
    max_intentos: int = Field(default=3, ge=1, le=10)
    modelo: str = Field(default=configuracion.MODELO_REDACCION_DEFECTO)


class ProcesarMultimediaEntrada(BaseModel):
    ruta_video: str = Field(..., min_length=1)
    quemar_subtitulos: bool = Field(default=True)
    ruta_portada: str | None = Field(default=None)
    modelo_whisper: Literal["tiny", "base", "small", "medium"] = Field(default="small")
    idioma: str | None = Field(default=None, pattern=r"^[a-z]{2,3}$")
    encuadre: Literal["centro", "rostro"] = Field(default="centro")


class VisualImagenEntrada(BaseModel):
    prompt: str = Field(..., min_length=1)
    aspecto: str = Field(default="1:1")
    motor: str = Field(default="auto")


class VisualVideoEntrada(BaseModel):
    prompt: str = Field(..., min_length=1)
    aspecto: str = Field(default="9:16")
    duracion_segundos: int = Field(default=5, ge=5, le=8)


class VisualAnalizarImagenEntrada(BaseModel):
    nombre_archivo: str = Field(..., min_length=1)
    origen: str = Field(default="exportaciones")
    pregunta: str = Field(default="")


class ExportarWebEntrada(BaseModel):
    ruta_destino: str = Field(..., min_length=1)


class ReferenciaRedEntrada(BaseModel):
    url: str = Field(..., min_length=1)
    nombre: str = Field(default="")
    etiquetas: list[str] = Field(default_factory=list)
    notas: str = Field(default="")


class AutoIterarEntrada(BaseModel):
    modelo: str = Field(default=configuracion.MODELO_REDACCION_DEFECTO)


class PublicacionEnviarEntrada(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    canal: str = Field(..., min_length=1)
    titulo: str = Field(default="")
    texto_copy: str = Field(..., min_length=1, alias="copy")
    ruta_archivo: str | None = Field(default=None)
    destino: str | None = Field(default=None)
    simular: bool = Field(default=False)


def _asegurar_ia() -> None:
    """Arranca Ollama solo cuando una funcion de IA lo necesita."""
    try:
        motores.iniciar_motor("ollama")
    except (LookupError, OSError):
        pass


@app.get("/api/salud")
def obtener_salud() -> dict[str, Any]:
    """Verifica el estado del servidor, base de datos y lock de GPU."""
    return {
        "estado": "ok",
        "servicio": "Map_Marketing",
        "motor_gpu_activo": cola_gpu.cola_gpu.motor_activo,
    }


@app.get("/api/plantillas")
def obtener_plantillas() -> dict[str, Any]:
    """Lista las plantillas disponibles en Plantillas/ junto con los tokens base."""
    return {
        "tokens": tokens.obtener_tokens_estudio(),
        "plantillas": gestor_plantillas.listar_plantillas(),
    }


@app.get("/api/plantillas/{codigo}")
def obtener_plantilla_por_codigo(codigo: str) -> dict[str, Any]:
    """Obtiene una plantilla especifica por su codigo."""
    plantilla = gestor_plantillas.cargar_plantilla(codigo)
    if not plantilla:
        raise HTTPException(status_code=404, detail="Plantilla no encontrada")
    return plantilla


@app.get("/api/ia/motores")
def listar_motores_ia() -> dict[str, Any]:
    """Lista los motores de IA local configurados y si estan instalados y activos."""
    return {"motores": motores.listar_motores()}


@app.post("/api/ia/motores/{motor_id}/iniciar")
def iniciar_motor_ia(motor_id: str) -> dict[str, Any]:
    """Inicia un motor de IA local de la lista configurada (Ollama por defecto)."""
    try:
        return motores.iniciar_motor(motor_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except OSError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.post("/api/ia/motores/{motor_id}/detener")
def detener_motor_ia(motor_id: str) -> dict[str, Any]:
    """Apaga un motor de IA local (toggle Prender/Apagar de la UI)."""
    try:
        return motores.detener_motor(motor_id)
    except OSError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.get("/api/redaccion/estado")
def obtener_estado_redaccion() -> dict[str, Any]:
    """Verifica la disponibilidad del servidor local Ollama y sus modelos."""
    return cliente_ollama.verificar_salud_ollama()


@app.post("/api/redaccion/generar-copy")
def generar_copy_redaccion(datos: CopyEntrada) -> dict[str, Any]:
    """Genera copy estructurado para una pieza usando Ollama."""
    _asegurar_ia()
    return cliente_ollama.generar_copy_pieza(
        tema=datos.tema,
        formato=datos.formato,
        tono=datos.tono,
        modelo=datos.modelo,
    )


@app.post("/api/redaccion/validar-marca")
def validar_marca_redaccion(datos: ValidacionMarcaEntrada) -> dict[str, Any]:
    """Valida reglas deterministas de marca sobre titular, subtitulo, cta y hashtags."""
    return cliente_ollama.validar_reglas_marca(
        titular=datos.titular,
        subtitulo=datos.subtitulo,
        cta=datos.cta,
        hashtags=datos.hashtags,
        max_hashtags=datos.max_hashtags,
    )


@app.post("/api/redaccion/iterar-pieza")
def iterar_pieza_redaccion(datos: IterarPiezaEntrada) -> dict[str, Any]:
    """Genera copy con Ollama y re-intenta automaticamente hasta cumplir reglas de marca."""
    _asegurar_ia()
    return cliente_ollama.iterar_copy_con_reglas(
        tema=datos.tema,
        formato=datos.formato,
        tono=datos.tono,
        max_intentos=datos.max_intentos,
        modelo=datos.modelo,
    )


@app.get("/api/flujos/tareas")
def obtener_tareas_flujo(estado: str | None = None) -> dict[str, Any]:
    """Lista las tarjetas del tablero Kanban."""
    tareas = kanban.listar_tareas(estado=estado)
    return {"estados": list(kanban.ESTADOS_KANBAN), "tareas": tareas}


@app.post("/api/flujos/tareas", status_code=201)
def crear_tarea_flujo(datos: TareaEntrada) -> dict[str, Any]:
    """Crea una nueva tarjeta en el tablero Kanban."""
    tarea = kanban.crear_tarea(
        titulo=datos.titulo,
        descripcion=datos.descripcion,
        estado=datos.estado,
        prioridad=datos.prioridad,
        webhook_n8n=datos.webhook_n8n,
        fecha_programada=datos.fecha_programada,
    )
    return {"tarea": tarea}


@app.patch("/api/flujos/tareas/{tarea_id}")
def mover_tarea_flujo(tarea_id: int, datos: TareaEstadoEntrada) -> dict[str, Any]:
    """Cambia el estado de una tarjeta Kanban."""
    tarea = kanban.mover_tarea(
        tarea_id=tarea_id,
        nuevo_estado=datos.estado,
        notificar_n8n=datos.notificar_n8n,
        fecha_programada=datos.fecha_programada,
    )
    return {"tarea": tarea}


@app.delete("/api/flujos/tareas/{tarea_id}")
def eliminar_tarea_flujo(tarea_id: int) -> dict[str, Any]:
    """Elimina una tarjeta del tablero Kanban."""
    eliminada = kanban.eliminar_tarea(tarea_id=tarea_id)
    return {"eliminada": eliminada, "id": tarea_id}


@app.post("/api/flujos/repurposing", status_code=201)
def planificar_repurposing_flujo(datos: RepurposingEntrada) -> dict[str, Any]:
    """Crea tarjetas Kanban de repurposing para los canales indicados o por defecto."""
    tareas_creadas = kanban.planificar_repurposing(
        tema=datos.tema,
        canales=datos.canales,
        webhook_n8n=datos.webhook_n8n,
    )
    return {"tareas_creadas": tareas_creadas}


def _sanitizar_nombre_archivo(nombre: str | None, plantilla: str, formato: str) -> str:
    """Genera un nombre de archivo seguro sin separadores de ruta."""
    if nombre:
        base = Path(nombre).stem
        limpio = re.sub(r"[^a-zA-Z0-9_-]+", "_", base).strip("_")
        if limpio:
            return limpio
    formato_limpio = formato.replace(":", "x")
    plantilla_limpia = re.sub(r"[^a-zA-Z0-9_-]+", "_", plantilla).strip("_") or "pieza"
    return f"{plantilla_limpia}_{formato_limpio}_{uuid4().hex[:8]}"


@app.post("/api/render/exportar")
def exportar_render(datos: RenderEntrada) -> dict[str, Any]:
    """Compila la pieza HTML con tokens M13 y la renderiza con Playwright."""
    ruta_tokens = rutas.PLANTILLAS / "tokens_m13.css"
    tokens_css = ruta_tokens.read_text(encoding="utf-8") if ruta_tokens.exists() else ""

    nombre_limpio = _sanitizar_nombre_archivo(
        datos.nombre_archivo,
        datos.plantilla_codigo,
        datos.formato,
    )

    html_pieza = exportador.compilar_html_pieza(datos.model_dump(), tokens_css)
    resultado = exportador.exportar_pieza_html(
        html_contenido=html_pieza,
        nombre_archivo=nombre_limpio,
        formato=datos.formato,
        tipo_imagen=datos.tipo_imagen,
        device_scale_factor=datos.device_scale_factor,
    )

    archivo = resultado.get("archivo", f"{nombre_limpio}.{datos.tipo_imagen}")
    return {
        "renderizado": resultado["renderizado"],
        "estado": resultado["estado"],
        "formato": resultado["formato"],
        "dimensiones": resultado["dimensiones"],
        "archivo": archivo,
        "url_descarga": f"/api/render/exportaciones/{archivo}",
        "ruta_salida": resultado.get("ruta_salida") or resultado.get("ruta_prevista"),
    }


@app.get("/api/render/exportaciones")
def obtener_exportaciones() -> dict[str, Any]:
    """Lista las exportaciones disponibles ordenadas por fecha descendente."""
    return {"exportaciones": exportador.listar_exportaciones()}


@app.get("/api/render/exportaciones/{nombre_archivo}")
def descargar_exportacion(nombre_archivo: str) -> FileResponse:
    """Descarga una exportacion generada validando que no escape de EXPORTACIONES."""
    if not nombre_archivo or Path(nombre_archivo).name != nombre_archivo:
        raise HTTPException(status_code=400, detail="Nombre de archivo invalido")

    carpeta_base = rutas.EXPORTACIONES.resolve()
    ruta_objetivo = (carpeta_base / nombre_archivo).resolve()
    if ruta_objetivo.parent != carpeta_base:
        raise HTTPException(status_code=400, detail="Ruta de archivo no permitida")
    if not ruta_objetivo.is_file():
        raise HTTPException(status_code=404, detail="Exportacion no encontrada")

    media_type = "image/webp" if ruta_objetivo.suffix.lower() == ".webp" else "image/png"
    return FileResponse(path=ruta_objetivo, media_type=media_type, filename=ruta_objetivo.name)


@app.get("/api/multimedia/estado")
def obtener_estado_multimedia() -> dict[str, Any]:
    """Verifica disponibilidad de FFmpeg, Faster-Whisper y cola_gpu."""
    return procesador.estado_multimedia()


@app.post("/api/multimedia/procesar")
def procesar_multimedia(datos: ProcesarMultimediaEntrada) -> dict[str, Any]:
    """Prepara o ejecuta el recorte vertical 9:16 con subtitulos ASS y portada opcional."""
    return procesador.procesar_clip_vertical(
        ruta_video=datos.ruta_video,
        quemar_subtitulos=datos.quemar_subtitulos,
        ruta_portada=datos.ruta_portada,
        modelo_whisper=datos.modelo_whisper,
        idioma=datos.idioma,
        encuadre=datos.encuadre,
        modelo_ollama_previo=configuracion.MODELO_REDACCION_DEFECTO,
    )


@app.get("/api/multimedia/visual/estado")
def obtener_estado_motor_visual() -> dict[str, Any]:
    """Informa disponibilidad de Gemini Imagen/Veo (nube), ComfyUI local y Gemma 3 vision."""
    return generador_visual.estado_motor_visual()


@app.post("/api/multimedia/visual/imagen")
def generar_imagen_visual_ia(datos: VisualImagenEntrada) -> dict[str, Any]:
    """Genera una fotografia/imagen de marketing usando motor visual dedicado."""
    return generador_visual.generar_imagen_marketing(
        prompt=datos.prompt,
        aspecto=datos.aspecto,
        motor=datos.motor,
    )


@app.post("/api/multimedia/visual/video")
def generar_video_visual_ia(datos: VisualVideoEntrada) -> dict[str, Any]:
    """Solicita generacion de video de marketing en la nube (Gemini Veo)."""
    return generador_visual.generar_video_marketing(
        prompt=datos.prompt,
        aspecto=datos.aspecto,
        duracion_segundos=datos.duracion_segundos,
    )


@app.post("/api/multimedia/visual/analizar-imagen")
def analizar_imagen_visual_gemma(datos: VisualAnalizarImagenEntrada) -> dict[str, Any]:
    """Analiza una imagen exportada o captura usando gemma3:4b local."""
    _asegurar_ia()
    return generador_visual.analizar_imagen_con_gemma(
        nombre_archivo=datos.nombre_archivo,
        origen=datos.origen,
        pregunta=datos.pregunta,
    )


@app.post("/api/diseno/exportar-web")
def exportar_kit_web_diseno(datos: ExportarWebEntrada) -> dict[str, Any]:
    """Exporta tokens_m13.css y tokens_estudio.json hacia <ruta_destino>/Map_Studio_Tokens/."""
    return gestor_plantillas.exportar_kit_web(datos.ruta_destino)


@app.get("/api/diseno/marcas")
def listar_marcas_diseno() -> dict[str, Any]:
    """Lista los Brand Kits guardados."""
    return {"marcas": marcas_piezas.listar_marcas()}


@app.post("/api/diseno/marcas", status_code=201)
def crear_marca_diseno(datos: MarcaEntrada) -> dict[str, Any]:
    """Crea un Brand Kit."""
    return {"marca": marcas_piezas.crear_marca(datos.nombre, datos.paleta, datos.tipografia)}


@app.delete("/api/diseno/marcas/{marca_id}")
def eliminar_marca_diseno(marca_id: int) -> dict[str, Any]:
    """Elimina un Brand Kit."""
    return marcas_piezas.eliminar_marca(marca_id)


@app.get("/api/diseno/piezas")
def listar_piezas_diseno() -> dict[str, Any]:
    """Lista las piezas guardadas en base de datos."""
    return {"piezas": marcas_piezas.listar_piezas()}


@app.post("/api/diseno/piezas", status_code=201)
def guardar_pieza_diseno(datos: PiezaGuardarEntrada) -> dict[str, Any]:
    """Guarda una pieza (incluyendo slides de carrusel)."""
    return {
        "pieza": marcas_piezas.guardar_pieza(
            titulo=datos.titulo,
            formato=datos.formato,
            contenido=datos.contenido,
            marca_id=datos.marca_id,
            ruta_salida=datos.ruta_salida,
        )
    }


@app.delete("/api/diseno/piezas/{pieza_id}")
def eliminar_pieza_diseno(pieza_id: int) -> dict[str, Any]:
    """Elimina una pieza guardada."""
    return marcas_piezas.eliminar_pieza(pieza_id)


@app.get("/api/diseno/tendencias")
def buscar_tendencias_diseno(q: str = "", categoria: str = "todas", limite: int = 12) -> dict[str, Any]:
    """Busca tendencias de diseno y marketing con fuente y fecha reales."""
    return tendencias_redes.buscar_tendencias(consulta=q, categoria=categoria, limite=limite)


@app.get("/api/diseno/referencias-redes")
def listar_referencias_redes_diseno(plataforma: str | None = None) -> dict[str, Any]:
    """Lista las referencias de canales y paginas de redes sociales."""
    return {"referencias": tendencias_redes.listar_referencias_redes(plataforma=plataforma)}


@app.post("/api/diseno/referencias-redes", status_code=201)
def crear_referencia_red_diseno(datos: ReferenciaRedEntrada) -> dict[str, Any]:
    """Guarda un canal o pagina de red social por URL."""
    return {
        "referencia": tendencias_redes.crear_referencia_red(
            url=datos.url,
            nombre=datos.nombre,
            etiquetas=datos.etiquetas,
            notas=datos.notas,
        )
    }


@app.delete("/api/diseno/referencias-redes/{referencia_id}")
def eliminar_referencia_red_diseno(referencia_id: int) -> dict[str, Any]:
    """Elimina una referencia de red social."""
    return tendencias_redes.eliminar_referencia_red(referencia_id)


@app.get("/api/diseno/activos")
def listar_activos_diseno() -> dict[str, Any]:
    """Lista imagenes y videos exportados en Datos/Exportaciones."""
    return {"activos": marcas_piezas.listar_activos_exportados()}


@app.post("/api/estudio/auto-iterar")
def auto_iterar_estudio(datos: AutoIterarEntrada | None = None) -> dict[str, Any]:
    """Evalua plantillas y propone variantes A/B con Ollama."""
    modelo = datos.modelo if datos is not None else configuracion.MODELO_REDACCION_DEFECTO
    _asegurar_ia()
    plantillas = gestor_plantillas.listar_plantillas()
    resultado = cliente_ollama.ciclo_auto_mejora_estudio(
        plantillas=plantillas,
        referentes=[],
        modelo=modelo,
    )
    if resultado.get("estado") == "ollama_offline":
        raise HTTPException(
            status_code=503,
            detail=resultado.get("detalle", "Ollama no disponible"),
        )
    return resultado


@app.get("/api/publicacion/estado")
def obtener_estado_publicacion() -> dict[str, Any]:
    """Devuelve el estado de configuracion de los canales sin exponer secretos."""
    return canales.estado_canales()


@app.post("/api/publicacion/enviar")
def enviar_publicacion(datos: PublicacionEnviarEntrada) -> dict[str, Any]:
    """Publica o simula una pieza en el canal indicado."""
    return canales.publicar_en_canal(
        canal=datos.canal,
        titulo=datos.titulo,
        copy=datos.texto_copy,
        ruta_archivo=datos.ruta_archivo,
        destino=datos.destino,
        simular=datos.simular,
    )


_dir_ui_dist = rutas.RAIZ / "Ui" / "dist"
if _dir_ui_dist.is_dir():
    app.mount("/", StaticFiles(directory=str(_dir_ui_dist), html=True), name="ui_estatica")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("Api.servidor:app", host="127.0.0.1", port=8766, reload=False)

import { useEffect, useState } from "react";
import {
  Film,
  Kanban,
  LayoutTemplate,
  Loader2,
  Palette,
  PenTool,
  Power,
  RefreshCw,
  Send,
  Sparkles,
  TrendingUp,
} from "lucide-react";
import {
  crearTareaFlujo,
  detenerMotorIA,
  eliminarTareaFlujo,
  iniciarMotorIA,
  moverTareaFlujo,
  obtenerMotoresIA,
  obtenerPlantillas,
  obtenerSalud,
  obtenerTareasFlujo,
  planificarRepurposing,
  type MotorIA,
} from "./Base/api";
import {
  aplicarTemaEstudio,
  leerTemaEstudio,
  type TemaEstudio,
} from "./Base/preferencias";
import type {
  EstadoKanban,
  PiezaActiva,
  PlantillaEstudio,
  SaludServidor,
  TareaFlujo,
} from "./Base/tipos";
import { EstudioVisualIA } from "./Modulos/Diseno/EstudioVisualIA";
import { TendenciasRedes } from "./Modulos/Diseno/TendenciasRedes";
import { Flujos } from "./Modulos/Flujos/Flujos";
import { Lienzo } from "./Modulos/Lienzo/Lienzo";
import { MediaLab } from "./Modulos/MediaLab/MediaLab";
import { Plantillas } from "./Modulos/Plantillas/Plantillas";
import { Publicacion } from "./Modulos/Publicacion/Publicacion";

type VistaMarketing =
  | "lienzo"
  | "visual_ia"
  | "tendencias"
  | "medialab"
  | "disenos"
  | "flujos"
  | "publicar";

const ELEMENTOS_NAV: Array<{
  id: VistaMarketing;
  etiqueta: string;
  subtitulo: string;
  icono: typeof Palette;
}> = [
  {
    id: "lienzo",
    etiqueta: "Lienzo",
    subtitulo: "Editor visual de publicaciones, formatos de redes y exportacion.",
    icono: PenTool,
  },
  {
    id: "visual_ia",
    etiqueta: "Estudio Visual IA",
    subtitulo: "Generacion de imagenes, video IA y analisis visual de piezas.",
    icono: Sparkles,
  },
  {
    id: "tendencias",
    etiqueta: "Referencias Redes",
    subtitulo: "Tendencias de marketing y canales de referencia en redes sociales.",
    icono: TrendingUp,
  },
  {
    id: "medialab",
    etiqueta: "Media Lab",
    subtitulo: "Clips verticales 9:16, subtitulos automaticos y encuadre.",
    icono: Film,
  },
  {
    id: "disenos",
    etiqueta: "Mis Disenos",
    subtitulo: "Plantillas, Brand Kits, piezas guardadas y activos exportados.",
    icono: LayoutTemplate,
  },
  {
    id: "flujos",
    etiqueta: "Flujos Kanban",
    subtitulo: "Tablero de campanas, repurposing multi-canal y calendario.",
    icono: Kanban,
  },
  {
    id: "publicar",
    etiqueta: "Publicar",
    subtitulo: "Envio y simulacion de publicaciones en canales configurados.",
    icono: Send,
  },
];

const TEMAS_ESTUDIO: Array<{
  id: TemaEstudio;
  etiqueta: string;
  muestra: string;
}> = [
  { id: "grafito", etiqueta: "Grafito", muestra: "linear-gradient(135deg, #1e293b 50%, #3b82f6 50%)" },
  { id: "negro", etiqueta: "Negro", muestra: "linear-gradient(135deg, #09090b 50%, #52525b 50%)" },
  { id: "esmeralda", etiqueta: "Esmeralda", muestra: "linear-gradient(135deg, #064e3b 50%, #10b981 50%)" },
  { id: "purpura", etiqueta: "Púrpura", muestra: "linear-gradient(135deg, #12084a 50%, #a855f7 50%)" },
];

const PIEZA_INICIAL: PiezaActiva = {
  codigo: "m13-fusion",
  arquetipo: "m13-fusion",
  formato: "4:5",
  variante: "A",
  etiqueta: "TU MARCA",
  titular: "Tu próxima gran idea empieza aquí",
  subtitulo: "Cuéntalo en una frase corta y clara para que todos lo entiendan.",
  cta: "Descubre más",
  contraste_claro: false,
};

export function App() {
  const [vista, setVista] = useState<VistaMarketing>("lienzo");
  const [pieza, setPieza] = useState<PiezaActiva>(PIEZA_INICIAL);

  const [salud, setSalud] = useState<SaludServidor>({
    estado: "cargando",
    servicio: "Map_Marketing",
    motor_gpu_activo: null,
    modo_offline: true,
  });
  const [tema, setTema] = useState<TemaEstudio>(() => leerTemaEstudio());
  const [motoresIA, setMotoresIA] = useState<MotorIA[]>([]);
  const [cargandoIA, setCargandoIA] = useState(true);
  const [accionIA, setAccionIA] = useState<"prender" | "apagar" | null>(null);
  const [mensajeIA, setMensajeIA] = useState<string | null>(null);
  const [plantillas, setPlantillas] = useState<PlantillaEstudio[]>([]);
  const [tareas, setTareas] = useState<TareaFlujo[]>([]);
  const [cargandoInicial, setCargandoInicial] = useState(true);
  const [errorPlantillas, setErrorPlantillas] = useState<string | null>(null);
  const [errorTareas, setErrorTareas] = useState<string | null>(null);

  useEffect(() => {
    aplicarTemaEstudio(tema);
  }, [tema]);

  async function cargarEstadoIA() {
    setCargandoIA(true);
    try {
      const resMotores = await obtenerMotoresIA();
      if (resMotores.ok) {
        setMotoresIA(resMotores.datos);
      }
    } finally {
      setCargandoIA(false);
    }
  }

  async function cargarDatosEstudio() {
    setCargandoInicial(true);
    setCargandoIA(true);
    try {
      const [resSalud, resPlantillas, resTareas, resMotores] = await Promise.all([
        obtenerSalud(),
        obtenerPlantillas(),
        obtenerTareasFlujo(),
        obtenerMotoresIA(),
      ]);
      setSalud(resSalud);
      if (resPlantillas.ok) setPlantillas(resPlantillas.datos.plantillas);
      if (resTareas.ok) setTareas(resTareas.datos.tareas);
      if (resMotores.ok) setMotoresIA(resMotores.datos);
      setErrorPlantillas(resPlantillas.ok ? null : resPlantillas.error);
      setErrorTareas(resTareas.ok ? null : resTareas.error);
    } finally {
      setCargandoInicial(false);
      setCargandoIA(false);
    }
  }

  async function manejarAlternarIA() {
    const apagar = ollamaActivo;
    const motorObjetivo =
      motoresIA.find((m) => m.id === "ollama")?.id ??
      motoresIA.find((m) => (apagar ? m.activo : m.instalado && !m.activo))?.id ??
      "ollama";

    setAccionIA(apagar ? "apagar" : "prender");
    setMensajeIA(null);
    try {
      const res = apagar
        ? await detenerMotorIA(motorObjetivo)
        : await iniciarMotorIA(motorObjetivo);
      const [resSalud] = await Promise.all([obtenerSalud(), cargarEstadoIA()]);
      setSalud(resSalud);
      if (!res.ok) {
        setMensajeIA(
          res.error ??
            (apagar
              ? "No se pudo apagar la IA local."
              : "No se pudo prender la IA local.")
        );
      } else {
        setMensajeIA(apagar ? "IA local apagada." : "IA local encendida.");
      }
    } finally {
      setAccionIA(null);
    }
  }

  useEffect(() => {
    void cargarDatosEstudio();
  }, []);

  function actualizarPieza(parcial: Partial<PiezaActiva>) {
    setPieza((previa) => ({ ...previa, ...parcial }));
  }

  function cargarPlantillaEnLienzo(plantilla: PlantillaEstudio) {
    setPieza({
      codigo: plantilla.codigo,
      arquetipo: plantilla.arquetipo,
      formato: plantilla.formato_base,
      variante: "A",
      etiqueta: plantilla.etiqueta,
      titular: plantilla.titular_ejemplo,
      subtitulo: plantilla.subtitulo_ejemplo,
      cta: plantilla.cta_ejemplo,
      contraste_claro: plantilla.contraste_claro,
    });
    setVista("lienzo");
  }

  async function manejarCrearTarea(entrada: {
    titulo: string;
    descripcion: string;
    estado: EstadoKanban;
    prioridad: number;
    webhook_n8n: string;
    fecha_programada?: string;
  }): Promise<string | null> {
    const resultado = await crearTareaFlujo(entrada);
    if (!resultado.ok) return resultado.error;
    const tarea = resultado.datos;
    setTareas((previas) => [tarea, ...previas]);
    return null;
  }

  async function manejarMoverTarea(
    tareaId: number,
    nuevoEstado: EstadoKanban
  ): Promise<string | null> {
    const resultado = await moverTareaFlujo(tareaId, nuevoEstado, true);
    if (!resultado.ok) return resultado.error;
    const tarea = resultado.datos;
    setTareas((previas) => previas.map((item) => (item.id === tareaId ? tarea : item)));
    return null;
  }

  async function manejarEliminarTarea(tareaId: number): Promise<string | null> {
    const resultado = await eliminarTareaFlujo(tareaId);
    if (!resultado.ok) return resultado.error;
    if (resultado.datos.eliminada) {
      setTareas((previas) => previas.filter((item) => item.id !== tareaId));
      return null;
    }
    return "El servidor no elimino la tarea.";
  }

  async function manejarPlanificarRepurposing(entrada: {
    tema: string;
    canales?: string[];
    webhook_n8n?: string;
  }): Promise<{ ok: boolean; cantidad: number; error: string | null }> {
    const resultado = await planificarRepurposing(entrada);
    if (!resultado.ok) {
      return { ok: false, cantidad: 0, error: resultado.error };
    }

    const resTareas = await obtenerTareasFlujo();
    if (resTareas.ok) setTareas(resTareas.datos.tareas);
    setErrorTareas(resTareas.ok ? null : resTareas.error);

    return { ok: true, cantidad: resultado.datos.length, error: null };
  }

  const vistaActual =
    ELEMENTOS_NAV.find((item) => item.id === vista) ?? ELEMENTOS_NAV[0];

  const motorOllama = motoresIA.find((m) => m.id === "ollama");
  const ollamaActivo = Boolean(motorOllama?.activo);
  const sinDatosIA = cargandoIA && motoresIA.length === 0;
  const textoEstadoIA = sinDatosIA ? "Comprobando…" : ollamaActivo ? "Activa" : "Apagada";
  const cambiandoIA = accionIA !== null;

  return (
    <div className="estudio-marco">
      <aside className="barra-lateral">
        <div>
          <div className="marca-estudio">
            <div className="marca-emblema">
              <Palette size={16} />
            </div>
            <div>
              <p className="marca-nombre">Map_Marketing</p>
              <p className="marca-sub">Estudio de Marketing · IA Local</p>
            </div>
          </div>

          <nav className="nav-lista" aria-label="Navegacion principal">
            {ELEMENTOS_NAV.map((item) => {
              const Icono = item.icono;
              return (
                <button
                  key={item.id}
                  type="button"
                  className={`nav-boton ${vista === item.id ? "activo" : ""}`}
                  onClick={() => setVista(item.id)}
                >
                  <Icono size={16} />
                  <span>{item.etiqueta}</span>
                </button>
              );
            })}
          </nav>
        </div>

        <div className="estado-sistema">
          <div className="estado-fila">
            <span>Servidor</span>
            <span
              className={`pildora-estado ${
                salud.estado === "cargando" ? "" : salud.modo_offline ? "offline" : "en-linea"
              }`}
            >
              {salud.estado === "cargando" ? "Conectando…" : salud.modo_offline ? "Sin conexión" : "Conectado"}
            </span>
          </div>
          <div className="estado-fila">
            <span>Tarjeta gráfica</span>
            <span style={{ fontSize: "12px" }}>
              {salud.motor_gpu_activo ? `Ocupada (${salud.motor_gpu_activo})` : "Libre"}
            </span>
          </div>

          <div className="estado-divisor" />

          <div className="estado-ia-bloque">
            <div className="estado-fila">
              <span>Ollama (Local)</span>
              <span
                className={`pildora-estado ${
                  sinDatosIA ? "" : ollamaActivo ? "disponible" : "offline"
                }`}
              >
                {textoEstadoIA}
              </span>
            </div>

            <div className="estado-ia-acciones">
              <button
                type="button"
                className={`boton-prender-ia ${ollamaActivo ? "activo" : ""}`}
                disabled={cambiandoIA}
                onClick={() => void manejarAlternarIA()}
              >
                {cambiandoIA ? (
                  <>
                    <Loader2 size={12} className="icono-girando" />
                    <span>{accionIA === "apagar" ? "Apagando…" : "Prendiendo…"}</span>
                  </>
                ) : (
                  <>
                    <Power size={12} />
                    <span>{ollamaActivo ? "Apagar Ollama" : "Prender Ollama"}</span>
                  </>
                )}
              </button>
            </div>

            {mensajeIA && <p className="estado-ia-nota">{mensajeIA}</p>}
          </div>

          <div className="estado-divisor" />

          <div className="selector-tema-fila">
            <span>Tema</span>
            <div className="selector-tema-bolitas" role="group" aria-label="Selector de tema de color">
              {TEMAS_ESTUDIO.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  title={item.etiqueta}
                  aria-label={`Tema ${item.etiqueta}`}
                  aria-pressed={tema === item.id}
                  className={`boton-tema ${tema === item.id ? "activo" : ""}`}
                  style={{ background: item.muestra }}
                  onClick={() => setTema(item.id)}
                />
              ))}
            </div>
          </div>
        </div>
      </aside>

      <main className="zona-contenido">
        <header className="cabecera-vista">
          <div>
            <h1 className="titulo-display">{vistaActual.etiqueta}</h1>
            <p className="subtitulo-vista">{vistaActual.subtitulo}</p>
          </div>

          <button
            type="button"
            className="boton-secundario"
            disabled={cargandoInicial}
            onClick={() => void cargarDatosEstudio()}
          >
            <RefreshCw size={14} />
            <span>Actualizar</span>
          </button>
        </header>

        <section className="cuerpo-vista">
          <div hidden={vista !== "lienzo"}>
            <Lienzo pieza={pieza} onActualizarPieza={actualizarPieza} />
          </div>

          <div hidden={vista !== "visual_ia"}>
            <EstudioVisualIA />
          </div>

          <div hidden={vista !== "tendencias"}>
            <TendenciasRedes />
          </div>

          <div hidden={vista !== "medialab"}>
            <MediaLab salud={salud} />
          </div>

          <div hidden={vista !== "disenos"}>
            <Plantillas
              plantillas={plantillas}
              cargando={cargandoInicial}
              error={errorPlantillas}
              onCargarEnLienzo={cargarPlantillaEnLienzo}
            />
          </div>

          <div hidden={vista !== "flujos"}>
            <Flujos
              tareas={tareas}
              cargando={cargandoInicial}
              error={errorTareas}
              onCrearTarea={manejarCrearTarea}
              onMoverTarea={manejarMoverTarea}
              onEliminarTarea={manejarEliminarTarea}
              onPlanificarRepurposing={manejarPlanificarRepurposing}
            />
          </div>

          <div hidden={vista !== "publicar"}>
            <Publicacion />
          </div>
        </section>
      </main>
    </div>
  );
}

export default App;

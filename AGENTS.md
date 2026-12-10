# AGENTS.md — Map_Marketing

Contrato operativo para agentes de código en `Map_Marketing` (`c:\Proyectos\Map_Marketing`).

## Propósito del repositorio
Estudio independiente de diseño, multimedia, redacción, planificación Kanban y publicación de contenido de marketing de la familia Maps (`Api/` en FastAPI sobre `127.0.0.1:8766` + `Ui/` en React/TypeScript/Vite sobre `127.0.0.1:5174`).

## Arquitectura y fronteras
Flujo unidireccional estricto: `Api/ -> Modulos/ -> Backend/` y `Ui/ -> Api/`.
- `Backend/`: configuración, rutas, formatos de redes, cola GPU, colores y SQLite (`Datos/`). Nunca importa `Modulos/`, `Api/` ni `Ui/`.
- `Modulos/`: paquetes de dominio (`Diseno`, `Flujos`, `Ia`, `Multimedia`, `Publicacion`, `Redaccion`, `Render`) desacoplados entre sí.
- `Ui/`: interfaz React + Vite (`Ui/Src/Base/` y `Ui/Src/Modulos/`).

## Comandos de verificación
- Lint Python: `ruff check Api Backend Modulos Tests`
- Tests Python: `pytest -q`
- Lint y build UI: `npm --prefix Ui run lint` y `npm --prefix Ui run build`

## Convenciones
- Identificadores, rutas API y módulos en español sin tildes.
- Toda la documentación vive en `Documentacion/` (`1_PROGRAMA.md`, `adr/`).
- No exponer `.env`, `.db` ni credenciales de publicación fuera de `Datos/`.

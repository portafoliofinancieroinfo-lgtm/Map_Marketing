# 1. Programa y Arquitectura de Map_Marketing

## Vision general
**Map_Marketing** es el estudio de creación, diseño, multimedia, planificación y publicación de contenido de marketing de la familia Maps. Funciona con un servidor FastAPI (`Api/servidor.py` en `http://127.0.0.1:8766`), SQLite local (`Datos/`), plantillas JSON/CSS (`Plantillas/`) e interfaz React + TypeScript + Vite (`Ui/`).

## Arquitectura modular
- `Api/servidor.py`: endpoints REST `/api/*` y servicio de `Ui/dist` en producción.
- `Backend/`: configuración, rutas, formatos de redes, cola GPU y persistencia SQLite.
- `Modulos/`: `Diseno`, `Flujos`, `Ia`, `Multimedia`, `Publicacion`, `Redaccion`, `Render`.
- `Ui/`: espacios de trabajo en React + Vite con proxy `/api` hacia `127.0.0.1:8766`.

## Verificación
- Backend: `ruff check Api Backend Modulos Tests` y `pytest -q`
- Frontend: `npm --prefix Ui run lint` y `npm --prefix Ui run build`

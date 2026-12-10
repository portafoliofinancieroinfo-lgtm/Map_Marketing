# Map_Marketing

Estudio independiente de creación, diseño, multimedia, planificación y publicación de contenido de marketing, extraído de `Map_Studio`.

## Arquitectura

- `Api/servidor.py`: Servidor FastAPI en el puerto `8766` (sirve `Ui/dist` cuando está compilado y expone `/api/*`).
- `Backend/`: Configuración, rutas, formatos de redes, cola GPU, colores y base de datos SQLite local (`Datos/`).
- `Modulos/`:
  - `Diseno`: Plantillas, Brand Kits, piezas guardadas, tendencias y referencias de redes.
  - `Flujos`: Tablero Kanban y planificación de repurposing.
  - `Ia`: Gestión de motores de IA local (Ollama).
  - `Multimedia`: Procesamiento de clips verticales 9:16 y generación/análisis visual IA.
  - `Publicacion`: Estado y envío/simulación hacia canales configurados.
  - `Redaccion`: Generación de copy y validación de reglas de marca con Ollama.
  - `Render`: Compilación HTML y exportación de piezas con Playwright.
- `Plantillas/`: Plantillas JSON y tokens CSS base.
- `Ui/`: Frontend React + TypeScript + Vite (servidor de desarrollo en `http://127.0.0.1:5174` con proxy `/api` hacia `http://127.0.0.1:8766`).

## Ejecución en desarrollo

### Backend (`http://127.0.0.1:8766`)

```powershell
uvicorn Api.servidor:app --host 127.0.0.1 --port 8766 --reload
```

### Frontend (`http://127.0.0.1:5174`)

```powershell
cd Ui
npm run dev
```

## Compilación de producción

```powershell
cd Ui
npm run build
```

Con `Ui/dist` compilado, `uvicorn Api.servidor:app --host 127.0.0.1 --port 8766` sirve tanto la API como la interfaz web en `http://127.0.0.1:8766`.

## Verificación

```powershell
ruff check Api Backend Modulos Tests
pytest -q
cd Ui
npm run lint
npm run build
```

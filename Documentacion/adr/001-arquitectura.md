# ADR 001: Monolito modular FastAPI + React/Vite

## Estado
Aceptado

## Contexto
Map_Marketing requiere integrar generación visual, redacción con Ollama, renderizado Playwright y publicación en un entorno local autocontenido.

## Decisión
Adoptar un monolito modular con flujo `Api/ -> Modulos/ -> Backend/` en Python/FastAPI (`127.0.0.1:8766`) y una SPA React + TypeScript + Vite en `Ui/`.

## Consecuencias
- Separación clara entre rutas HTTP (`Api/`), lógica por dominio (`Modulos/`) e infraestructura/SQLite (`Backend/`).
- Despliegue local simple sirviendo `Ui/dist` desde FastAPI.

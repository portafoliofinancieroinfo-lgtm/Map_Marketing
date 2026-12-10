"""Pruebas de integracion y fronteras de arquitectura para Map_Marketing."""

import ast
from pathlib import Path

from fastapi.testclient import TestClient

from Api.servidor import app


RAIZ = Path(__file__).resolve().parent.parent


def test_salud_servidor() -> None:
    with TestClient(app) as client:
        resp = client.get("/api/salud")
    assert resp.status_code == 200
    datos = resp.json()
    assert datos["estado"] == "ok"
    assert datos["servicio"] == "Map_Marketing"


def test_listar_plantillas() -> None:
    with TestClient(app) as client:
        resp = client.get("/api/plantillas")
    assert resp.status_code == 200
    datos = resp.json()
    assert "tokens" in datos
    assert "plantillas" in datos
    assert isinstance(datos["plantillas"], list)


def test_listar_marcas_diseno() -> None:
    with TestClient(app) as client:
        resp = client.get("/api/diseno/marcas")
    assert resp.status_code == 200
    datos = resp.json()
    assert "marcas" in datos
    assert isinstance(datos["marcas"], list)


def test_listar_tareas_flujo() -> None:
    with TestClient(app) as client:
        resp = client.get("/api/flujos/tareas")
    assert resp.status_code == 200
    datos = resp.json()
    assert "estados" in datos
    assert "tareas" in datos
    assert isinstance(datos["tareas"], list)


def test_estado_publicacion() -> None:
    with TestClient(app) as client:
        resp = client.get("/api/publicacion/estado")
    assert resp.status_code == 200
    datos = resp.json()
    assert isinstance(datos, dict)


def test_fronteras_modulos_sin_imports_cruzados() -> None:
    """Verifica que ningun archivo en Modulos/<X> importe otro paquete Modulos.<Y>."""
    carpeta_modulos = RAIZ / "Modulos"
    violaciones: list[str] = []

    for archivo in carpeta_modulos.rglob("*.py"):
        rel = archivo.relative_to(carpeta_modulos)
        if len(rel.parts) < 2:
            continue
        modulo_actual = rel.parts[0]
        arbol = ast.parse(archivo.read_text(encoding="utf-8"), filename=str(archivo))

        for nodo in ast.walk(arbol):
            if isinstance(nodo, ast.Import):
                for alias in nodo.names:
                    if alias.name.startswith("Modulos."):
                        partes = alias.name.split(".")
                        if len(partes) >= 2 and partes[1] != modulo_actual:
                            violaciones.append(f"{rel}: import {alias.name}")
            elif isinstance(nodo, ast.ImportFrom) and nodo.module:
                if nodo.module.startswith("Modulos."):
                    partes = nodo.module.split(".")
                    if len(partes) >= 2 and partes[1] != modulo_actual:
                        violaciones.append(f"{rel}: from {nodo.module}")

    assert violaciones == [], f"Imports cruzados detectados: {violaciones}"

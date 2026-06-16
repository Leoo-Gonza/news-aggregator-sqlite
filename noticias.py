"""
Agregador de Noticias
----------------------
Consume la API pública de NewsData.io (gratuita con registro)
o usa un feed RSS convertido a JSON para traer noticias,
las guarda en SQLite y permite filtrarlas por categoría.

NOTA: Usa la API de HackerNews que es 100% gratuita y sin API key.
Trae los top 20 artículos del momento.

Conceptos: requests, response.json(), params, SQLite, try/except, for, funciones
"""

import sqlite3
import requests
from datetime import datetime

DB = "noticias.db"
BASE_URL = "https://hacker-news.firebaseio.com/v0"

# ── Base de datos ────────────────────────────────────────────────────────────

def crear_tabla(cursor):
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS noticias (
            id      INTEGER PRIMARY KEY,
            titulo  TEXT,
            url     TEXT,
            autor   TEXT,
            puntaje INTEGER,
            fecha   TEXT
        )
    """)

def guardar_noticia(cursor, noticia):
    timestamp = noticia.get("time", 0)
    fecha = datetime.fromtimestamp(timestamp).strftime("%Y-%m-%d %H:%M") if timestamp else "N/A"

    cursor.execute("""
        INSERT OR IGNORE INTO noticias (id, titulo, url, autor, puntaje, fecha)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        noticia.get("id"),
        noticia.get("title", "Sin título"),
        noticia.get("url", "N/A"),
        noticia.get("by", "Desconocido"),
        noticia.get("score", 0),
        fecha
    ))

# ── API ──────────────────────────────────────────────────────────────────────

def obtener_ids_top():
    """Trae los IDs de las top 20 noticias."""
    response = requests.get(f"{BASE_URL}/topstories.json", timeout=10)
    response.raise_for_status()
    return response.json()[:20]

def obtener_detalle(item_id):
    """Trae el detalle de una noticia por su ID."""
    response = requests.get(f"{BASE_URL}/item/{item_id}.json", timeout=10)
    response.raise_for_status()
    return response.json()

# ── Visualización ────────────────────────────────────────────────────────────

def mostrar_noticias(cursor, minimo_puntaje=0):
    cursor.execute("""
        SELECT titulo, autor, puntaje, fecha, url
        FROM noticias
        WHERE puntaje >= ?
        ORDER BY puntaje DESC
    """, (minimo_puntaje,))

    registros = cursor.fetchall()

    if not registros:
        print("No hay noticias con ese puntaje mínimo.")
        return

    print(f"\n{'#':<4} {'Puntaje':<8} {'Autor':<15} {'Título'}")
    print("-" * 80)
    for i, r in enumerate(registros, start=1):
        titulo_corto = r[0][:55] + "..." if len(r[0]) > 55 else r[0]
        print(f"{i:<4} {r[2]:<8} {r[1]:<15} {titulo_corto}")

    print(f"\nTotal: {len(registros)} noticias.")

# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    print("=== Agregador de Noticias (Hacker News) ===")
    print("Descargando top 20 noticias...\n")

    conn = None
    try:
        conn = sqlite3.connect(DB)
        cursor = conn.cursor()
        crear_tabla(cursor)

        ids = obtener_ids_top()
        guardadas = 0

        for item_id in ids:
            noticia = obtener_detalle(item_id)
            if noticia and noticia.get("type") == "story":
                guardar_noticia(cursor, noticia)
                guardadas += 1
                print(f"  ✔ {noticia.get('title', 'Sin título')[:60]}")

        conn.commit()
        print(f"\n{guardadas} noticias guardadas en '{DB}'.")

        try:
            minimo = int(input("\nFiltrar por puntaje mínimo (0 = todas): ").strip())
        except ValueError:
            minimo = 0

        mostrar_noticias(cursor, minimo)

    except requests.exceptions.RequestException as e:
        print(f"Error al conectar con la API: {e}")
    except sqlite3.Error as e:
        print(f"Error en la base de datos: {e}")
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    main()

# -*- coding: utf-8 -*-
"""H2O-LAB Mobile – capa de base de datos"""

import pymysql
import bcrypt
from datetime import datetime

# ── Cambiar HOST a la IP local de tu PC cuando uses Android (ej: 192.168.1.X) ──
HOST = "127.0.0.1"
PORT = 3306
USER = "root"
PASS = "root1234"
DB   = "h2o-lab"


def _conn():
    return pymysql.connect(
        host=HOST, port=PORT, user=USER, password=PASS,
        database=DB, charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
        connect_timeout=6
    )


def login(email, password):
    with _conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, name, email, password, Tipo_usuario, estado "
                "FROM users WHERE email=%s LIMIT 1", (email,)
            )
            row = cur.fetchone()
    if not row:
        return None, "Usuario no encontrado"
    if row["estado"] == 1:
        return None, "Usuario deshabilitado"
    hashed = row["password"].encode() if isinstance(row["password"], str) else row["password"]
    if hashed.startswith(b"$2y$"):
        hashed = b"$2b$" + hashed[4:]
    try:
        ok = bcrypt.checkpw(password.encode(), hashed)
    except Exception:
        ok = False
    if not ok:
        return None, "Contraseña incorrecta"
    return {k: v for k, v in row.items() if k != "password"}, None


def get_stats():
    with _conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) as n FROM muestra")
            m = cur.fetchone()["n"]
            cur.execute("SELECT COUNT(*) as n FROM resultado")
            r = cur.fetchone()["n"]
            cur.execute("SELECT COUNT(*) as n FROM usuario_cliente")
            c = cur.fetchone()["n"]
    return {"muestras": m, "resultados": r, "clientes": c}


def get_muestras():
    with _conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT m.id_muestra, m.documento, m.tipo_muestra, m.punto_muestreo,
                       m.fecha_rrecepcion, m.hora_rrecepcion, m.fecha_muestreo,
                       m.hora_muestreo, m.direccion, m.latitud, m.longitud, m.altitud,
                       m.id_departamento, m.id_municipio,
                       d.DepNombre, mu.CiuNombre, uc.NombreCompleto
                FROM muestra m
                LEFT JOIN departamentos d  ON m.id_departamento = d.id_departamento
                LEFT JOIN municipios mu    ON m.id_municipio    = mu.id_municipio
                LEFT JOIN usuario_cliente uc ON m.documento     = uc.documento
                ORDER BY m.id_muestra DESC
            """)
            return cur.fetchall()


def get_muestra(id_muestra):
    with _conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT m.*, uc.NombreCompleto
                FROM muestra m
                LEFT JOIN usuario_cliente uc ON m.documento = uc.documento
                WHERE m.id_muestra=%s
            """, (id_muestra,))
            return cur.fetchone()


def create_muestra(d):
    with _conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) as n FROM usuario_cliente WHERE documento=%s",
                        (d.get("documento"),))
            if cur.fetchone()["n"] == 0 and d.get("NombreCompleto"):
                cur.execute(
                    "INSERT INTO usuario_cliente (documento, NombreCompleto) VALUES (%s,%s)",
                    (d["documento"], d["NombreCompleto"])
                )
            cur.execute("""
                INSERT INTO muestra
                (documento, fecha_rrecepcion, hora_rrecepcion, fecha_muestreo,
                 hora_muestreo, punto_muestreo, direccion, tipo_muestra,
                 longitud, altitud, latitud, id_departamento, id_municipio)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """, (d.get("documento"), d.get("fecha_rrecepcion"), d.get("hora_rrecepcion"),
                  d.get("fecha_muestreo"), d.get("hora_muestreo"),
                  d.get("punto_muestreo"), d.get("direccion"), d.get("tipo_muestra"),
                  d.get("longitud") or None, d.get("altitud") or None,
                  d.get("latitud") or None,
                  d.get("id_departamento") or None, d.get("id_municipio") or None))
        conn.commit()


def update_muestra(id_muestra, d):
    with _conn() as conn:
        with conn.cursor() as cur:
            if d.get("NombreCompleto"):
                cur.execute("""
                    INSERT INTO usuario_cliente (documento, NombreCompleto)
                    VALUES (%s,%s)
                    ON DUPLICATE KEY UPDATE NombreCompleto=%s
                """, (d["documento"], d["NombreCompleto"], d["NombreCompleto"]))
            cur.execute("""
                UPDATE muestra SET
                  documento=%s, fecha_rrecepcion=%s, hora_rrecepcion=%s,
                  fecha_muestreo=%s, hora_muestreo=%s, punto_muestreo=%s,
                  direccion=%s, tipo_muestra=%s, longitud=%s, altitud=%s,
                  latitud=%s, id_departamento=%s, id_municipio=%s
                WHERE id_muestra=%s
            """, (d.get("documento"), d.get("fecha_rrecepcion"), d.get("hora_rrecepcion"),
                  d.get("fecha_muestreo"), d.get("hora_muestreo"), d.get("punto_muestreo"),
                  d.get("direccion"), d.get("tipo_muestra"),
                  d.get("longitud") or None, d.get("altitud") or None,
                  d.get("latitud") or None,
                  d.get("id_departamento") or None, d.get("id_municipio") or None,
                  id_muestra))
        conn.commit()


def delete_muestra(id_muestra):
    with _conn() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM muestra WHERE id_muestra=%s", (id_muestra,))
        conn.commit()


def get_resultados():
    with _conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT r.id_resultado, r.id_muestra, r.fecha_resultado,
                       r.idCliente, r.id_encargado, r.conductividad, r.cloro,
                       r.turbiedad, r.color, r.coliformes, r.ecoli, r.resultado,
                       m.punto_muestreo, m.documento
                FROM resultado r
                LEFT JOIN muestra m ON r.id_muestra = m.id_muestra
                ORDER BY r.id_resultado DESC
            """)
            return cur.fetchall()


def create_resultado(d):
    with _conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO resultado
                (id_muestra, fecha_resultado, idCliente, id_encargado,
                 conductividad, cloro, turbiedad, color, coliformes, ecoli, resultado)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """, (d["id_muestra"], d["fecha_resultado"], d.get("idCliente"),
                  d.get("id_encargado"),
                  d.get("conductividad"), d.get("cloro"), d.get("turbiedad"),
                  d.get("color"), d.get("coliformes"), d.get("ecoli"),
                  d.get("resultado", "APTO")))
        conn.commit()


def update_resultado(id_resultado, d):
    with _conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE resultado SET
                  id_muestra=%s, fecha_resultado=%s, idCliente=%s, id_encargado=%s,
                  conductividad=%s, cloro=%s, turbiedad=%s, color=%s,
                  coliformes=%s, ecoli=%s, resultado=%s, updated_at=%s
                WHERE id_resultado=%s
            """, (d["id_muestra"], d["fecha_resultado"], d.get("idCliente"),
                  d.get("id_encargado"),
                  d.get("conductividad"), d.get("cloro"), d.get("turbiedad"),
                  d.get("color"), d.get("coliformes"), d.get("ecoli"),
                  d.get("resultado", "APTO"), datetime.now(), id_resultado))
        conn.commit()

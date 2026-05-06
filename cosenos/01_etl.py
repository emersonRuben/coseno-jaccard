"""
=============================================================================
  01_etl.py — Pipeline ETL para limpieza de comentarios
  Procesamiento de Lenguaje Natural - Dendrograma Coseno
=============================================================================
  Extract:  Carga REP_COMENTARIO2.csv
  Transform: Limpieza esencial preservando significados cortos
  Load:     Guarda comentarios_limpios.csv
=============================================================================
  Criterios aplicados:
    1. Eliminar filas con COMENTARIO nulo
    2. Eliminar filas con COMENTARIO vacío o solo espacios
    3. Normalización ligera del texto (minúsculas, URLs, emojis)
    4. Eliminar comentarios sin ninguna letra válida tras normalizar
    5. Filtrar por longitud mínima (>= 2 caracteres)
    6. Eliminar basura obvia (keyboard smashes como "asd" o repeticiones "sss")
=============================================================================
"""

import pandas as pd
import re
import unicodedata
import os
import time


# ─────────────────────────── Funciones de limpieza ───────────────────────────

def normalizar_texto(texto):
    """
    Normalización del texto:
    - minúsculas
    - eliminación de URLs y correos
    - eliminación de emojis y símbolos irrelevantes
    - limpieza de caracteres no útiles
    - colapso de espacios
    """
    if not isinstance(texto, str):
        return ""

    texto = texto.strip()

    texto = re.sub(r'\\r\\n|\\r|\\n|\\t', ' ', texto)

    texto = texto.lower()

    texto = re.sub(r'https?://\S+|www\.\S+', '', texto)

    texto = re.sub(r'\S+@\S+\.\S+', '', texto)

    texto = re.sub(
        r'[\U00010000-\U0010ffff'
        r'\u2600-\u27FF'
        r'\u2B00-\u2BFF'
        r']', '', texto
    )

    texto = re.sub(r'[^\w\s.,;:!?()\'"-]', ' ', texto, flags=re.UNICODE)

    texto = re.sub(r'\s+', ' ', texto).strip()

    return texto


def es_completamente_vacio(texto):
    """
    Elimina textos sin contenido semántico:
    - vacíos
    - sin ninguna letra válida
    """
    if not texto or texto.strip() == '':
        return True
    if not re.search(r'[a-záéíóúüñ]', texto, flags=re.IGNORECASE):
        return True
    return False


def es_basura(texto):
    """
    Detecta ruido textual:
    - repeticiones de caracteres
    - keyboard smashes
    - patrones sin sentido
    """
    if not texto:
        return False
    
    texto = texto.strip()
    
    if re.fullmatch(r'(.)\1+', texto):
        return True
    
    if re.fullmatch(r'(asd|asdf|qwe|qwer|zxc|zxcv|dfg|fgh|jkl|qaxd)+', texto):
        return True
        
    if re.search(r'8\s*=+\s*d', texto, flags=re.IGNORECASE):
        return True
        
    return False


MIN_LEN_LIMPIO = 2


# ─────────────────────────── Pipeline ETL ────────────────────────────────────

def ejecutar_etl():
    """Pipeline ETL de limpieza de comentarios."""

    print("=" * 70)
    print("  PIPELINE ETL - Limpieza Esencial de Comentarios")
    print("  Procesamiento de Lenguaje Natural | cosenos")
    print("=" * 70)

    inicio = time.time()

    print("\n[1/3] EXTRACT - Cargando datos desde REP_COMENTARIO2.csv ...")

    script_dir = os.path.dirname(os.path.abspath(__file__))
    ruta_csv = os.path.join(script_dir, '..', 'REP_COMENTARIO2.csv')

    df = pd.read_csv(ruta_csv, sep=';', encoding='utf-8-sig', on_bad_lines='skip')
    df.columns = df.columns.str.strip()

    total_original = len(df)
    print(f"  > Registros cargados: {total_original:,}")

    print("\n[2/3] TRANSFORM - Aplicando limpieza ...")

    df = df.dropna(subset=['COMENTARIO'])

    df = df[df['COMENTARIO'].str.strip() != '']

    df['COMENTARIO_LIMPIO'] = df['COMENTARIO'].apply(normalizar_texto)

    df = df[~df['COMENTARIO_LIMPIO'].apply(es_completamente_vacio)]

    df = df[df['COMENTARIO_LIMPIO'].str.len() >= MIN_LEN_LIMPIO]

    df = df[~df['COMENTARIO_LIMPIO'].apply(es_basura)]

    print("\n[3/3] LOAD - Guardando resultados ...")

    cols_salida = ['CANAL', 'COMENTARIO', 'COMENTARIO_LIMPIO']
    cols_salida = [c for c in cols_salida if c in df.columns]

    df_limpio = df[cols_salida].reset_index(drop=True)

    ruta_salida = os.path.join(script_dir, 'comentarios_limpios.csv')
    df_limpio.to_csv(ruta_salida, index=False, encoding='utf-8')

    print("\n" + "-" * 70)
    print("  REPORTE ETL")
    print("-" * 70)
    print(f"  Registros originales: {total_original:,}")
    print(f"  Registros finales:    {len(df_limpio):,}")
    print(f"  Eliminados:           {total_original - len(df_limpio):,}")
    print(f"  Archivo:              {ruta_salida}")
    print(f"  Tiempo:               {time.time() - inicio:.1f}s")
    print("-" * 70)
    print("  [OK] ETL completado")
    print("-" * 70)

    return df_limpio


ejecutar_etl()
# Clustering Semántico y Visualización con Dendrogramas

Este repositorio contiene un pipeline de procesamiento de lenguaje natural (NLP) para agrupar (clustering) grandes volúmenes de texto. Está dividido en dos enfoques de métricas de distancia aplicadas sobre embeddings de modelos del estado del arte (SentenceTransformers):

1. **Cosenos (`/cosenos`)**: Utiliza similitud del coseno tradicional sobre embeddings densos.
2. **Jaccard (`/jaccard`)**: Utiliza embeddings binarizados ($>0$) para aplicar la distancia de Jaccard y preservar la semántica del texto mediante presencia/ausencia de características latentes.

## Estructura del Proyecto

Los directorios principales (`/cosenos` y `/jaccard`) comparten una estructura similar:

- `01_etl.py`: Script responsable de extraer, limpiar y preparar los datos de origen, generando un archivo intermedio procesado (`comentarios_limpios.csv`).
- `02_clustering_dendrograma.py`: Script central. Genera embeddings con `SentenceTransformer`, calcula clusters usando `MiniBatchKMeans`, e infiere dendrogramas (árboles jerárquicos) tanto a nivel global como local (intracluster), además de encontrar vecinos más cercanos.
- `web/`: Aplicación web en JavaScript, HTML y CSS encargada de visualizar interactivamente los resultados. Lee los JSON generados en `output/` para renderizar el dendrograma global, el listado de vecinos y las palabras clave.

> **Nota:** La carpeta `output/` y el archivo `comentarios_limpios.csv` se generarán automáticamente al ejecutar los scripts y no están subidos al repositorio debido a su tamaño.

## Requisitos e Instalación

El proyecto requiere **Python 3.8+**. Te recomendamos usar un entorno virtual para aislar las dependencias:

```bash
# 1. Crear entorno virtual
python -m venv venv

# 2. Activar entorno
# En Windows:
venv\Scripts\activate
# En Linux/Mac:
source venv/bin/activate

# 3. Instalar dependencias
pip install -r requirements.txt
```

*(En caso de no tener el `requirements.txt`, puedes instalar manualmente: `pip install pandas numpy scikit-learn scipy sentence-transformers torch`)*

## Ejecución del Proyecto

Sigue estos pasos para generar los modelos de clustering y visualizar los resultados. Puedes elegir correr el pipeline de Cosenos o el de Jaccard:

1. **Preparar los Datos de Entrada**: 
   Asegúrate de que el archivo de datos crudos se llame `REP_COMENTARIO2.csv` y esté en la **raíz del proyecto** (carpeta `Dendograma/`).

2. **Elegir el método e ingresar a su carpeta** (Ejemplo con Jaccard):
   ```bash
   # Para ejecutar el método Jaccard:
   cd jaccard
   
   # O si prefieres el método tradicional de Cosenos:
   # cd cosenos
   ```

3. **Ejecutar el proceso de limpieza (ETL)**:
   Ejecuta el script ETL para limpiar y estandarizar los datos crudos. Este tomará el archivo de la raíz y generará un `comentarios_limpios.csv` dentro de la carpeta del método.
   ```bash
   python 01_etl.py
   ```

4. **Ejecutar el Clustering Principal**:
   Este script cargará el texto limpio, generará los embeddings utilizando IA (`paraphrase-multilingual-MiniLM-L12-v2`), calculará las distancias, encontrará el número óptimo de agrupaciones y construirá la jerarquía.
   ```bash
   python 02_clustering_dendrograma.py
   ```
   > **⚠️ Advertencia:** Este paso puede demorar desde unos minutos hasta horas dependiendo del volumen de datos y si cuentas con aceleración por hardware (GPU).

5. **Visualización Interactiva**:
   Una vez que el script finalice (mostrará "Pipeline completado"), se habrán generado todos los archivos JSON necesarios en la subcarpeta `output/`.
   - Ve a la subcarpeta `web/` de tu método (por ejemplo, `jaccard/web/`).
   - Abre el archivo **`index.html`** dando doble clic para verlo en tu navegador.
   - Navega por la vista global de clústers, analiza el dendrograma interactivo y explora palabras clave o vecinos más cercanos.

## Sobre los Embeddings y Jaccard

En la carpeta `/jaccard`, se hizo una adaptación para que la métrica de Jaccard tenga sentido matemático sobre los vectores semánticos:
- Primero, el modelo `paraphrase-multilingual-MiniLM-L12-v2` genera los embeddings tradicionales (vectores con números decimales continuos).
- Luego, estos vectores se **binarizan**: cualquier valor mayor a 0 se convierte en `1` (característica latente presente) y cualquier valor menor o igual a 0 se convierte en `0` (característica ausente).
- Al transformarlos en vectores binarios, podemos aplicar la lógica de conjuntos (intersección sobre unión) propia de la distancia Jaccard, aprovechando el contexto semántico profundo de la red neuronal en lugar de solo contar palabras aisladas.

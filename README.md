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

## Requisitos

El proyecto requiere **Python 3.8+**. Para instalar las dependencias necesarias:

```bash
pip install pandas numpy scikit-learn scipy sentence-transformers torch
```

## Ejecución del Pipeline

Para cualquiera de los métodos (Cosenos o Jaccard), el proceso es el mismo:

1. Ingresa a la carpeta del método:
   ```bash
   cd cosenos
   ```
2. (Opcional) Ejecuta el ETL si tienes un archivo fuente crudo:
   ```bash
   python 01_etl.py
   ```
3. Ejecuta el clustering principal. **Advertencia:** Esta etapa puede tomar tiempo dependiendo de la capacidad de cómputo de la GPU/CPU, ya que se encarga de crear el modelo, generar embeddings, y calcular los dendrogramas:
   ```bash
   python 02_clustering_dendrograma.py
   ```
4. Los resultados se guardarán en `output/`. Puedes visualizar la aplicación web abriendo `web/index.html` en tu navegador.

## Sobre los Embeddings y Jaccard

En la carpeta `/jaccard`, se hizo una adaptación sobre el espacio denso para que la distancia matemática Jaccard tuviera sentido sobre incrustaciones semánticas:
- Los embeddings generados por `paraphrase-multilingual-MiniLM-L12-v2` se binarizan (se vuelven vector de $0$s y $1$s verificando si la activación es mayor a 0).
- Esto permite usar lógica de conjuntos (intersección / unión) sin perder el poder semántico de la red neuronal.

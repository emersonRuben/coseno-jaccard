"""
=============================================================================
  02_clustering_dendrograma.py — Clustering Semántico Escalable + Dendrograma
  Estrategia: Embeddings semánticos binarizados → MiniBatchKMeans → linkage → dendrogramas locales
  Métrica: JACCARD SEMÁNTICO (1 - |A∩B|/|A∪B|) sobre embeddings binarizados
=============================================================================
"""

import pandas as pd
import numpy as np
import json, os, sys, time, gc
sys.setrecursionlimit(50000)

from sklearn.cluster import MiniBatchKMeans
from sklearn.metrics import silhouette_score
from sklearn.neighbors import NearestNeighbors

from scipy.cluster.hierarchy import linkage, dendrogram
from scipy.spatial.distance import pdist

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(SCRIPT_DIR, 'output')
DENDRO_DIR = os.path.join(OUTPUT_DIR, 'dendrogramas')
CLUSTER_DIR = os.path.join(DENDRO_DIR, 'clusters')
WEB_DIR = os.path.join(SCRIPT_DIR, 'web')

# ─── Parámetros de búsqueda de K ─────────────────────────────
K_MIN = 150
K_MAX = 300
K_STEP = 10
SAMPLE_SILHOUETTE = 20_000
N_NEIGHBORS = 5
MAX_LOCAL = 5000
BATCH_EMB = 256
FIXED_K = 147
ONLY_HTML = False


def ensure_dirs():
    """Crea estructura de carpetas del pipeline."""
    for d in [OUTPUT_DIR, DENDRO_DIR, CLUSTER_DIR,
              WEB_DIR, os.path.join(WEB_DIR,'global'),
              os.path.join(WEB_DIR,'clusters'),
              os.path.join(WEB_DIR,'js'), os.path.join(WEB_DIR,'css')]:
        os.makedirs(d, exist_ok=True)


def paso1_cargar():
    """Carga comentarios limpios desde ETL."""
    print("\n[1/8] Cargando comentarios ...")

    csv_path = os.path.join(SCRIPT_DIR, 'comentarios_limpios.csv')
    df = pd.read_csv(csv_path, encoding='utf-8')

    assert 'COMENTARIO_LIMPIO' in df.columns, "Falta columna COMENTARIO_LIMPIO"

    textos = df['COMENTARIO_LIMPIO'].astype(str).tolist()
    canales = df['CANAL'].tolist() if 'CANAL' in df.columns else ['N/A'] * len(textos)

    print(f"  > {len(textos):,} comentarios cargados")
    return textos, canales


def paso2_embeddings(textos):
    """Genera embeddings semánticos y los binariza para Jaccard."""
    print("\n[2/8] Embeddings semánticos (binarizados para Jaccard) ...")

    emb_path = os.path.join(OUTPUT_DIR, 'embeddings.npy')

    if os.path.exists(emb_path):
        emb = np.load(emb_path)
        print(f"  > Cache encontrado: {emb.shape}")
        if emb.shape[0] == len(textos):
            return emb
        print("  > Cache inválido, recalculando...")

    import torch
    from sentence_transformers import SentenceTransformer

    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    print(f"  > Dispositivo: {device.upper()}")

    modelo = SentenceTransformer(
        'paraphrase-multilingual-MiniLM-L12-v2',
        device=device
    )

    emb_raw = modelo.encode(
        textos,
        show_progress_bar=True,
        batch_size=BATCH_EMB,
        normalize_embeddings=True
    ).astype(np.float32)

    # Binarizar: 1 si dimensión > 0, 0 en caso contrario
    # Esto permite usar distancia Jaccard sobre representaciones semánticas
    emb = (emb_raw > 0).astype(np.float32)

    np.save(emb_path, emb)

    print(f"  > Embeddings originales: {emb_raw.shape}")
    print(f"  > Embeddings binarizados: {emb.shape}")
    print(f"  > Embeddings guardados")

    del modelo, emb_raw
    gc.collect()

    return emb


def paso3_encontrar_k_optimo(emb):
    """Selección de K usando Silhouette Score."""
    if FIXED_K is not None:
        print(f"\n[3/8] K fijo: {FIXED_K} (Silhouette omitido)")
        return int(FIXED_K)

    print(f"\n[3/8] Buscando K óptimo en rango [{K_MIN}, {K_MAX}] ...")

    n = emb.shape[0]

    if n > SAMPLE_SILHOUETTE:
        rng = np.random.RandomState(42)
        sample_idx = rng.choice(n, SAMPLE_SILHOUETTE, replace=False)
        emb_sample = emb[sample_idx]
    else:
        sample_idx = np.arange(n)
        emb_sample = emb

    print(f"  > Muestra: {len(sample_idx):,}")

    k_values = list(range(K_MIN, K_MAX + 1, K_STEP))
    results = []

    for k in k_values:
        t0 = time.time()

        km = MiniBatchKMeans(
            n_clusters=k,
            batch_size=1024,
            random_state=42,
            n_init=3
        )

        labels = km.fit_predict(emb_sample)

        sil = silhouette_score(
            emb_sample,
            labels,
            metric='jaccard',
            sample_size=min(10_000, len(emb_sample)),
            random_state=42
        )

        results.append((k, sil, km.inertia_))

        print(f"    K={k} | Sil={sil:.4f} | Inercia={km.inertia_:.0f} | {time.time()-t0:.1f}s")

        gc.collect()

    best = max(results, key=lambda x: x[1])
    best_k = best[0]

    print(f"\n  ★ K óptimo: {best_k} (Silhouette={best[1]:.4f})")

    report = {
        "k_range": [K_MIN, K_MAX, K_STEP],
        "sample_size": len(sample_idx),
        "results": [{"k": r[0], "silhouette": r[1], "inertia": r[2]} for r in results],
        "best_k": best_k,
        "best_silhouette": best[1]
    }

    with open(os.path.join(OUTPUT_DIR, 'k_optimo_report.json'), 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    return best_k


def paso4_kmeans(emb, n_clusters):
    """Clustering final con MiniBatchKMeans."""
    print(f"\n[4/8] KMeans con K={n_clusters} ...")

    km = MiniBatchKMeans(
        n_clusters=n_clusters,
        batch_size=1024,
        random_state=42,
        n_init=3
    )

    labels = km.fit_predict(emb)
    centroids = km.cluster_centers_.astype(np.float32)

    sizes = np.bincount(labels, minlength=n_clusters)

    print(f"  > Clusters activos: {np.sum(sizes>0)}/{n_clusters}")
    print(f"  > Tamaño min/max: {sizes[sizes>0].min()}/{sizes.max()}")

    return labels, centroids


def paso5_dendro_global(centroids, labels):
    """Dendrograma global basado en centroides activos."""
    print("\n[5/8] Dendrograma global ...")

    sizes = np.bincount(labels, minlength=len(centroids))
    active = np.where(sizes > 0)[0]
    cent = centroids[active]

    dist = pdist(cent, metric='jaccard')
    Z = linkage(dist, method='average')

    d = dendrogram(Z, labels=[f"C{i}" for i in active], no_plot=True)

    with open(os.path.join(DENDRO_DIR, 'global.json'), 'w', encoding='utf-8') as f:
        json.dump({
            "icoord": d['icoord'],
            "dcoord": d['dcoord'],
            "labels": d['ivl']
        }, f, ensure_ascii=False)

    return Z


def paso6_dendro_locales(emb, labels, textos, n_clusters):
    """Dendrogramas locales por cluster."""
    print("\n[6/8] Dendrogramas locales ...")

    for cid in range(n_clusters):
        idx = np.where(labels == cid)[0]
        if len(idx) < 2:
            continue

        if len(idx) > MAX_LOCAL:
            idx = np.random.choice(idx, MAX_LOCAL, replace=False)

        sub = emb[idx]
        Z = linkage(pdist(sub, metric='jaccard'), method='average')

        d = dendrogram(Z, labels=[textos[i][:80] for i in idx], no_plot=True)

        with open(os.path.join(CLUSTER_DIR, f'cluster_{cid}.json'), 'w', encoding='utf-8') as f:
            json.dump({
                "cluster_id": cid,
                "icoord": d['icoord'],
                "dcoord": d['dcoord'],
                "size": len(idx)
            }, f, ensure_ascii=False)


def paso7_vecinos(emb, textos):
    """Vecinos más cercanos (Jaccard)."""
    print("\n[7/8] Vecinos cercanos ...")

    nn = NearestNeighbors(
        n_neighbors=N_NEIGHBORS + 1,
        metric='jaccard'
    )

    nn.fit(emb)

    dist, idx = nn.kneighbors(emb)

    vecinos = []

    for i in range(len(textos)):
        vecinos.append({
            "id": i,
            "vecinos": [
                {"id": int(idx[i][j]), "distancia": float(dist[i][j])}
                for j in range(1, len(idx[i]))
            ]
        })

    with open(os.path.join(OUTPUT_DIR, 'vecinos.json'), 'w', encoding='utf-8') as f:
        json.dump(vecinos, f, ensure_ascii=False)


def paso8_exportar(textos, labels, canales):
    """Exporta JSON final."""
    print("\n[8/8] Exportando ...")

    data = [
        {"id": i, "texto": t, "cluster": int(labels[i]), "canal": canales[i]}
        for i, t in enumerate(textos)
    ]

    with open(os.path.join(OUTPUT_DIR, 'comentarios.json'), 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False)


def main():
    print("=" * 70)
    print("  CLUSTERING SEMÁNTICO JACCARD ESCALABLE")
    print("=" * 70)

    ensure_dirs()

    if ONLY_HTML:
        print("\n[MODE] Solo HTML desde JSON")
        return

    textos, canales = paso1_cargar()
    emb = paso2_embeddings(textos)

    k = paso3_encontrar_k_optimo(emb)
    labels, centroids = paso4_kmeans(emb, k)

    paso5_dendro_global(centroids, labels)
    paso6_dendro_locales(emb, labels, textos, k)
    paso7_vecinos(emb, textos)
    paso8_exportar(textos, labels, canales)

    print("\nPipeline completado")


if __name__ == "__main__":
    main()
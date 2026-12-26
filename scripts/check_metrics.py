"""Recompute pilot metrics using direct Euclidean distances (small pilot only)."""
import numpy as np
import pandas as pd
from scipy.spatial.distance import cdist
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score
from fibergrowth.model import analyze, CORE


def main():
    df = pd.read_csv('data/processed/boyolali.audit.csv')
    for k in range(2, 7):
        result = analyze(df, k=k)
        valid = result.cells.dropna(subset=['cluster_id'])
        x = StandardScaler().fit_transform(np.log1p(valid[CORE]))
        y = valid.cluster_id.to_numpy(dtype=int)
        centers = np.array([x[y == i].mean(axis=0) for i in range(k)])
        distances = cdist(x, centers)
        np.testing.assert_array_equal(distances.argmin(axis=1), y)
        spread = np.array([distances[y == i, i].mean() for i in range(k)])
        between = cdist(centers, centers)
        np.fill_diagonal(between, np.inf)
        db = ((spread[:, None] + spread[None, :]) / between).max(axis=1).mean()
        metrics = [(distances[np.arange(len(x)), y]**2).sum(),
                   silhouette_score(cdist(x, x), y, metric='precomputed'), db]
        np.testing.assert_allclose(result.metrics.set_index('k').loc[k].values, metrics, rtol=1e-9)
        print(k, metrics)


if __name__ == '__main__':
    main()

"""Run offline diagnostics on the local audit snapshot."""
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score
from sklearn.preprocessing import StandardScaler

from .geo import network_distances
from .model import analyze, rank, CORE


def evaluate(path):
    report = json.loads(path.with_suffix('.qa.json').read_text())
    if hashlib.sha256(path.read_bytes()).hexdigest() != report['snapshot_sha256']:
        raise ValueError('Snapshot SHA256 mismatch')
    df = pd.read_csv(path)
    result = analyze(df)
    valid = result.cells.dropna(subset=['cluster_id'])
    if not np.isfinite(result.metrics.to_numpy()).all():
        raise ValueError('Non-finite metrics')
    experiments = {}
    for columns in [CORE, CORE[1:], [CORE[0], CORE[2]]]:
        x = StandardScaler().fit_transform(np.log1p(valid[columns]))
        experiments[','.join(columns)] = {
            seed: adjusted_rand_score(valid.cluster_id.astype(int),
                                      KMeans(n_clusters=result.k, random_state=seed, n_init=20, tol=1e-8).fit_predict(x))
            for seed in [7, 19, 42, 83, 101]}
    market = rank(result.cells)
    scenarios = {}
    for label, coord in [('POP UJI A', [110.60, -7.54]), ('POP UJI B', [110.73, -7.4])]:
        payload = json.dumps(dict(type='FeatureCollection', features=[
            dict(type='Feature', properties=dict(name=label), geometry=dict(type='Point', coordinates=coord))]))
        distances = network_distances(result.cells, payload)
        for weight in [.5, .7, .9]:
            ranked = rank(result.cells, distances, 3000, weight).dropna(subset=['rank_score'])
            scenarios[f'{label} {weight}'] = dict(count=len(ranked), top=ranked.h3_id.head(3).tolist())
    return dict(snapshot_sha256=report['snapshot_sha256'], sklearn=sklearn.__version__,
                audit_only=True, k=result.k, seed=42, n_init=20, tol=1e-8, excluded=len(df)-len(valid),
                metrics=result.metrics.to_dict('records'), profiles=result.profiles.to_dict('records'),
                correlation=valid[CORE].corr().to_dict(), adjusted_rand_vs_baseline=experiments,
                greenfield_top=market.h3_id.head(3).tolist(), synthetic_pop_radius_3000=scenarios)


if __name__ == '__main__':
    path = Path('data/processed/boyolali.audit.csv')
    path.with_suffix('.model.json').write_text(json.dumps(evaluate(path), allow_nan=False, indent=2))

"""Pure market analysis. No geographic or UI dependencies."""
from dataclasses import dataclass
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score, davies_bouldin_score

CORE = ["population_density", "building_density", "road_density"]
MARKET = {"population_est": .35, "building_count_est": .35,
          "population_density": .20, "road_density": .10}
DEMO = {"kepadatan_penduduk": .50, "jumlah_kk": .40, "jumlah_bts": .10}

@dataclass
class Result:
    cells: pd.DataFrame
    metrics: pd.DataFrame
    profiles: pd.DataFrame
    k: int

def analyze(frame, demo=False, k=None):
    """Fit once to snapshot, never to a UI filter. Rank separately from clustering."""
    features = list(DEMO) if demo else CORE
    weights = DEMO if demo else MARKET
    idcol = "kode_kecamatan" if demo else "h3_id"
    required = set(features) | set(weights) | {idcol, "lat", "lon"}
    if not demo:
        required |= {"coverage_ratio", "data_quality"}
    missing = required - set(frame)
    if missing:
        raise ValueError("Kolom wajib: " + ", ".join(sorted(missing)))
    df = frame.copy().reset_index(drop=True)
    if df[idcol].isna().any() or df[idcol].duplicated().any():
        raise ValueError("ID wilayah kosong atau duplikat.")
    cols = list(set(features) | set(weights) | {"lat", "lon"})
    df[cols] = df[cols].apply(pd.to_numeric, errors="coerce")
    valid = np.isfinite(df[cols]).all(axis=1)
    valid &= (df[list(set(features) | set(weights))] >= 0).all(axis=1)
    valid &= df.lat.between(-90, 90) & df.lon.between(-180,180)
    if not demo:
        if "cell_fraction" in df:
            valid &= pd.to_numeric(df.cell_fraction, errors="coerce").between(.2, 1.000001)
        if not df.building_count_est.gt(0).any():
            raise ValueError("Tidak ada bangunan teramati. Periksa sumber data.")
        valid &= df.data_quality.eq("ok")
        valid &= pd.to_numeric(df.coverage_ratio, errors="coerce").between(.8, 1.000001)
        valid &= (df.population_est > 0) | (df.building_count_est > 0)
    eligible = df.loc[valid]
    if len(eligible) < 3:
        raise ValueError("Minimal 3 wilayah dengan data inti valid.")
    X = StandardScaler().fit_transform(np.log1p(eligible[features]))
    distinct = len(np.unique(X, axis=0))
    upper = min(6, len(X)-1, distinct)
    if upper < 2:
        raise ValueError("Data terlalu homogen untuk clustering.")
    fits, rows = {}, []
    for n in range(2, upper+1):
        model = KMeans(n_clusters=n, random_state=42, n_init=20, tol=1e-8)
        labels = model.fit_predict(X)
        if not 2 <= len(np.unique(labels)) < len(X):
            continue
        rows.append(dict(k=n, inertia=model.inertia_,
                         silhouette=silhouette_score(X, labels),
                         davies_bouldin=davies_bouldin_score(X, labels)))
        fits[n] = labels
    if not rows:
        raise ValueError("Tidak ditemukan cluster yang valid.")
    metrics = pd.DataFrame(rows)
    if k is None:
        k = int(metrics.sort_values(["silhouette","davies_bouldin","k"], ascending=[False,True,True]).iloc[0].k)
    if k not in fits:
        raise ValueError("Jumlah cluster tidak valid untuk snapshot ini.")
    df["cluster_id"] = pd.Series(pd.NA, index=df.index, dtype="Int64")
    df.loc[valid,"cluster_id"] = fits[k]
    df["market_score"] = np.nan
    score = sum(eligible[c].rank(method="average", pct=True) * w * 100 for c,w in weights.items())
    df.loc[valid,"market_score"] = score
    df["status"] = np.where(valid,"eligible","data tidak cukup / tanpa indikasi permukiman")
    profiles = df.loc[valid].groupby("cluster_id")[features].median()
    profiles["jumlah_area"] = df.loc[valid].groupby("cluster_id").size()
    return Result(df, metrics, profiles.reset_index(), k)

def rank(cells, distances=None, radius=3000., market_weight=.7):
    """Distances in meters, indexed exactly like cells. No network => market-only."""
    if not 0 <= market_weight <= 1 or not np.isfinite(radius) or radius <= 0:
        raise ValueError("Radius/bobot tidak valid.")
    df = cells.copy()
    df["distance_m"] = np.nan
    df["network_score"] = np.nan
    df["rank_score"] = df.market_score
    if distances is not None:
        if not distances.index.equals(df.index):
            raise ValueError("Index jarak tidak cocok.")
        d = pd.to_numeric(distances, errors="coerce")
        if ((~np.isfinite(d) | (d < 0)) & df.market_score.notna()).any():
            raise ValueError("Jarak aset tidak valid.")
        df["distance_m"] = d
        df["network_score"] = (1-d/radius).clip(lower=0)*100
        df["rank_score"] = market_weight*df.market_score + (1-market_weight)*df.network_score
        outside = d > radius
        df.loc[outside & df.market_score.notna(),"status"] = "di luar radius"
        df.loc[outside,"rank_score"] = np.nan
    df["rank"] = pd.Series(pd.NA, index=df.index, dtype="Int64")
    idcol = "h3_id" if "h3_id" in df else "kode_kecamatan"
    ordered = df[df.rank_score.notna()].sort_values(
        ["rank_score","market_score","distance_m",idcol], ascending=[False,False,True,True])
    df.loc[ordered.index,"rank"] = np.arange(1,len(ordered)+1)
    df["priority"] = df.status
    n = len(ordered)
    for i, idx in enumerate(ordered.index):
        df.loc[idx,"priority"] = ("Prioritas survei" if i < np.ceil(.2*n)
                                 else "Menengah" if i < np.ceil(.5*n) else "Rendah")
    df["reason"] = df.status.copy()
    for idx in ordered.index:
        row = df.loc[idx]
        details = f"Pasar {row.market_score:.1f}/100"
        if idcol == "h3_id":
            details += f", estimasi {row.population_est:.0f} jiwa, {row.building_count_est:.0f} bangunan"
        if distances is not None:
            details += f", aset {row.distance_m:.0f} m (kapasitas belum diperiksa)"
        df.at[idx, "reason"] = details
    return df.sort_values("rank", na_position="last")

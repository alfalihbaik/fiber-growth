from pathlib import Path
import hashlib
import io
import json
import html
import pandas as pd
import streamlit as st
import folium
from streamlit_folium import st_folium
from fibergrowth.model import analyze, rank
from fibergrowth.geo import polygons, network_distances

st.set_page_config(page_title="FiberGrowth", layout="wide", page_icon="🌐")
st.title("FiberGrowth — FTTH Expansion Intelligence")
st.caption("Screening area untuk survei ekspansi; bukan desain jaringan atau prediksi pelanggan.")
with st.sidebar:
    st.header("Snapshot data")
    demo = st.toggle("Mode demo UAS (18 kecamatan)", value=True)
    pilot = Path("data/processed/boyolali.audit.csv")
    local = not demo and pilot.exists() and st.checkbox("Pilot Boyolali · audit lokal", value=True)
    source = None if demo or local else st.file_uploader("CSV H3 hasil pipeline", type="csv")
    if not demo and not local and source is None:
        st.info("Siapkan dataset dengan python -m fibergrowth.ingest. Lihat docs/DATA.md.")
        st.stop()
    payload = Path("data/demo_kecamatan.csv").read_bytes() if demo else (pilot.read_bytes() if local else source.getvalue())
    if local:
        report = pilot.with_suffix(".qa.json")
        if not report.exists() or json.loads(report.read_text()).get("snapshot_sha256") != hashlib.sha256(payload).hexdigest():
            st.error("Snapshot tidak cocok dengan laporan QA. Jalankan ulang ingest.")
            st.stop()
    st.caption("Snapshot SHA256: "+hashlib.sha256(payload).hexdigest()[:16])
    mode=st.radio("Mode analisis", ["Greenfield","Existing-network"])
    assets=None
    radius=3000.
    weight=.7
    if mode=="Existing-network":
        assets=st.file_uploader("Aset eligible (GeoJSON garis fiber / titik POP)", type=["geojson","json"])
        radius=float(st.number_input("Radius (meter)",100,30000,3000,100))
        weight=st.slider("Bobot pasar (%)",0,100,70)/100
        if not assets:
            st.info("Upload aset agar analisis existing-network dapat dilakukan.")
            st.stop()
if demo:
    st.warning("DEMO — angka contoh belum divalidasi; bukan data lapangan.")
else:
    if not local: st.info("Data unggahan belum otomatis disertifikasi. Periksa sumber, izin dan laporan QA pipeline.")
@st.cache_data
def fit_snapshot(payload,demo):
    frame = pd.read_csv(io.BytesIO(payload), dtype={"h3_id":str,"kode_kecamatan":str})
    if not demo and "h3_id" in frame:
        import h3
        if not all(isinstance(x, str) and h3.is_valid_cell(x) and h3.get_resolution(x) == 8
                   for x in frame.h3_id):
            raise ValueError("Gunakan ID H3 resolusi 8 yang valid.")
    return analyze(frame, demo=demo)
try:
    result=fit_snapshot(payload,demo)
    if local or ("audit_only" in result.cells and result.cells.audit_only.astype(str).str.lower().ne("false").any()):
        st.warning("AUDIT • Belum untuk keputusan ISP. Cakupan bangunan belum terverifikasi.")
        if local:
            st.caption("WorldPop 2025 R2025A α · Batas, bangunan dan jalan © OpenStreetMap contributors, ODbL 01-12-2026. Sel tanpa bangunan terpetakan dikeluarkan.")
    distances=network_distances(result.cells,assets.getvalue()) if assets else None
    ranked=rank(result.cells,distances,radius,weight)
except (ValueError,TypeError,KeyError,OSError) as e:
    st.error(str(e)); st.stop()
with st.sidebar:
    st.header("Filter tampilan")
    if "kab_kota" in ranked:
        options=sorted(ranked.kab_kota.dropna().unique())
        selected=st.multiselect("Kabupaten/kota",options,default=options)
        ranked=ranked[ranked.kab_kota.isin(selected)]
    prior=st.multiselect("Prioritas",list(ranked.priority.unique()),default=list(ranked.priority.unique()))
    shown=ranked[ranked.priority.isin(prior)]
a,b,c=st.columns(3)
a.metric("Area ditampilkan",len(shown))
b.metric("Cluster snapshot",result.k)
c.metric("Area layak diranking",int(shown.rank_score.notna().sum()))
maptab, modeltab, datatab=st.tabs(["Peta & ranking","Evaluasi model","Data & export"])
with maptab:
    m=folium.Map(location=[-7.57,110.82],zoom_start=10,tiles="OpenStreetMap")
    palette={"Prioritas survei":"#159465","Menengah":"#eab308","Rendah":"#f97316","di luar radius":"#a0a0a0"}
    if assets:
        folium.GeoJson(json.loads(assets.getvalue()),name="Jaringan eligible",style_function=lambda _:{"color":"#2563eb","weight":3}).add_to(m)
    if not demo and len(shown):
        gj=polygons(shown)
        m.fit_bounds([[shown.lat.min(), shown.lon.min()], [shown.lat.max(), shown.lon.max()]], max_zoom=14)
        folium.GeoJson(gj,style_function=lambda f:{"fillColor":palette.get(f["properties"]["priority"],"#64748b"),"color":"#475569","weight":.5,"fillOpacity":.65},tooltip=folium.GeoJsonTooltip(fields=["h3_id","priority","market_score","rank_score","reason"])).add_to(m)
    elif demo:
        for _,r in shown.dropna(subset=["lat","lon"]).iterrows():
            label=html.escape(str(r.kecamatan))+" — "+html.escape(str(r.priority))
            folium.CircleMarker([r.lat,r.lon],radius=8,color=palette.get(r.priority,"#64748b"),fill=True,fill_opacity=.85,tooltip=label).add_to(m)
    st_folium(m,height=520,use_container_width=True,returned_objects=[])
    st.caption("Hijau: prioritas survei · Kuning: menengah · Oranye: rendah · Abu-abu: tidak diranking / di luar radius.")
    if assets: st.caption("Jarak garis lurus ke aset eligible; bukan panjang rute konstruksi atau kapasitas.")
    cols=[x for x in ["rank","h3_id","kecamatan","kab_kota","cluster_id","population_est","building_count_est","jumlah_kk","market_score","distance_m","network_score","rank_score","priority","reason"] if x in shown]
    st.dataframe(shown[cols],use_container_width=True,hide_index=True)
with modeltab:
    st.caption("Model dilatih pada snapshot lengkap; filter peta tidak mengubah model atau urutan ranking.")
    st.dataframe(result.metrics,hide_index=True)
    st.line_chart(result.metrics.set_index("k")[["silhouette"]])
    st.line_chart(result.metrics.set_index("k")[["inertia"]])
    st.dataframe(result.profiles,hide_index=True)
with datatab:
    st.dataframe(shown,hide_index=True)
    st.download_button("Export CSV",shown.to_csv(index=False).encode(),"fibergrowth.csv","text/csv")
    b=io.BytesIO()
    with pd.ExcelWriter(b,engine="openpyxl") as writer:
        shown.to_excel(writer,index=False,sheet_name="hasil")
        result.metrics.to_excel(writer,index=False,sheet_name="evaluasi")
    st.download_button("Export Excel",b.getvalue(),"fibergrowth.xlsx")
    if not demo:
        st.download_button("Export GeoJSON",json.dumps(gj if len(shown) else polygons(shown),allow_nan=False),"fibergrowth.geojson","application/geo+json")

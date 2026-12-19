import gc, random, statistics, sys, threading, time

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

sys.setrecursionlimit(100000)


# ---------- 1. Quick Sort (iteratif & rekursif) ----------
def partition(a, lo, hi, mode):
    if mode == "random":
        p = random.randint(lo, hi)
        a[p], a[hi] = a[hi], a[p]
    pivot, i = a[hi], lo
    for j in range(lo, hi):
        if a[j] < pivot:
            a[i], a[j] = a[j], a[i]
            i += 1
    a[i], a[hi] = a[hi], a[i]
    return i


def qs_recursive(a, lo, hi, mode):
    if lo < hi:
        p = partition(a, lo, hi, mode)
        qs_recursive(a, lo, p - 1, mode)
        qs_recursive(a, p + 1, hi, mode)


def qs_iterative(a, lo, hi, mode):
    stack = [(lo, hi)]  # stack eksplisit
    while stack:
        lo, hi = stack.pop()
        if lo < hi:
            p = partition(a, lo, hi, mode)
            stack.append((lo, p - 1))
            stack.append((p + 1, hi))


# ---------- 2. Data & pengukuran ----------
def make_scenarios(base):
    n = len(base)
    acak = base[:]
    random.shuffle(acak)
    terurut = sorted(base)
    hampir = terurut[:]
    for _ in range(max(1, n // 20)):  # ~5% elemen ditukar
        i, j = random.randrange(n), random.randrange(n)
        hampir[i], hampir[j] = hampir[j], hampir[i]
    return {"acak": acak, "terurut": terurut, "hampir_terurut": hampir}


def bench(fn, arr, mode, repeat):
    """Median waktu (detik). Dijalankan di thread bertumpukan besar
    agar rekursi dalam tidak membuat program crash."""
    out = {}

    def work():
        try:
            times = []
            for _ in range(repeat):
                a = arr[:]
                gc.collect()
                gc.disable()
                t = time.perf_counter()
                fn(a, 0, len(a) - 1, mode)
                times.append(time.perf_counter() - t)
                gc.enable()
            out["v"] = statistics.median(times)
        except RecursionError:
            gc.enable()
            out["v"] = None

    threading.stack_size(128 * 1024 * 1024)
    th = threading.Thread(target=work)
    th.start()
    th.join()
    threading.stack_size(0)
    return out.get("v")


@st.cache_data
def load_csv(file):
    return pd.read_csv(file)


def plot_results(res):
    fig, axes = plt.subplots(1, 3, figsize=(17, 4.5))
    for ax, scen in zip(axes, ["acak", "terurut", "hampir_terurut"]):
        sub = res[res.skenario == scen]
        for (versi, pivot), g in sub.groupby(["versi", "pivot"]):
            ax.plot(g["n"], g["detik"], marker="o",
                    linestyle="-" if versi == "rekursif" else "--",
                    label=f"{versi} (pivot {pivot})")
        ax.set_title(f"Data {scen}")
        ax.set_xlabel("Ukuran input (n)")
        ax.set_ylabel("Waktu median (detik)")
        ax.grid(True)
        if not sub.empty:
            ax.legend(fontsize=8)
    plt.tight_layout()
    return fig


# ---------- 3. Tampilan ----------
st.set_page_config(page_title="Quick Sort: Iteratif vs Rekursif", layout="wide")
st.title("Quick Sort Iteratif vs Rekursif pada Data Cuaca")
st.caption("Proyek CAK2BAB2 - Analysis of Algorithm Complexity")

tab_bench, tab_demo = st.tabs(["Benchmark", "Demo urutkan"])

with tab_bench:
    st.sidebar.header("Pengaturan")
    upload = st.sidebar.file_uploader("Dataset CSV (kosongkan untuk pakai weatherHistory.csv)", type="csv")
    try:
        df = load_csv(upload) if upload else load_csv("weatherHistory.csv")
    except FileNotFoundError:
        st.error("File weatherHistory.csv tidak ditemukan. Taruh di folder yang sama dengan app.py, atau unggah lewat sidebar.")
        st.stop()

    num_cols = df.select_dtypes("number").columns.tolist()
    default_col = num_cols.index("Temperature (C)") if "Temperature (C)" in num_cols else 0
    kolom = st.sidebar.selectbox("Kolom yang diurutkan", num_cols, index=default_col)
    sizes_text = st.sidebar.text_input(
        "Ukuran input (pisahkan koma)",
        "10, 100, 500, 1000, 2000, 3000, 4000, 5000, 10000, 20000, 30000, 40000, 50000")
    repeat = st.sidebar.slider("Pengulangan per titik (median)", 1, 15, 5)
    worst_cap = st.sidebar.number_input("Batas n untuk pivot 'last' pada data terurut/hampir terurut", 1000, 20000, 5000, step=500)
    pivots = st.sidebar.multiselect("Pivot", ["last", "random"], default=["last", "random"])

    data = df[kolom].dropna().tolist()
    st.write(f"Dataset: **{len(data):,}** baris valid pada kolom **{kolom}**.")

    try:
        sizes = sorted({int(x) for x in sizes_text.split(",") if x.strip()})
    except ValueError:
        st.error("Ukuran input harus berupa angka yang dipisah koma.")
        st.stop()
    sizes = [n for n in sizes if 1 < n <= len(data)]

    if st.button("Jalankan benchmark", type="primary"):
        rows = []
        progress = st.progress(0.0, text="Memulai...")
        for k, n in enumerate(sizes):
            for scen, arr in make_scenarios(data[:n]).items():
                for mode in pivots:
                    if mode == "last" and scen != "acak" and n > worst_cap:
                        continue
                    for name, fn in [("rekursif", qs_recursive), ("iteratif", qs_iterative)]:
                        t = bench(fn, arr, mode, repeat)
                        if t is not None:
                            rows.append({"n": n, "skenario": scen, "pivot": mode,
                                         "versi": name, "detik": t})
            progress.progress((k + 1) / len(sizes), text=f"Selesai n = {n}")
        st.session_state["hasil"] = pd.DataFrame(rows)

    if "hasil" in st.session_state:
        res = st.session_state["hasil"]
        st.subheader("Grafik ukuran input vs waktu")
        st.pyplot(plot_results(res))
        st.subheader("Tabel hasil")
        st.dataframe(res, use_container_width=True)
        st.download_button("Unduh hasil (CSV)", res.to_csv(index=False), "hasil_benchmark.csv", "text/csv")

with tab_demo:
    st.write("Masukkan beberapa angka untuk melihat hasil pengurutan kedua versi.")
    teks = st.text_input("Angka (pisahkan koma)", "5, 2, 8, 1, 9, 3")
    pivot_demo = st.selectbox("Pivot", ["last", "random"])
    if st.button("Urutkan"):
        try:
            angka = [float(x) for x in teks.split(",") if x.strip()]
        except ValueError:
            st.error("Masukkan angka yang dipisah koma.")
        else:
            a, b = angka[:], angka[:]
            if len(angka) > 1:
                qs_recursive(a, 0, len(a) - 1, pivot_demo)
                qs_iterative(b, 0, len(b) - 1, pivot_demo)
            st.write("Rekursif :", a)
            st.write("Iteratif :", b)
            st.write("Hasil sama:", a == b)
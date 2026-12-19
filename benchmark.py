import random, sys, time, gc, statistics
import pandas as pd
import matplotlib.pyplot as plt

sys.setrecursionlimit(20000)

# ---------- 1. Quick Sort (dua versi) ----------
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
    stack = [(lo, hi)]
    while stack:
        lo, hi = stack.pop()
        if lo < hi:
            p = partition(a, lo, hi, mode)
            stack.append((lo, p - 1))
            stack.append((p + 1, hi))

# ---------- 2. Data & skenario ----------
df = pd.read_csv("weatherHistory.csv")
suhu = df["Temperature (C)"].dropna().tolist()
print("Jumlah data:", len(suhu))

def make_scenarios(n):
    base = suhu[:n]
    acak = base[:]
    random.shuffle(acak)
    terurut = sorted(base)
    hampir = terurut[:]
    for _ in range(max(1, n // 20)):          # ~5% elemen ditukar
        i, j = random.randrange(n), random.randrange(n)
        hampir[i], hampir[j] = hampir[j], hampir[i]
    return {"acak": acak, "terurut": terurut, "hampir_terurut": hampir}

def bench(fn, arr, mode, repeat=7):
    times = []
    for _ in range(repeat):
        a = arr[:]                  # salin supaya data sama
        gc.collect()
        gc.disable()                # matikan garbage collector saat mengukur
        t = time.perf_counter()
        fn(a, 0, len(a) - 1, mode)
        times.append(time.perf_counter() - t)
        gc.enable()
    return statistics.median(times)

# ---------- 3. Jalankan eksperimen ----------
SIZES = [10, 100, 500, 1000, 2000, 3000, 4000, 5000, 10000, 20000, 30000, 40000, 50000]       # uji coba kecil dulu
SIZES = [n for n in SIZES if n <= len(suhu)]
WORST_CAP = 5000   # batas n untuk pivot 'last' pada data terurut

rows = []
for n in SIZES:
    for scen, arr in make_scenarios(n).items():
        for mode in ["last", "random"]:
            if mode == "last" and scen != "acak" and n > WORST_CAP:
                continue
            for name, fn in [("rekursif", qs_recursive), ("iteratif", qs_iterative)]:
                rows.append({"n": n, "skenario": scen, "pivot": mode,
                             "versi": name, "detik": bench(fn, arr, mode)})
    print("selesai n =", n)

res = pd.DataFrame(rows)
res.to_csv("hasil_benchmark.csv", index=False)

# ---------- 4. Grafik ----------
fig, axes = plt.subplots(1, 3, figsize=(17, 4.5))
for ax, scen in zip(axes, ["acak", "terurut", "hampir_terurut"]):
    for (versi, pivot), g in res[res.skenario == scen].groupby(["versi", "pivot"]):
        ax.plot(g["n"], g["detik"], marker="o",
                linestyle="-" if versi == "rekursif" else "--",
                label=f"{versi} (pivot {pivot})")
    ax.set_title(f"Data {scen}")
    ax.set_xlabel("Ukuran input (n)")
    ax.set_ylabel("Waktu median (detik)")
    ax.grid(True)
    ax.legend(fontsize=8)
plt.tight_layout()
plt.savefig("grafik_benchmark.png", dpi=150)
plt.show()
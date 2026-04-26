from flask import Flask, render_template, request, jsonify
import math

app = Flask(__name__)
app.config['TEMPLATES_AUTO_RELOAD'] = True

@app.after_request
def after_request(response):
    response.headers.add('Access-Control-Allow-Origin', '*')
    response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
    response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,OPTIONS')
    response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, post-check=0, pre-check=0, max-age=0'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '-1'
    return response

# =============================================
# SISTEM FUZZY MAMDANI
# PENILAIAN TINGKAT RISIKO BERKENDARA MOTOR
# =============================================

# ---- FUNGSI KEANGGOTAAN ----

def mf_segitiga(x, a, b, c):
    """Fungsi keanggotaan bentuk segitiga"""
    if x <= a or x >= c:
        if x == a and a == b: return 1.0
        if x == c and b == c: return 1.0
        return 0.0
    elif a < x <= b:
        return (x - a) / (b - a) if b > a else 1.0
    elif b < x < c:
        return (c - x) / (c - b) if c > b else 1.0
    return 0.0

def mf_trapesium(x, a, b, c, d):
    """Fungsi keanggotaan bentuk trapesium"""
    if x <= a or x >= d:
        if x == a and a == b: return 1.0
        if x == d and c == d: return 1.0
        return 0.0
    elif a < x < b:
        return (x - a) / (b - a) if b > a else 1.0
    elif b <= x <= c:
        return 1.0
    elif c < x < d:
        return (d - x) / (d - c) if d > c else 1.0
    return 0.0

# ---- FUZZIFIKASI ----

def fuzzifikasi_kecepatan(v):
    lambat  = mf_trapesium(v, 0, 0, 20, 50)
    sedang  = mf_segitiga(v, 20, 50, 90)
    cepat   = mf_trapesium(v, 60, 90, 120, 120)
    return {"lambat": lambat, "sedang": sedang, "cepat": cepat}

def fuzzifikasi_cuaca(c):
    cerah   = mf_trapesium(c, 0, 0, 2, 5)
    berawan = mf_segitiga(c, 2, 5, 8)
    hujan   = mf_trapesium(c, 5, 8, 10, 10)
    return {"cerah": cerah, "berawan": berawan, "hujan": hujan}

def fuzzifikasi_pengalaman(p):
    pemula        = mf_trapesium(p, 0, 0, 1, 3)
    menengah      = mf_segitiga(p, 1, 4, 8)
    berpengalaman = mf_trapesium(p, 5, 10, 20, 20)
    return {"pemula": pemula, "menengah": menengah, "berpengalaman": berpengalaman}

def fuzzifikasi_konsentrasi(k):
    rendah = mf_trapesium(k, 0, 0, 2, 5)
    sedang = mf_segitiga(k, 2, 5, 8)
    tinggi = mf_trapesium(k, 5, 8, 10, 10)
    return {"rendah": rendah, "sedang": sedang, "tinggi": tinggi}

# ---- EVALUASI ATURAN (RULES) FUZZY MAMDANI ----

# Generate 81 Rules secara dinamis agar 100% komprehensif
RULES = []
val_kec = {"lambat": 0, "sedang": 1, "cepat": 2}
val_cua = {"cerah": 0, "berawan": 1, "hujan": 2}
val_peng = {"berpengalaman": 0, "menengah": 1, "pemula": 2}
val_kons = {"tinggi": 0, "sedang": 1, "rendah": 2}

for k in val_kec:
    for c in val_cua:
        for p in val_peng:
            for kon in val_kons:
                score = val_kec[k] + val_cua[c] + val_peng[p] + val_kons[kon]
                
                # Pemetaan total skor ke risiko (Logika Dinamis)
                if score <= 2:
                    out = "rendah"
                    if k == "cepat": out = "sedang"  # Kecepatan tinggi minimal berisiko sedang
                elif score <= 4:
                    out = "sedang"
                    if score == 4 and k == "cepat": out = "tinggi"
                else:
                    out = "tinggi"
                
                RULES.append((k, c, p, kon, out))


def evaluasi_rules(f_kec, f_cua, f_peng, f_kons):
    """Evaluasi semua rules dan hasilkan alpha (firing strength) per output"""
    alpha_rendah = 0.0
    alpha_sedang = 0.0
    alpha_tinggi = 0.0

    rule_results = []

    for rule in RULES:
        kec, cua, peng, kons, output = rule
        alpha = min(f_kec[kec], f_cua[cua], f_peng[peng], f_kons[kons])

        if alpha > 0:
            rule_results.append({
                "rule": f"JIKA kecepatan={kec} DAN cuaca={cua} DAN pengalaman={peng} DAN konsentrasi={kons}",
                "output": output,
                "alpha": round(alpha, 4)
            })

        if output == "rendah":
            alpha_rendah = max(alpha_rendah, alpha)
        elif output == "sedang":
            alpha_sedang = max(alpha_sedang, alpha)
        elif output == "tinggi":
            alpha_tinggi = max(alpha_tinggi, alpha)

    # Sort descending based on alpha
    rule_results = sorted(rule_results, key=lambda x: x['alpha'], reverse=True)

    return alpha_rendah, alpha_sedang, alpha_tinggi, rule_results

# ---- DEFUZZIFIKASI (METODE CENTROID) ----

def mf_output_rendah(x):
    return mf_trapesium(x, 0, 0, 20, 45)

def mf_output_sedang(x):
    return mf_segitiga(x, 20, 50, 80)

def mf_output_tinggi(x):
    return mf_trapesium(x, 55, 80, 100, 100)

def defuzzifikasi(alpha_rendah, alpha_sedang, alpha_tinggi):
    """Defuzzifikasi metode centroid (Center of Gravity)"""
    langkah = 0.5  # resolusi
    x_range = [i * langkah for i in range(int(100 / langkah) + 1)]  # 0 - 100

    numerator = 0.0
    denominator = 0.0

    for x in x_range:
        mu_rendah = min(alpha_rendah, mf_output_rendah(x))
        mu_sedang = min(alpha_sedang, mf_output_sedang(x))
        mu_tinggi = min(alpha_tinggi, mf_output_tinggi(x))

        mu_agg = max(mu_rendah, mu_sedang, mu_tinggi)

        numerator += x * mu_agg
        denominator += mu_agg

    if denominator == 0:
        return 0.0

    return round(numerator / denominator, 2)

# ---- INTERPRETASI HASIL ----

def interpretasi(nilai):
    if nilai <= 35:
        return "RENDAH", "#27ae60", "Kondisi berkendara relatif aman. Tetap patuhi rambu lalu lintas dan jaga kewaspadaan."
    elif nilai <= 65:
        return "SEDANG", "#f39c12", "Terdapat beberapa faktor risiko. Tingkatkan kewaspadaan dan kurangi kecepatan jika perlu."
    else:
        return "TINGGI", "#e74c3c", "Risiko kecelakaan cukup besar! Segera kurangi kecepatan, ambil jalur aman, atau istirahat terlebih dahulu."

# ---- ROUTE ----

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/hitung', methods=['POST'])
def hitung():
    data = request.get_json()

    try:
        kecepatan    = float(data['kecepatan'])
        cuaca        = float(data['cuaca'])
        pengalaman   = float(data['pengalaman'])
        konsentrasi  = float(data['konsentrasi'])
    except (KeyError, ValueError, TypeError):
        return jsonify({"error": "Input tidak valid"}), 400

    if not (0 <= kecepatan <= 120):
        return jsonify({"error": "Kecepatan harus 0-120 km/jam"}), 400
    if not (0 <= cuaca <= 10):
        return jsonify({"error": "Cuaca harus skala 0-10"}), 400
    if not (0 <= pengalaman <= 20):
        return jsonify({"error": "Pengalaman harus 0-20 tahun"}), 400
    if not (0 <= konsentrasi <= 10):
        return jsonify({"error": "Konsentrasi harus skala 0-10"}), 400

    f_kec  = fuzzifikasi_kecepatan(kecepatan)
    f_cua  = fuzzifikasi_cuaca(cuaca)
    f_peng = fuzzifikasi_pengalaman(pengalaman)
    f_kons = fuzzifikasi_konsentrasi(konsentrasi)

    a_rendah, a_sedang, a_tinggi, rule_results = evaluasi_rules(f_kec, f_cua, f_peng, f_kons)
    nilai_risiko = defuzzifikasi(a_rendah, a_sedang, a_tinggi)
    label, warna, saran = interpretasi(nilai_risiko)

    return jsonify({
        "nilai_risiko": nilai_risiko,
        "label": label,
        "warna": warna,
        "saran": saran,
        "fuzzifikasi": {
            "kecepatan": {k: round(v, 4) for k, v in f_kec.items()},
            "cuaca": {k: round(v, 4) for k, v in f_cua.items()},
            "pengalaman": {k: round(v, 4) for k, v in f_peng.items()},
            "konsentrasi": {k: round(v, 4) for k, v in f_kons.items()},
        },
        "alpha_output": {
            "rendah": round(a_rendah, 4),
            "sedang": round(a_sedang, 4),
            "tinggi": round(a_tinggi, 4),
        },
        "active_rules": rule_results
    })

if __name__ == '__main__':
    app.run(debug=True, port=5001)

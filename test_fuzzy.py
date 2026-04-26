import sys
sys.path.append('c:\\Users\\HP\\Downloads\\tugas_sistem_cerdas\\fuzzy_app')
from app import evaluasi_rules, fuzzifikasi_kecepatan, fuzzifikasi_cuaca, fuzzifikasi_pengalaman, fuzzifikasi_konsentrasi, defuzzifikasi, mf_trapesium

print("Test trapesium at bounds:")
print("0:", mf_trapesium(0, 0, 0, 20, 50))
print("120:", mf_trapesium(120, 60, 90, 120, 120))

try:
    fk = fuzzifikasi_kecepatan(60)
    fc = fuzzifikasi_cuaca(3)
    fp = fuzzifikasi_pengalaman(4)
    fkons = fuzzifikasi_konsentrasi(7)
    
    ar, as_, at, rules = evaluasi_rules(fk, fc, fp, fkons)
    val = defuzzifikasi(ar, as_, at)
    print("Defuzzifikasi (60, 3, 4, 7):", val)
except Exception as e:
    print("ERROR:", e)

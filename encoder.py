import json
import time
import argparse
import random
from bitstream import BitStream

def gen_values(n=50000, min_bits=1, max_bits=24):
    # Генерируем списки: vals (значения) и lens (длины полей в битах)
    # Используем фиксированный seed, чтобы результат был воспроизводим
    rnd = random.Random(0)
    lens = []
    vals = []
    for _ in range(n):
        s = rnd.randint(min_bits, max_bits)
        lens.append(s)
        vals.append(rnd.randint(0, (1 << s) - 1))
    return vals, lens

def save_meta(fname, lens):
    # Сохраняем длины полей в json, чтобы декодер знал, какие поля и какой длины читать.
    with open(fname, "w", encoding="utf-8") as f:
        json.dump({"sizes": lens}, f)

def save_orig(fname, vals):
    # Сохраняем оригинальные значения (для проверки корректности декодирования)
    # Это опционально — в реальной системе метаданные/оригинал может не храниться отдельно.
    with open(fname, "w", encoding="utf-8") as f:
        json.dump({"values": vals}, f)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", default="out.bin", help="имя выходного бинарного файла")
    p.add_argument("--meta", default="meta.json", help="файл с длинами полей")
    p.add_argument("--orig", default="orig.json", help="(опц.) оригинальные значения")
    p.add_argument("--n", type=int, default=50000, help="количество полей для генерации")
    p.add_argument("--minbits", type=int, default=1, help="минимальная длина поля")
    p.add_argument("--maxbits", type=int, default=24, help="максимальная длина поля")
    p.add_argument("--save-orig", action="store_true", help="сохранить оригинальные значения")
    args = p.parse_args()

    # Генерируем тестовый набор значений и соответствующих длин
    vals, lens = gen_values(n=args.n, min_bits=args.minbits, max_bits=args.maxbits)

    # Открываем битовый поток для записи
    bs = BitStream(buf_size=4096)
    bs.open_for_write(args.out)

    # Считаем время записи, чтобы измерить производительность
    t0 = time.perf_counter()
    total_bits = 0
    for v, s in zip(vals, lens):
        # Для каждого значения записываем s бит из v 
        bs.write_bits(v, s)
        total_bits += s
    # Закрываем поток — это автоматически вызовет flush и запишет остаток в файл
    bs.close()
    t1 = time.perf_counter()
    dt = t1 - t0
    mbps = total_bits / dt / 1e6 if dt > 0 else 0.0

    # Сохраняем метаданные и опционально оригинал
    save_meta(args.meta, lens)
    if args.save_orig:
        save_orig(args.orig, vals)

    # Печатаем короткий отчёт: сколько бит записано, за какое время и скорость
    print(f"Записано {total_bits} бит в '{args.out}' за {dt:.3f} с — {mbps:.3f} Mbit/s")
    print(f"Файл длин полей: {args.meta}")
    if args.save_orig:
        print(f"Файл оригинала: {args.orig}")

if __name__ == "__main__":
    main()

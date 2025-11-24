import json
import time
import argparse
from bitstream import BitStream

def load_meta(fname):
    # Загружаем метаданные (список длин полей), необходимые для чтения
    with open(fname, "r", encoding="utf-8") as f:
        d = json.load(f)
    return d["sizes"]

def load_orig(fname):
    # Загружаем оригинальные значения для проверки идентичности
    with open(fname, "r", encoding="utf-8") as f:
        d = json.load(f)
    return d["values"]

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--in", dest="infile", default="out.bin", help="входной бинарный файл")
    p.add_argument("--meta", default="meta.json", help="файл с длинами полей")
    p.add_argument("--orig", default=None, help="(опц.) файл с оригинальными значениями для проверки")
    args = p.parse_args()

    # Загружаем длины полей
    lens = load_meta(args.meta)

    # Открываем битовый поток для чтения
    bs = BitStream(buf_size=4096)
    bs.open_for_read(args.infile)

    # Читаем все поля по очереди и собираем их в список out_vals
    t0 = time.perf_counter()
    out_vals = []
    for s in lens:
        v = bs.read_bits(s)
        out_vals.append(v)
    t1 = time.perf_counter()
    dt = t1 - t0
    total_bits = sum(lens)
    mbps = total_bits / dt / 1e6 if dt > 0 else 0.0
    bs.close()

    # Печатаем скорость чтения и количество полей
    print(f"Прочитано {len(out_vals)} полей ({total_bits} бит) из '{args.infile}' за {dt:.3f} с — {mbps:.3f} Mbit/s")

    # Если передан orig.json, сравниваем восстановленные значения с оригиналом
    if args.orig:
        orig = load_orig(args.orig)
        ok = (orig == out_vals)
        print("Совпадение с оригиналом:", ok)
        if not ok:
            # если есть расхождение, печатаем первое найденное место несоответствия
            for i, (a, b) in enumerate(zip(orig, out_vals)):
                if a != b:
                    print("Первое отличие на индексе", i, "orig=", a, "decoded=", b, "size=", lens[i])
                    break
    else:
        # если оригинала нет, выводим первые 10 восстановленных значений для быстрой проверки
        print("Первые 10 восстановленных значений:", out_vals[:10])

if __name__ == "__main__":
    main()

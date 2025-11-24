from typing import Optional

class BitStream:
    def __init__(self, buf_size: int = 4096):
        # buf_size: основная длина буфера в байтах (по умолчанию 4096)
        # buf: сам буфер в виде массива байтов
        #обавляем небольшой запас +4 байта, чтобы безопасно читать/писать 32-битные части, не выходя за границу
        # bit_pos: текущая позиция в битах — показывает, сколько бит уже занято в буфере при записи, или с какой позиции читаем при чтении
        # fh: файловый объект для записи/чтения
        # mode: 'w' или 'r' в зависимости от режима работы
        # loaded_bits: при чтении — сколько бит реально загружено в буфер сейчас
        self.buf_size = buf_size
        self.buf = bytearray(buf_size + 4)
        self.bit_pos = 0
        self.fh = None
        self.mode = None
        self.loaded_bits = 0

    def open_for_write(self, filename: str):
        # Открываем файл в бинарном режиме для записи
        # Сбрасываем позицию и очищаем буфер
        self.fh = open(filename, "wb")
        self.bit_pos = 0
        self.mode = 'w'
        # Полностью обнуляем буфер: это убирает мусор и делает поведение предсказуемым 
        for i in range(len(self.buf)):
            self.buf[i] = 0

    def open_for_read(self, filename: str):
        # Открываем файл для чтения и загружаем первую порцию байтов
        self.fh = open(filename, "rb")
        self.bit_pos = 0
        self.mode = 'r'
        self.loaded_bits = 0
        self._load_from_file()

    def close(self):
        # При закрытии: если мы были в режиме записи — сбросить остаток в файл
        # Затем закрываем файловый дескриптор
        if self.mode == 'w':
            self.flush()
        if self.fh:
            self.fh.close()
            self.fh = None
        self.mode = None

    def flush(self):
        # Записать в файл все полные/неполные байты, накопленные в буфере
        # bytes_to_write = количество байтов, покрывающих bit_pos бит
        if self.mode != 'w' or not self.fh:
            return
        bytes_to_write = (self.bit_pos + 7) // 8
        if bytes_to_write > 0:
            # Пишем только те байты, которые реально заняты
            self.fh.write(self.buf[:bytes_to_write])
            self.fh.flush()
        # После записи обнуляем буфер и сбрасываем позицию
        for i in range(len(self.buf)):
            self.buf[i] = 0
        self.bit_pos = 0

    def _load_from_file(self) -> bool:
        # Загружаем следующую порцию байтов из файла в буфер
        # Возвращаем True, если мы что-то прочитали; False иначе
        if self.mode != 'r' or not self.fh:
            return False
        data = self.fh.read(self.buf_size)
        n = len(data)
        # Очищаем буфер перед записью новых данных
        for i in range(len(self.buf)):
            self.buf[i] = 0
        if n > 0:
            # Копируем прочитанные байты в буфер
            self.buf[0:n] = data
            # Загруженное количество бит = n * 8
            self.loaded_bits = n * 8
            # При чтении начинаем с нулевой позиции в буфере
            self.bit_pos = 0
            return True
        else:
            # ничего не загружено
            self.loaded_bits = 0
            return False

    def write_bits(self, value: int, length: int):
        # Записать в length бит из value 
        if self.mode != 'w':
            raise RuntimeError("Поток не открыт для записи")
        if length <= 0:
            return
        # Обрезаем value по маске, чтобы не было лишних битов выше length
        mask = (1 << length) - 1
        value &= mask
        remaining = length
        v = value
        # Пока есть биты для записи:
        while remaining > 0:
            # Вычисляем индекс байта в буфере и позицию бита в этом байте
            byte_index = self.bit_pos >> 3
            bit_index = self.bit_pos & 7
            # Сколько свободных бит остаётся в текущем байте
            space = 8 - bit_index
            # Сколько бит мы сейчас положим в этот байт
            take = remaining if remaining < space else space
            # Берём младшие take бит из v
            part = v & ((1 << take) - 1)
            # Помещаем их в буфер со сдвигом на bit_index
            self.buf[byte_index] |= (part << bit_index)
            # Убираем записанные биты из v
            v >>= take
            remaining -= take
            # Сдвигаем позицию далее
            self.bit_pos += take
            # Если достигли ёмкости буфера, записываем в файл
            if self.bit_pos >= self.buf_size * 8:
                self.flush()

    def read_bits(self, length: int) -> int:
        # Прочитать length бит и вернуть целое значение.
        if self.mode != 'r':
            raise RuntimeError("Поток не открыт для чтения")
        if length <= 0:
            return 0
        remaining = length
        shift = 0
        result = 0
        # Собираем результат по частям (если поле пересекает байты)
        while remaining > 0:
            # Если в буфере нет доступных бит, попробуем загрузить
            if self.bit_pos >= self.loaded_bits:
                ok = self._load_from_file()
                if not ok:
                    # Ошибка: ожидали ещё бит, а файл закончился
                    raise EOFError("Неожиданный EOF при чтении бит")
            byte_index = self.bit_pos >> 3
            bit_index = self.bit_pos & 7
            space = 8 - bit_index
            take = remaining if remaining < space else space
            # Извлекаем take бит из текущего байта, с учётом bit_index
            part = (self.buf[byte_index] >> bit_index) & ((1 << take) - 1)
            # Помещаем их в результат со сдвигом 
            result |= (part << shift)
            shift += take
            remaining -= take
            self.bit_pos += take
        return result

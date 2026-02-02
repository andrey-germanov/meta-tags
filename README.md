# Metadata Checker для iPhone

Скрипт для проверки и изменения метаданных изображений и видео. Устанавливает метаданные как с iPhone 15-16-17 и удаляет synthID.

## Установка

### 1. Установите exiftool

**macOS:**
```bash
brew install exiftool
```

**Linux (Ubuntu/Debian):**
```bash
sudo apt-get install libimage-exiftool-perl
```

**Windows:**
Скачайте с [официального сайта](https://exiftool.org/) и добавьте в PATH.

### 2. Убедитесь, что Python 3 установлен

```bash
python3 --version
```

## Использование

### Просмотр метаданных

```bash
# Один файл
python3 metadata_checker.py image.jpg

# Все файлы в директории
python3 metadata_checker.py /path/to/images --recursive
```

### Изменение метаданных

```bash
# Изменить метаданные на iPhone 16 Pro
python3 metadata_checker.py image.jpg --modify --iphone 16 --model pro

# iPhone 15 Pro Max
python3 metadata_checker.py image.jpg --modify --iphone 15 --model pro_max

# iPhone 17 Plus
python3 metadata_checker.py image.jpg --modify --iphone 17 --model plus

# Обработать все файлы в директории
python3 metadata_checker.py /path/to/images --modify --iphone 16 --model pro --recursive
```

## Параметры

- `path` - Путь к файлу или директории (обязательный)
- `--modify` - Изменить метаданные (по умолчанию только просмотр)
- `--iphone` - Версия iPhone: `15`, `16`, или `17` (по умолчанию: `16`)
- `--model` - Тип модели: `base`, `plus`, `pro`, `pro_max` (по умолчанию: `pro`)
- `--recursive` / `-r` - Рекурсивная обработка директорий

## Поддерживаемые форматы

**Изображения:** JPG, JPEG, HEIC, HEIF, PNG, TIFF, RAW (CR2, NEF, ARW)

**Видео:** MP4, MOV, M4V, AVI, MKV, 3GP

## Что делает скрипт

1. **Показывает метаданные** - выводит все важные поля EXIF/IPTC/XMP
2. **Ищет SynthID** - находит и показывает все поля, связанные с SynthID
3. **Изменяет метаданные** (с флагом `--modify`):
   - Устанавливает `Make=Apple`
   - Устанавливает модель iPhone (15/16/17)
   - Удаляет все поля SynthID
   - Обновляет связанные поля устройства

## Модели iPhone

- **iPhone 15**: `iPhone15,2` (base), `iPhone15,3` (plus), `iPhone15,4` (pro), `iPhone15,5` (pro_max)
- **iPhone 16**: `iPhone16,1` (base), `iPhone16,2` (plus), `iPhone16,3` (pro), `iPhone16,4` (pro_max)
- **iPhone 17**: `iPhone17,1` (base), `iPhone17,2` (plus), `iPhone17,3` (pro), `iPhone17,4` (pro_max)

## Примеры вывода

```
============================================================
Файл: image.jpg
============================================================
Производитель              : Apple
Модель                     : iPhone16,3
Программное обеспечение    : iPhone OS
Модель камеры              : iPhone
Ширина                     : 3024
Высота                     : 4032
Размер файла               : 2.5 MB
============================================================
```

## Примечания

- Скрипт создает резервные копии (exiftool делает это автоматически с расширением `.original`)
- Для удаления резервных копий используйте: `exiftool -delete_original! /path/to/files`
- SynthID удаляется из всех возможных мест (EXIF, XMP, IPTC)

#!/usr/bin/env python3
"""
Скрипт для проверки и изменения метаданных изображений и видео.
Устанавливает метаданные как с iPhone 15-16-17 и удаляет synthID.
"""

import os
import sys
import subprocess
import json
import argparse
from pathlib import Path
from typing import Dict, Optional, List

# Модели iPhone для разных версий
IPHONE_MODELS = {
    '15': {
        'base': 'iPhone15,2',
        'plus': 'iPhone15,3',
        'pro': 'iPhone15,4',
        'pro_max': 'iPhone15,5'
    },
    '16': {
        'base': 'iPhone16,1',
        'plus': 'iPhone16,2',
        'pro': 'iPhone16,3',
        'pro_max': 'iPhone16,4'
    },
    '17': {
        'base': 'iPhone17,1',
        'plus': 'iPhone17,2',
        'pro': 'iPhone17,3',
        'pro_max': 'iPhone17,4'
    }
}

# Поддерживаемые форматы
IMAGE_FORMATS = {'.jpg', '.jpeg', '.heic', '.heif', '.png', '.tiff', '.tif', '.raw', '.cr2', '.nef', '.arw'}
VIDEO_FORMATS = {'.mp4', '.mov', '.m4v', '.avi', '.mkv', '.3gp'}


def check_exiftool() -> bool:
    """Проверяет наличие exiftool в системе."""
    try:
        subprocess.run(['exiftool', '-ver'], capture_output=True, check=True)
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False


def get_metadata(file_path: str) -> Optional[Dict]:
    """Получает метаданные файла с помощью exiftool."""
    try:
        result = subprocess.run(
            ['exiftool', '-j', '-s', file_path],
            capture_output=True,
            text=True,
            check=True
        )
        metadata_list = json.loads(result.stdout)
        if metadata_list:
            return metadata_list[0]
        return None
    except (subprocess.CalledProcessError, json.JSONDecodeError) as e:
        print(f"Ошибка при чтении метаданных: {e}", file=sys.stderr)
        return None


def print_metadata(metadata: Dict, file_path: str):
    """Выводит метаданные в читаемом формате."""
    print(f"\n{'='*60}")
    print(f"Файл: {file_path}")
    print(f"{'='*60}")
    
    # Важные поля для iPhone
    important_fields = {
        'Make': 'Производитель',
        'Model': 'Модель',
        'Software': 'Программное обеспечение',
        'DateTimeOriginal': 'Дата создания',
        'DateTime': 'Дата изменения',
        'CameraModelName': 'Модель камеры',
        'DeviceModel': 'Модель устройства',
        'SynthID': 'SynthID',
        'XMP:SynthID': 'XMP SynthID',
        'IPTC:SynthID': 'IPTC SynthID',
        'EXIF:SynthID': 'EXIF SynthID',
        'FileType': 'Тип файла',
        'MIMEType': 'MIME тип',
        'ImageWidth': 'Ширина',
        'ImageHeight': 'Высота',
        'VideoFrameRate': 'Частота кадров',
        'Duration': 'Длительность',
        'FileSize': 'Размер файла'
    }
    
    for key, label in important_fields.items():
        # Проверяем различные варианты ключей (с разными префиксами)
        value = None
        for meta_key in metadata.keys():
            if meta_key.endswith(key) or meta_key == key:
                value = metadata[meta_key]
                break
        
        if value:
            print(f"{label:30}: {value}")
    
    # Показываем все метаданные, содержащие SynthID
    synthid_fields = [k for k in metadata.keys() if 'synthid' in k.lower() or 'synth' in k.lower()]
    if synthid_fields:
        print(f"\n⚠️  Найдены поля SynthID:")
        for field in synthid_fields:
            print(f"  {field}: {metadata[field]}")
    
    print(f"{'='*60}\n")


def set_iphone_metadata(file_path: str, iphone_version: str = '16', model_type: str = 'pro'):
    """Устанавливает метаданные iPhone для файла."""
    if iphone_version not in IPHONE_MODELS:
        print(f"Неверная версия iPhone: {iphone_version}. Доступны: {', '.join(IPHONE_MODELS.keys())}")
        return False
    
    if model_type not in IPHONE_MODELS[iphone_version]:
        print(f"Неверный тип модели: {model_type}. Доступны: {', '.join(IPHONE_MODELS[iphone_version].keys())}")
        return False
    
    model = IPHONE_MODELS[iphone_version][model_type]
    
    # Команды для установки метаданных iPhone
    commands = [
        ['exiftool', '-overwrite_original', '-Make=Apple', f'-Model={model}'],
        ['-DeviceModelName=iPhone', f'-DeviceModel={model}'],
        ['-Software=iPhone OS', '-CameraModelName=iPhone'],
    ]
    
    # Удаление всех полей SynthID
    synthid_commands = [
        '-SynthID=',
        '-XMP:SynthID=',
        '-IPTC:SynthID=',
        '-EXIF:SynthID=',
        '-SynthIDVersion=',
        '-XMP:SynthIDVersion=',
    ]
    
    # Собираем полную команду
    cmd = ['exiftool', '-overwrite_original']
    cmd.extend(['-Make=Apple'])
    cmd.extend([f'-Model={model}'])
    cmd.extend(['-DeviceModelName=iPhone'])
    cmd.extend([f'-DeviceModel={model}'])
    cmd.extend(['-Software=iPhone OS'])
    cmd.extend(['-CameraModelName=iPhone'])
    
    # Удаляем все варианты SynthID
    for synth_field in synthid_commands:
        cmd.extend([synth_field])
    
    cmd.append(file_path)
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        print(f"✓ Метаданные успешно обновлены для {file_path}")
        if result.stdout:
            print(result.stdout)
        return True
    except subprocess.CalledProcessError as e:
        print(f"✗ Ошибка при обновлении метаданных: {e}", file=sys.stderr)
        if e.stderr:
            print(e.stderr, file=sys.stderr)
        return False


def process_file(file_path: str, iphone_version: Optional[str] = None, 
                 model_type: Optional[str] = None, modify: bool = False):
    """Обрабатывает один файл."""
    path = Path(file_path)
    
    if not path.exists():
        print(f"Файл не найден: {file_path}", file=sys.stderr)
        return False
    
    ext = path.suffix.lower()
    if ext not in IMAGE_FORMATS and ext not in VIDEO_FORMATS:
        print(f"Неподдерживаемый формат: {ext}", file=sys.stderr)
        return False
    
    # Получаем и показываем текущие метаданные
    metadata = get_metadata(str(path))
    if metadata:
        print_metadata(metadata, str(path))
    
    # Если нужно изменить метаданные
    if modify and iphone_version and model_type:
        return set_iphone_metadata(str(path), iphone_version, model_type)
    
    return True


def process_directory(directory: str, iphone_version: Optional[str] = None,
                     model_type: Optional[str] = None, modify: bool = False,
                     recursive: bool = False):
    """Обрабатывает все файлы в директории."""
    dir_path = Path(directory)
    
    if not dir_path.exists() or not dir_path.is_dir():
        print(f"Директория не найдена: {directory}", file=sys.stderr)
        return
    
    pattern = '**/*' if recursive else '*'
    files = list(dir_path.glob(pattern))
    
    supported_files = [
        f for f in files if f.is_file() and 
        f.suffix.lower() in (IMAGE_FORMATS | VIDEO_FORMATS)
    ]
    
    if not supported_files:
        print(f"Не найдено поддерживаемых файлов в {directory}")
        return
    
    print(f"Найдено файлов для обработки: {len(supported_files)}\n")
    
    for file_path in supported_files:
        process_file(str(file_path), iphone_version, model_type, modify)


def main():
    parser = argparse.ArgumentParser(
        description='Проверка и изменение метаданных изображений/видео для iPhone 15-16-17',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Примеры использования:
  # Показать метаданные файла
  python metadata_checker.py image.jpg
  
  # Изменить метаданные на iPhone 16 Pro
  python metadata_checker.py image.jpg --modify --iphone 16 --model pro
  
  # Обработать все файлы в директории
  python metadata_checker.py /path/to/images --modify --iphone 17 --model pro_max --recursive
        """
    )
    
    parser.add_argument('path', help='Путь к файлу или директории')
    parser.add_argument('--modify', action='store_true', 
                       help='Изменить метаданные (по умолчанию только просмотр)')
    parser.add_argument('--iphone', choices=['15', '16', '17'], default='16',
                       help='Версия iPhone (по умолчанию: 16)')
    parser.add_argument('--model', choices=['base', 'plus', 'pro', 'pro_max'], 
                       default='pro', help='Тип модели iPhone (по умолчанию: pro)')
    parser.add_argument('--recursive', '-r', action='store_true',
                       help='Рекурсивная обработка директорий')
    
    args = parser.parse_args()
    
    # Проверяем наличие exiftool
    if not check_exiftool():
        print("ОШИБКА: exiftool не найден в системе!", file=sys.stderr)
        print("Установите exiftool:", file=sys.stderr)
        print("  macOS: brew install exiftool", file=sys.stderr)
        print("  Linux: sudo apt-get install libimage-exiftool-perl", file=sys.stderr)
        sys.exit(1)
    
    path = Path(args.path)
    
    if path.is_file():
        process_file(str(path), args.iphone if args.modify else None, 
                    args.model if args.modify else None, args.modify)
    elif path.is_dir():
        process_directory(str(path), args.iphone if args.modify else None,
                         args.model if args.modify else None, args.modify, args.recursive)
    else:
        print(f"Путь не существует: {args.path}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()

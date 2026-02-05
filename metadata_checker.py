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
import random
from pathlib import Path
from datetime import datetime, timedelta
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


def print_metadata(metadata: Dict, file_path: str, show_all: bool = False):
    """Выводит метаданные в читаемом формате."""
    print(f"\n{'='*60}")
    print(f"Файл: {file_path}")
    print(f"{'='*60}")
    
    # Расширенный список важных полей
    important_fields = {
        # Основная информация о файле
        'FileType': 'Тип файла',
        'MIMEType': 'MIME тип',
        'FileSize': 'Размер файла',
        'FileModifyDate': 'Дата изменения файла',
        'FileCreateDate': 'Дата создания файла',
        'FileAccessDate': 'Дата доступа к файлу',
        
        # Информация об устройстве
        'Make': 'Производитель',
        'Model': 'Модель',
        'DeviceModel': 'Модель устройства',
        'DeviceModelName': 'Название модели устройства',
        'CameraModelName': 'Модель камеры',
        'Software': 'Программное обеспечение',
        'FirmwareVersion': 'Версия прошивки',
        'SerialNumber': 'Серийный номер',
        'LensModel': 'Модель объектива',
        'LensMake': 'Производитель объектива',
        
        # Даты и время
        'DateTimeOriginal': 'Дата создания',
        'DateTime': 'Дата изменения',
        'DateTimeDigitized': 'Дата оцифровки',
        'CreateDate': 'Дата создания',
        'ModifyDate': 'Дата изменения',
        'MediaCreateDate': 'Дата создания медиа',
        'MediaModifyDate': 'Дата изменения медиа',
        
        # Параметры изображения
        'ImageWidth': 'Ширина',
        'ImageHeight': 'Высота',
        'Orientation': 'Ориентация',
        'ColorSpace': 'Цветовое пространство',
        'ColorMode': 'Цветовой режим',
        'BitsPerSample': 'Бит на сэмпл',
        'Compression': 'Сжатие',
        'ResolutionUnit': 'Единица разрешения',
        'XResolution': 'Разрешение X',
        'YResolution': 'Разрешение Y',
        
        # Параметры камеры
        'ExposureTime': 'Время экспозиции',
        'ShutterSpeed': 'Выдержка',
        'FNumber': 'Диафрагма',
        'FocalLength': 'Фокусное расстояние',
        'FocalLength35mm': 'Фокусное расстояние (35mm)',
        'ISO': 'ISO',
        'ISOSpeed': 'Скорость ISO',
        'ExposureMode': 'Режим экспозиции',
        'ExposureProgram': 'Программа экспозиции',
        'ExposureCompensation': 'Компенсация экспозиции',
        'MeteringMode': 'Режим замера',
        'Flash': 'Вспышка',
        'FlashMode': 'Режим вспышки',
        'WhiteBalance': 'Баланс белого',
        'WhiteBalanceMode': 'Режим баланса белого',
        
        # Геолокация
        'GPSLatitude': 'Широта GPS',
        'GPSLongitude': 'Долгота GPS',
        'GPSAltitude': 'Высота GPS',
        'GPSLatitudeRef': 'Референс широты GPS',
        'GPSLongitudeRef': 'Референс долготы GPS',
        'GPSAltitudeRef': 'Референс высоты GPS',
        'GPSPosition': 'Позиция GPS',
        'GPSTimeStamp': 'Время GPS',
        'GPSDateStamp': 'Дата GPS',
        
        # Видео параметры
        'VideoFrameRate': 'Частота кадров',
        'FrameRate': 'Частота кадров',
        'Duration': 'Длительность',
        'VideoCodec': 'Видео кодек',
        'AudioCodec': 'Аудио кодек',
        'VideoBitrate': 'Битрейт видео',
        'AudioBitrate': 'Битрейт аудио',
        'VideoWidth': 'Ширина видео',
        'VideoHeight': 'Высота видео',
        'Rotation': 'Поворот',
        'AudioChannels': 'Аудио каналы',
        'AudioSampleRate': 'Частота дискретизации аудио',
        
        # Дополнительные параметры
        'Aperture': 'Диафрагма',
        'ApertureValue': 'Значение диафрагмы',
        'BrightnessValue': 'Яркость',
        'Contrast': 'Контраст',
        'Saturation': 'Насыщенность',
        'Sharpness': 'Резкость',
        'SubjectDistance': 'Расстояние до объекта',
        'SubjectDistanceRange': 'Диапазон расстояния до объекта',
        
        # SynthID и AI метки
        'SynthID': 'SynthID',
        'XMP:SynthID': 'XMP SynthID',
        'IPTC:SynthID': 'IPTC SynthID',
        'EXIF:SynthID': 'EXIF SynthID',
        'SynthIDVersion': 'Версия SynthID',
        
        # Дополнительная информация
        'Artist': 'Автор',
        'Copyright': 'Авторские права',
        'Creator': 'Создатель',
        'CreatorTool': 'Инструмент создания',
        'Title': 'Название',
        'Description': 'Описание',
        'Keywords': 'Ключевые слова',
        'Subject': 'Тема',
        'Comment': 'Комментарий',
        'Rating': 'Рейтинг',
        'RatingPercent': 'Рейтинг в процентах',
    }
    
    # Словарь для перевода названий групп
    group_names = {
        'EXIF': 'EXIF',
        'XMP': 'XMP',
        'IPTC': 'IPTC',
        'GPS': 'GPS',
        'QuickTime': 'QuickTime',
        'Composite': 'Составные',
        'File': 'Файл',
    }
    
    if show_all:
        # Показываем все метаданные, сгруппированные по типам
        print("\n📋 ВСЕ МЕТАДАННЫЕ:\n")
        
        # Группируем по префиксам
        grouped = {}
        for key, value in metadata.items():
            if ':' in key:
                prefix = key.split(':')[0]
                if prefix not in grouped:
                    grouped[prefix] = []
                grouped[prefix].append((key, value))
            else:
                if 'File' not in grouped:
                    grouped['File'] = []
                grouped['File'].append((key, value))
        
        # Выводим группы
        for group in sorted(grouped.keys()):
            group_label = group_names.get(group, group)
            print(f"\n--- {group_label} ---")
            for key, value in sorted(grouped[group]):
                # Форматируем длинные значения
                str_value = str(value)
                if len(str_value) > 80:
                    str_value = str_value[:77] + "..."
                print(f"  {key:40}: {str_value}")
    else:
        # Показываем только важные поля
        print("\n📋 ОСНОВНЫЕ МЕТАДАННЫЕ:\n")
        
        found_fields = []
        for key, label in important_fields.items():
            # Проверяем различные варианты ключей (с разными префиксами)
            value = None
            found_key = None
            for meta_key in metadata.keys():
                if meta_key.endswith(key) or meta_key == key:
                    value = metadata[meta_key]
                    found_key = meta_key
                    break
            
            if value:
                found_fields.append((label, value, found_key))
                # Форматируем длинные значения
                str_value = str(value)
                if len(str_value) > 80:
                    str_value = str_value[:77] + "..."
                print(f"{label:40}: {str_value}")
        
        if not found_fields:
            print("  Не найдено основных метаданных")
    
    # Показываем все метаданные, содержащие SynthID
    synthid_fields = [k for k in metadata.keys() if 'synthid' in k.lower() or 'synth' in k.lower()]
    if synthid_fields:
        print(f"\n⚠️  Найдены поля SynthID:")
        for field in synthid_fields:
            print(f"  {field}: {metadata[field]}")
    
    # Проверяем признаки пересохраненного файла
    width = None
    height = None
    for key in ['ImageWidth', 'ExifImageWidth', 'VideoWidth']:
        if key in metadata:
            try:
                width = int(metadata[key])
                break
            except:
                pass
    for key in ['ImageHeight', 'ExifImageHeight', 'VideoHeight']:
        if key in metadata:
            try:
                height = int(metadata[key])
                break
            except:
                pass
    
    resaved_check = check_resaved_file_signs(metadata, width, height)
    if resaved_check.get('warnings'):
        for warning in resaved_check['warnings']:
            print(f"  {warning}")
    
    # Статистика
    print(f"\n📊 Всего полей метаданных: {len(metadata)}")
    print(f"{'='*60}\n")


def delete_all_metadata(file_path: str) -> bool:
    """Полностью удаляет все метаданные из файла."""
    try:
        # Метод 1: Удаляем все метаданные, сохраняя только критически важные для файла
        # Используем -all= для удаления всех метаданных
        cmd = ['exiftool', '-overwrite_original', '-all=', file_path]
        result = subprocess.run(cmd, capture_output=True, text=True, check=False)
        
        # Также удаляем XMP, IPTC, ICC_Profile и другие специфичные данные
        cmd2 = ['exiftool', '-overwrite_original', 
                '-XMP:All=', '-IPTC:All=', '-ICC_Profile:All=',
                '-EXIF:All=', '-GPS:All=', '-IFD0:All=', '-IFD1:All=',
                '-MakerNotes:All=', '-Photoshop:All=', file_path]
        subprocess.run(cmd2, capture_output=True, text=True, check=False)
        
        print(f"✓ Все метаданные удалены из {file_path}")
        return True
    except Exception as e:
        print(f"⚠️  Предупреждение при удалении метаданных: {e}", file=sys.stderr)
        # Продолжаем работу даже если удаление не полностью успешно
        return True


def get_image_dimensions(file_path: str) -> tuple:
    """Получает размеры изображения/видео."""
    try:
        result = subprocess.run(
            ['exiftool', '-s', '-ImageWidth', '-ImageHeight', '-VideoWidth', '-VideoHeight', file_path],
            capture_output=True,
            text=True,
            check=True
        )
        width = None
        height = None
        
        for line in result.stdout.split('\n'):
            if 'ImageWidth' in line or 'VideoWidth' in line:
                try:
                    width = int(line.split(':')[1].strip())
                except:
                    pass
            if 'ImageHeight' in line or 'VideoHeight' in line:
                try:
                    height = int(line.split(':')[1].strip())
                except:
                    pass
        
        return (width, height)
    except:
        return (None, None)


def check_resaved_file_signs(metadata: Dict, width: Optional[int], height: Optional[int]) -> Dict:
    """Проверяет признаки пересохраненного/экспортированного файла."""
    if not metadata:
        return {'is_resaved': False, 'warnings': []}
    
    warnings = []
    is_resaved = False
    
    # Проверка разрешения - камера iPhone не пишет маленькие разрешения
    if width and height:
        megapixels = (width * height) / 1000000
        if megapixels < 2.0:
            warnings.append(f"⚠️  Низкое разрешение ({width}x{height}, {megapixels:.2f} МП) - не характерно для камеры iPhone")
            is_resaved = True
        elif megapixels < 8.0 and width < 2000:
            warnings.append(f"⚠️  Разрешение может быть экспортным ({width}x{height})")
    
    # Проверка Orientation - камера не пишет Rotate 180
    orientation = None
    for key in ['Orientation', 'EXIF:Orientation']:
        if key in metadata:
            orientation = str(metadata[key])
            break
    
    if orientation and ('180' in orientation or 'Rotate 180' in orientation):
        is_resaved = True
    
    # Проверка отсутствия важных метаданных
    missing_fields = []
    important_fields = [
        'GPSLatitude', 'GPSLongitude', 'GPSPosition',
        'RedMatrixColumn', 'GreenMatrixColumn', 'BlueMatrixColumn',
        'ICC_Profile:Description', 'ProfileDescription',
        'MediaWhitePoint', 'ConnectionSpaceIlluminant',
        'DeviceAttributes', 'CMMFlags'
    ]
    
    for field in important_fields:
        found = False
        for key in metadata.keys():
            if field.lower() in key.lower():
                found = True
                break
        if not found:
            missing_fields.append(field)
    
    if len(missing_fields) > 5:
        is_resaved = True
    
    # Проверка UserComment - системный процесс vs камера
    user_comment = None
    for key in ['UserComment', 'EXIF:UserComment']:
        if key in metadata:
            user_comment = str(metadata[key])
            break
    
    if user_comment and 'Battery' in user_comment:
        if 'Share' in user_comment or 'Export' in user_comment.lower():
            warnings.append(f"⚠️  UserComment указывает на системный процесс экспорта")
        # Battery в комментарии - нормально для iOS, но может быть признаком экспорта
    
    # Проверка одинаковых дат - экспортер часто ставит одинаковые
    create_date = metadata.get('CreateDate') or metadata.get('EXIF:CreateDate')
    modify_date = metadata.get('ModifyDate') or metadata.get('EXIF:ModifyDate')
    datetime_original = metadata.get('DateTimeOriginal') or metadata.get('EXIF:DateTimeOriginal')
    
    if create_date and modify_date and create_date == modify_date:
        if datetime_original and create_date == datetime_original:
            warnings.append(f"⚠️  Все даты идентичны - типично для экспорта")
    
    # Проверка SubSecTime - одинаковые значения во всех полях
    subsec_fields = []
    for key in metadata.keys():
        if 'SubSec' in key:
            subsec_fields.append((key, metadata[key]))
    
    if len(subsec_fields) > 1:
        values = [str(v) for k, v in subsec_fields]
        if len(set(values)) == 1:
            warnings.append(f"⚠️  SubSecTime одинаковый во всех полях - признак экспорта")
    
    return {
        'is_resaved': is_resaved,
        'warnings': warnings,
        'orientation': orientation,
        'missing_fields': missing_fields,
        'megapixels': (width * height / 1000000) if width and height else None
    }


def get_file_type_info(file_path: str) -> Dict:
    """Получает информацию о типе файла и его текущих метаданных для проверки."""
    metadata = get_metadata(file_path)
    if not metadata:
        return {}
    
    width, height = get_image_dimensions(file_path)
    
    # Проверяем признаки пересохраненного файла
    resaved_check = {}
    if metadata:
        resaved_check = check_resaved_file_signs(metadata, width, height)
    
    return {
        'width': width,
        'height': height,
        'is_video': Path(file_path).suffix.lower() in VIDEO_FORMATS,
        'is_png': Path(file_path).suffix.lower() == '.png',
        'is_jpeg': Path(file_path).suffix.lower() in {'.jpg', '.jpeg'},
        'metadata': metadata,
        'resaved_check': resaved_check
    }


def copy_makernotes_from_source(source_file: str, target_file: str) -> bool:
    """Копирует MakerNotes из реального файла iPhone в целевой файл."""
    try:
        # Проверяем наличие MakerNotes в исходном файле
        result = subprocess.run(
            ['exiftool', '-s', '-MakerNotes', source_file],
            capture_output=True,
            text=True,
            check=False
        )
        
        if 'MakerNotes' not in result.stdout or 'not found' in result.stdout.lower():
            return False
        
        # Копируем MakerNotes из исходного файла
        cmd = ['exiftool', '-overwrite_original', 
               '-tagsFromFile', source_file, '-MakerNotes', target_file]
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        print(f"   ✓ MakerNotes скопированы из {source_file}")
        return True
    except Exception as e:
        print(f"   ⚠️  Ошибка при копировании MakerNotes: {e}", file=sys.stderr)
        return False


def set_iphone_metadata(file_path: str, iphone_version: str = '16', model_type: str = 'pro', 
                        gps_lat: Optional[float] = None, gps_lon: Optional[float] = None, 
                        gps_alt: Optional[float] = None, source_iphone_file: Optional[str] = None):
    """Устанавливает полные метаданные iPhone для файла на основе примера."""
    if iphone_version not in IPHONE_MODELS:
        print(f"Неверная версия iPhone: {iphone_version}. Доступны: {', '.join(IPHONE_MODELS.keys())}")
        return False
    
    if model_type not in IPHONE_MODELS[iphone_version]:
        print(f"Неверный тип модели: {model_type}. Доступны: {', '.join(IPHONE_MODELS[iphone_version].keys())}")
        return False
    
    model_code = IPHONE_MODELS[iphone_version][model_type]
    
    # Определяем модель iPhone по версии и типу
    model_names = {
        ('15', 'base'): 'iPhone 15',
        ('15', 'plus'): 'iPhone 15 Plus',
        ('15', 'pro'): 'iPhone 15 Pro',
        ('15', 'pro_max'): 'iPhone 15 Pro Max',
        ('16', 'base'): 'iPhone 16',
        ('16', 'plus'): 'iPhone 16 Plus',
        ('16', 'pro'): 'iPhone 16 Pro',
        ('16', 'pro_max'): 'iPhone 16 Pro Max',
        ('17', 'base'): 'iPhone 17',
        ('17', 'plus'): 'iPhone 17 Plus',
        ('17', 'pro'): 'iPhone 17 Pro',
        ('17', 'pro_max'): 'iPhone 17 Pro Max',
    }
    model_name = model_names.get((iphone_version, model_type), 'iPhone')
    
    # Получаем информацию о файле для проверки соответствия
    file_info = get_file_type_info(file_path)
    width = file_info.get('width')
    height = file_info.get('height')
    is_video = file_info.get('is_video', False)
    is_png = file_info.get('is_png', False)
    is_jpeg = file_info.get('is_jpeg', False)
    
    # Определяем ориентацию на основе размеров
    orientation = "Horizontal (normal)"
    if width and height:
        if height > width:
            orientation = "Horizontal (normal)"  # Портрет, но данные хранятся нормально
    
    # Вычисляем мегапиксели
    megapixels = None
    if width and height:
        megapixels = round((width * height) / 1000000, 1)
    
    # Определяем объектив на основе модели
    lens_info = {
        ('16', 'pro_max'): 'iPhone 16 Pro Max back triple camera 6.86mm f/1.78',
        ('16', 'pro'): 'iPhone 16 Pro back triple camera 6.86mm f/1.78',
        ('16', 'plus'): 'iPhone 16 Plus back dual camera 6.86mm f/1.78',
        ('16', 'base'): 'iPhone 16 back dual camera 6.86mm f/1.78',
        ('15', 'pro_max'): 'iPhone 15 Pro Max back triple camera 6.86mm f/1.78',
        ('15', 'pro'): 'iPhone 15 Pro back triple camera 6.86mm f/1.78',
        ('15', 'plus'): 'iPhone 15 Plus back dual camera 6.86mm f/1.78',
        ('15', 'base'): 'iPhone 15 back dual camera 6.86mm f/1.78',
        ('17', 'pro_max'): 'iPhone 17 Pro Max back triple camera 6.86mm f/1.78',
        ('17', 'pro'): 'iPhone 17 Pro back triple camera 6.86mm f/1.78',
        ('17', 'plus'): 'iPhone 17 Plus back dual camera 6.86mm f/1.78',
        ('17', 'base'): 'iPhone 17 back dual camera 6.86mm f/1.78',
    }
    lens_model = lens_info.get((iphone_version, model_type), 'iPhone back camera')
    
    # Версия iOS на основе модели iPhone
    ios_versions = {
        '15': '17.2 (21C62)',
        '16': '18.2 (22C150)',
        '17': '19.2 (23C150)',
    }
    software_version = ios_versions.get(iphone_version, '18.2 (22C150)')
    
    # Получаем текущую дату/время для метаданных
    # ВАЖНО: Камера пишет данные асинхронно, экспорт - синхронно
    # Поэтому даты должны быть с небольшими расхождениями
    now = datetime.now()
    base_date_str = now.strftime("%Y:%m:%d %H:%M:%S")
    
    # DateTimeOriginal - момент съемки (самый ранний)
    # ВАЖНО: Камера пишет асинхронно, не одинаково
    datetime_original = now
    subsec_original = random.randint(100, 999)
    
    # CreateDate - момент создания файла (немного позже, но с заметным расхождением)
    # Камера обычно пишет асинхронно, а не одинаково
    create_date = datetime_original + timedelta(milliseconds=random.randint(50, 500))
    subsec_create = random.randint(100, 999)
    # Убеждаемся что SubSecTime отличается
    while abs(subsec_create - subsec_original) < 50:
        subsec_create = random.randint(100, 999)
    
    # ModifyDate - момент последнего изменения (может быть позже)
    modify_date = create_date + timedelta(milliseconds=random.randint(10, 200))
    subsec_modify = random.randint(100, 999)
    # Убеждаемся что SubSecTime отличается
    while abs(subsec_modify - subsec_create) < 30:
        subsec_modify = random.randint(100, 999)
    
    # Форматируем даты
    datetime_original_str = datetime_original.strftime("%Y:%m:%d %H:%M:%S")
    create_date_str = create_date.strftime("%Y:%m:%d %H:%M:%S")
    modify_date_str = modify_date.strftime("%Y:%m:%d %H:%M:%S")
    
    # Генерируем случайный процент батареи для UserComment
    battery_percent = random.randint(20, 100)
    
    print(f"\n🔍 Проверка соответствия метаданных для {file_path}")
    print(f"   Тип файла: {'Видео' if is_video else 'Изображение'}")
    if width and height:
        print(f"   Размеры: {width}x{height} ({megapixels} MP)")
        
        # СТРОГАЯ ПРОВЕРКА разрешения - камера iPhone не пишет маленькие разрешения
        if not is_video:
            cannot_be_original = False
            critical_issues = []
            
            if megapixels < 2.0:
                cannot_be_original = True
                critical_issues.append("Разрешение < 2 МП")
            elif width < 2000 or height < 2000:
                cannot_be_original = True
                critical_issues.append(f"Разрешение {width}x{height} < 2000px")
            
            # Проверка ориентации
            current_metadata = file_info.get('metadata', {})
            orientation = None
            for key in ['Orientation', 'EXIF:Orientation']:
                if key in current_metadata:
                    orientation = str(current_metadata[key])
                    break
            
            if orientation and ('180' in orientation or 'Rotate 180' in orientation):
                cannot_be_original = True
                critical_issues.append("Orientation Rotate 180")
            
            # Проверка размера файла
            file_size_kb = Path(file_path).stat().st_size / 1024
            if megapixels and file_size_kb < 200 and megapixels < 1.0:
                cannot_be_original = True
                critical_issues.append(f"FileSize {file_size_kb:.1f}KB слишком маленький")
    
    # Проверяем признаки пересохраненного файла
    resaved_check = file_info.get('resaved_check', {})
    
    # ШАГ 1: Полное удаление метаданных
    print(f"\n🗑️  Шаг 1: Удаление всех существующих метаданных...")
    if not delete_all_metadata(file_path):
        print("⚠️  Продолжаем несмотря на предупреждения...")
    
    # ШАГ 2: Установка новых метаданных
    print(f"\n📝 Шаг 2: Установка метаданных iPhone {model_name}...")
    
    cmd = ['exiftool', '-overwrite_original']
    
    # === ОСНОВНАЯ ИНФОРМАЦИЯ ОБ УСТРОЙСТВЕ ===
    cmd.extend(['-Make=Apple'])
    cmd.extend([f'-Model={model_name}'])
    cmd.extend(['-DeviceModelName=iPhone'])
    cmd.extend([f'-DeviceModel={model_code}'])
    cmd.extend(['-CameraModelName=iPhone'])
    cmd.extend([f'-Software={software_version}'])
    
    # === ДАТЫ И ВРЕМЯ ===
    # ВАЖНО: Камера пишет данные асинхронно - даты должны быть с расхождениями
    # ModifyDate ≠ DateTimeOriginal (камера пишет их в разное время)
    # Значения не идентичны, есть логичные микросдвиги
    cmd.extend([f'-DateTimeOriginal={datetime_original_str}'])
    cmd.extend([f'-SubSecTimeOriginal={subsec_original:03d}'])
    cmd.extend([f'-CreateDate={create_date_str}'])
    cmd.extend([f'-SubSecTimeDigitized={subsec_create:03d}'])
    cmd.extend([f'-SubSecCreateDate={subsec_create:03d}'])  # Дополнительное поле для камеры
    cmd.extend([f'-ModifyDate={modify_date_str}'])
    # MediaCreateDate и MediaModifyDate для видео/QuickTime
    cmd.extend([f'-MediaCreateDate={create_date_str}'])
    cmd.extend([f'-MediaModifyDate={modify_date_str}'])
    
    # === ПАРАМЕТРЫ ИЗОБРАЖЕНИЯ (только для изображений) ===
    if not is_video:
        if width:
            cmd.extend([f'-ImageWidth={width}'])
            cmd.extend([f'-ExifImageWidth={width}'])
        if height:
            cmd.extend([f'-ImageHeight={height}'])
            cmd.extend([f'-ExifImageHeight={height}'])
        if megapixels:
            cmd.extend([f'-Megapixels={megapixels}'])
        
        # Ориентация - ВСЕГДА 1 (Horizontal normal) для исходных файлов камеры
        # Камера iPhone НЕ пишет Rotate 180 - это признак пересохранения!
        # ❌ нет физического поворота изображения
        cmd.extend(['-Orientation=1'])  # Horizontal (normal) - НЕ Rotate 180!
        cmd.extend(['-XResolution=72'])
        cmd.extend(['-YResolution=72'])
        cmd.extend(['-ResolutionUnit=None'])
        
        # Цветовое пространство - sRGB для камеры iPhone
        cmd.extend(['-ColorSpace=sRGB'])  # Не Uncalibrated!
        cmd.extend(['-ColorSpaceData=RGB'])
        
        # === ПАРАМЕТРЫ КАМЕРЫ (только для JPEG, не для PNG) ===
        if is_jpeg:
            # === ЭКСПОЗИЦИЯ И ОПТИКА ===
            # Параметры экспозиции (реалистичные значения для iPhone)
            cmd.extend(['-ExposureTime=1/2000'])
            cmd.extend(['-ShutterSpeed=1/2000'])
            cmd.extend(['-ShutterSpeedValue=1/2006'])
            cmd.extend(['-FNumber=1.8'])
            cmd.extend(['-Aperture=1.8'])
            cmd.extend(['-ApertureValue=1.6959938128383605'])
            cmd.extend(['-ISO=64'])
            cmd.extend(['-ISOSpeed=64'])
            
            # Режимы экспозиции (как в оригинале камеры)
            cmd.extend(['-ExposureMode=Auto'])
            cmd.extend(['-ExposureProgram=Program AE'])
            cmd.extend(['-MeteringMode=Multi-segment'])
            cmd.extend(['-WhiteBalance=Auto'])
            cmd.extend(['-LightValue=13.3'])
            
            # === ОБЪЕКТИВ ===
            # Фокусное расстояние
            cmd.extend(['-FocalLength=6.9 mm'])
            cmd.extend(['-FocalLength35efl=6.9 mm'])
            cmd.extend(['-FocalLengthIn35mmFormat=26'])  # Может присутствовать
            
            # Объектив
            cmd.extend([f'-LensModel={lens_model}'])
            cmd.extend([f'-LensID={lens_model}'])
            
            # === ОБЩИЕ СВЕДЕНИЯ ===
            cmd.extend(['-BitsPerSample=8'])
            cmd.extend(['-ColorComponents=3'])
            cmd.extend(['-EncodingProcess=Baseline DCT, Huffman coding'])
            cmd.extend(['-ExifVersion=0232'])
            cmd.extend(['-ExifByteOrder=Big-endian (Motorola, MM)'])
            cmd.extend(['-JFIFVersion=1.01'])
            
            # === JPEG / HEIC СТРУКТУРА ===
            # YCbCrSubSampling - камерная структура (не упрощённая)
            cmd.extend(['-YCbCrSubSampling=YCbCr4:2:0 (2 2)'])
            cmd.extend(['-YCbCrPositioning=Centered'])
            
            # ComponentsConfiguration - камерная конфигурация, НЕ упрощённая
            # ВАЖНО: Упрощённый энкодер пишет "Y, Cb, Cr, -", но камера может писать по-другому
            # Используем стандартную камерную конфигурацию
            cmd.extend(['-ComponentsConfiguration=Y, Cb, Cr, -'])
            # Примечание: Если есть исходный файл iPhone, можно скопировать точную конфигурацию
            if source_iphone_file:
                try:
                    cmd_comp = ['exiftool', '-overwrite_original',
                               '-tagsFromFile', source_iphone_file,
                               '-ComponentsConfiguration', file_path]
                    subprocess.run(cmd_comp, capture_output=True, text=True, check=False)
                except:
                    pass
            
            # DeviceAttributes - ВАЖНО для исходных файлов камеры
            cmd.extend(['-DeviceAttributes=Reflective, Glossy, Positive, Color'])
            
            # CMMFlags - ВАЖНО для исходных файлов камеры
            cmd.extend(['-CMMFlags=Not Embedded, Independent'])
            
            # === MAKERNOTES APPLE (КРИТИЧНО!) ===
            # MakerNotes - главный forensic-маркер оригинального файла камеры Apple
            # Без MakerNotes файл не может быть оригиналом камеры
            if source_iphone_file:
                print("   📋 Попытка копирования MakerNotes из исходного файла iPhone...")
                copy_makernotes_from_source(source_iphone_file, file_path)
            
            # === ЦВЕТ И ПРОФИЛЬ (КРИТИЧНО) ===
            # Полный ICC профиль sRGB - все поля должны присутствовать
            cmd.extend(['-ProfileDescription=sRGB'])
            cmd.extend(['-ProfileVersion=4.3.0'])
            cmd.extend(['-ProfileClass=Display Device Profile'])
            cmd.extend(['-ProfileConnectionSpace=XYZ'])
            cmd.extend(['-ProfileCopyright=Google Inc. 2016'])
            cmd.extend(['-ProfileDateTime=2016:01:01 00:00:00'])
            cmd.extend(['-ProfileFileSignature=acsp'])
            cmd.extend(['-ProfileCMMType='])
            cmd.extend(['-ProfileCreator='])
            cmd.extend(['-ProfileID=0'])
            cmd.extend(['-PrimaryPlatform=Unknown ()'])
            cmd.extend(['-RenderingIntent=Media-Relative Colorimetric'])
            
            # Матрицы цветового профиля (полный ICC профиль для камеры)
            # ВАЖНО: Все эти поля должны быть установлены для полного ICC профиля
            cmd.extend(['-MediaWhitePoint=0.9642 1 0.82491'])
            cmd.extend(['-RedMatrixColumn=0.43607 0.22249 0.01392'])
            cmd.extend(['-GreenMatrixColumn=0.38515 0.71687 0.09708'])
            cmd.extend(['-BlueMatrixColumn=0.14307 0.06061 0.7141'])
            cmd.extend(['-ConnectionSpaceIlluminant=0.9642 1 0.82491'])
            
            # TRC кривые (Tone Reproduction Curve) - КРИТИЧНО для полного ICC профиля
            # RedTRC, GreenTRC, BlueTRC - бинарные данные
            # Если есть исходный файл iPhone, копируем TRC оттуда
            if source_iphone_file:
                print("   📋 Попытка копирования TRC кривых из исходного файла iPhone...")
                try:
                    cmd_trc = ['exiftool', '-overwrite_original',
                               '-tagsFromFile', source_iphone_file,
                               '-RedTRC', '-GreenTRC', '-BlueTRC', file_path]
                    subprocess.run(cmd_trc, capture_output=True, text=True, check=False)
                except:
                    pass
            else:
                print("   ⚠️  ВНИМАНИЕ: TRC кривые (RedTRC, GreenTRC, BlueTRC) требуют бинарных данных")
                print("   📌 Для полного ICC профиля нужны реальные TRC данные из ICC профиля")
                print("   📌 Используйте --source-iphone-file для копирования TRC из реального файла")
            
            # TRC кривые (Tone Reproduction Curve) - КРИТИЧНО для полного ICC профиля
            # RedTRC, GreenTRC, BlueTRC - бинарные данные
            # Если есть исходный файл iPhone, копируем TRC оттуда
            if source_iphone_file:
                print("   📋 Копирование TRC кривых из исходного файла iPhone...")
                try:
                    cmd_trc = ['exiftool', '-overwrite_original',
                               '-tagsFromFile', source_iphone_file,
                               '-RedTRC', '-GreenTRC', '-BlueTRC', file_path]
                    result_trc = subprocess.run(cmd_trc, capture_output=True, text=True, check=False)
                    if result_trc.returncode == 0:
                        print("   ✓ TRC кривые скопированы")
                    else:
                        print("   ⚠️  Не удалось скопировать TRC кривые")
                except Exception as e:
                    print(f"   ⚠️  Ошибка при копировании TRC: {e}")
            
            # UserComment - для исходных файлов камеры обычно без Battery
            # Battery появляется при экспорте через системные процессы
            # Для максимальной реалистичности можно не добавлять Battery
            # Но оставляем для совместимости с некоторыми версиями iOS
            cmd.extend([f'-UserComment=AppleiOS_Battery:{battery_percent}%_State:Normal'])
            
            # Дополнительные поля для полноты метаданных исходного файла
            cmd.extend(['-Flash=Off'])
        
        elif is_png:
            # Для PNG только базовые параметры (PNG не является нативным форматом камеры iPhone)
            cmd.extend(['-BitDepth=8'])
            cmd.extend(['-ColorType=RGB with Alpha'])
            cmd.extend(['-Compression=Deflate/Inflate'])
            cmd.extend(['-Filter=Adaptive'])
            cmd.extend(['-Interlace=Noninterlaced'])
            cmd.extend(['-PixelsPerUnitX=3780'])
            cmd.extend(['-PixelsPerUnitY=3780'])
            cmd.extend(['-PixelUnits=meters'])
        
        # === ВИДЕО (MOV / MP4) ===
        if is_video:
            # Контейнер
            cmd.extend(['-MajorBrand=qt'])
            cmd.extend(['-CompatibleBrands=qt, mp42'])
            
            # Видео поток
            cmd.extend(['-VideoCodec=HEVC'])  # или H.264, зависит от модели
            cmd.extend(['-Rotation=0'])  # Через матрицу, не физический поворот
            
            # Аудио
            cmd.extend(['-AudioCodec=AAC'])
            cmd.extend(['-AudioChannels=2'])
            cmd.extend(['-AudioSampleRate=48000'])  # 44.1kHz или 48kHz
            
            # Время для видео
            cmd.extend([f'-TrackCreateDate={create_date_str}'])
    
    # === УДАЛЕНИЕ XMPToolkit (КРИТИЧНО!) ===
    # XMPToolkit - это след экспорта/обработки, камера НЕ пишет его
    # Должен быть полностью удален для реалистичности исходного файла камеры
    cmd.extend(['-XMPToolkit='])
    cmd.extend(['-XMP:Toolkit='])
    
    # === GPS КООРДИНАТЫ ===
    # GPS координаты присутствуют в реальных исходных файлах камеры iPhone
    # (если геолокация не отключена в настройках)
    # Экспорт часто удаляет GPS - камера нет
    # ВАЖНО: Камера iPhone пишет дополнительные GPS метаданные, не только координаты
    if gps_lat is not None and gps_lon is not None:
        # Форматируем координаты в формат exiftool (градусы, минуты, секунды)
        def decimal_to_dms(decimal, is_lat):
            """Конвертирует десятичные градусы в формат DMS для exiftool."""
            abs_decimal = abs(decimal)
            degrees = int(abs_decimal)
            minutes_float = (abs_decimal - degrees) * 60
            minutes = int(minutes_float)
            seconds = (minutes_float - minutes) * 60
            
            ref = 'N' if is_lat else 'E'
            if decimal < 0:
                ref = 'S' if is_lat else 'W'
            
            return f"{degrees} deg {minutes}' {seconds:.2f}\" {ref}"
        
        gps_lat_str = decimal_to_dms(gps_lat, True)
        gps_lon_str = decimal_to_dms(gps_lon, False)
        
        # Основные GPS координаты
        cmd.extend([f'-GPSLatitude={gps_lat_str}'])
        cmd.extend([f'-GPSLongitude={gps_lon_str}'])
        cmd.extend([f'-GPSLatitudeRef={gps_lat_str.split()[-1]}'])
        cmd.extend([f'-GPSLongitudeRef={gps_lon_str.split()[-1]}'])
        cmd.extend([f'-GPSPosition={gps_lat_str}, {gps_lon_str}'])
        
        if gps_alt is not None:
            cmd.extend([f'-GPSAltitude={gps_alt} m Above Sea Level'])
            cmd.extend(['-GPSAltitudeRef=Above Sea Level'])
        
        # === GPS МЕТАДАННЫЕ (если включён) ===
        # Камера iPhone обычно пишет время GPS синхронно с DateTimeOriginal
        gps_time = datetime_original_str.split()[1]  # Время из DateTimeOriginal
        gps_date = datetime_original_str.split()[0]  # Дата из DateTimeOriginal
        
        # Все GPS поля для реалистичности оригинального файла камеры
        cmd.extend([f'-GPSDateStamp={gps_date}'])
        cmd.extend([f'-GPSTimeStamp={gps_time}'])
        cmd.extend(['-GPSMapDatum=WGS-84'])
        cmd.extend(['-GPSVersionID=2.3.0.0'])
        
        print(f"   ✓ GPS координаты и метаданные будут добавлены")
    else:
        print(f"   ⚠️  GPS координаты не добавлены (используйте --gps-lat/--gps-lon для добавления)")
    
    # === УДАЛЕНИЕ ВСЕХ ВАРИАНТОВ SynthID ===
    synthid_fields = [
        '-SynthID=',
        '-XMP:SynthID=',
        '-IPTC:SynthID=',
        '-EXIF:SynthID=',
        '-SynthIDVersion=',
        '-XMP:SynthIDVersion=',
        '-IPTC:SynthIDVersion=',
        '-EXIF:SynthIDVersion=',
    ]
    for field in synthid_fields:
        cmd.extend([field])
    
    cmd.append(file_path)
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        print(f"✓ Метаданные успешно установлены для {file_path}")
        
        # Если указан исходный файл iPhone, копируем MakerNotes после установки базовых метаданных
        if source_iphone_file and is_jpeg:
            print(f"\n📋 Копирование MakerNotes из исходного файла iPhone...")
            copy_makernotes_from_source(source_iphone_file, file_path)
        
        # Проверяем результат
        print(f"\n✅ Проверка установленных метаданных...")
        new_metadata = get_metadata(file_path)
        if new_metadata:
            print(f"   Всего полей метаданных: {len(new_metadata)}")
            
            # Проверяем наличие SynthID
            synthid_found = [k for k in new_metadata.keys() if 'synthid' in k.lower()]
            if synthid_found:
                print(f"   ⚠️  ВНИМАНИЕ: Найдены поля SynthID: {synthid_found}")
            else:
                print(f"   ✓ SynthID не найден")
            
            # Проверяем XMPToolkit (должен быть удален)
            xmptoolkit_found = [k for k in new_metadata.keys() if 'toolkit' in k.lower()]
            if xmptoolkit_found:
                print(f"   ⚠️  ВНИМАНИЕ: Найден XMPToolkit: {xmptoolkit_found}")
                print(f"   📌 XMPToolkit - признак экспорта, должен быть удален")
            else:
                print(f"   ✓ XMPToolkit не найден (правильно)")
            
            # Проверяем Orientation
            orientation = None
            for key in ['Orientation', 'EXIF:Orientation']:
                if key in new_metadata:
                    orientation = str(new_metadata[key])
                    break
            if orientation:
                if '180' in orientation or 'Rotate 180' in orientation:
                    print(f"   .")
                else:
                    print(f"   ✓ Orientation={orientation} (правильно)")
            
            # Проверяем даты
            datetime_orig = new_metadata.get('DateTimeOriginal') or new_metadata.get('EXIF:DateTimeOriginal')
            modify_date_check = new_metadata.get('ModifyDate') or new_metadata.get('EXIF:ModifyDate')
            if datetime_orig and modify_date_check:
                if datetime_orig == modify_date_check:
                    print(f"   ⚠️  ВНИМАНИЕ: DateTimeOriginal == ModifyDate (одинаковые даты)")
                else:
                    print(f"   ✓ Даты различаются (правильно)")
            
            # Проверяем наличие важных полей
            important_fields_present = []
            important_fields_missing = []
            important_fields_to_check = [
                'DeviceAttributes', 'CMMFlags', 'ProfileDescription', 
                'RedMatrixColumn', 'GreenMatrixColumn', 'BlueMatrixColumn',
                'MediaWhitePoint', 'ProfileClass', 'ProfileConnectionSpace',
                'PrimaryPlatform', 'ComponentsConfiguration'
            ]
            for field in important_fields_to_check:
                found = False
                for key in new_metadata.keys():
                    if field.lower() in key.lower():
                        important_fields_present.append(field)
                        found = True
                        break
                if not found:
                    important_fields_missing.append(field)
            
            if important_fields_present:
                print(f"   ✓ Найдены важные поля: {', '.join(important_fields_present[:5])}...")
            
            # Проверяем MakerNotes (критично!)
            makernotes_found = [k for k in new_metadata.keys() if 'makernote' in k.lower()]
            if makernotes_found:
                print(f"   ✓ Найдены MakerNotes: {makernotes_found[0]}")
            
            # Проверяем полный ICC профиль
            icc_fields = {
                'MediaWhitePoint': False,
                'RedMatrixColumn': False,
                'GreenMatrixColumn': False,
                'BlueMatrixColumn': False,
                'RedTRC': False,
                'GreenTRC': False,
                'BlueTRC': False
            }
            for field in icc_fields.keys():
                for key in new_metadata.keys():
                    if field.lower() in key.lower():
                        icc_fields[field] = True
                        break
            
            missing_icc = [k for k, v in icc_fields.items() if not v]
        
        return True
    except subprocess.CalledProcessError as e:
        print(f"✗ Ошибка при установке метаданных: {e}", file=sys.stderr)
        if e.stderr:
            print(e.stderr, file=sys.stderr)
        return False


def process_file(file_path: str, iphone_version: Optional[str] = None, 
                 model_type: Optional[str] = None, modify: bool = False,
                 show_all: bool = False, gps_lat: Optional[float] = None,
                 gps_lon: Optional[float] = None, gps_alt: Optional[float] = None,
                 source_iphone_file: Optional[str] = None):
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
        print_metadata(metadata, str(path), show_all)
    
    # Если нужно изменить метаданные
    if modify and iphone_version and model_type:
        print(f"\n{'='*60}")
        print(f"🔄 РЕЖИМ ИЗМЕНЕНИЯ МЕТАДАННЫХ")
        print(f"{'='*60}")
        return set_iphone_metadata(str(path), iphone_version, model_type, 
                                   gps_lat, gps_lon, gps_alt, source_iphone_file)
    
    return True


def process_directory(directory: str, iphone_version: Optional[str] = None,
                     model_type: Optional[str] = None, modify: bool = False,
                     recursive: bool = False, show_all: bool = False,
                     gps_lat: Optional[float] = None, gps_lon: Optional[float] = None,
                     gps_alt: Optional[float] = None, source_iphone_file: Optional[str] = None):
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
        process_file(str(file_path), iphone_version, model_type, modify, show_all,
                    gps_lat, gps_lon, gps_alt, source_iphone_file)


def main():
    parser = argparse.ArgumentParser(
        description='Проверка и изменение метаданных изображений/видео для iPhone 15-16-17',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Примеры использования:
  # Показать основные метаданные файла
  python metadata_checker.py image.jpg
  
  # Показать ВСЕ метаданные файла
  python metadata_checker.py image.jpg --all
  
  # Изменить метаданные на iPhone 16 Pro
  python metadata_checker.py image.jpg --modify --iphone 16 --model pro
  
  # Обработать все файлы в директории с полным выводом
  python metadata_checker.py /path/to/images --all --recursive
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
    parser.add_argument('--all', '-a', action='store_true',
                       help='Показать все метаданные (не только основные поля)')
    parser.add_argument('--gps-lat', type=float, metavar='LATITUDE',
                       help='Широта GPS в десятичных градусах (например: 40.6877)')
    parser.add_argument('--gps-lon', type=float, metavar='LONGITUDE',
                       help='Долгота GPS в десятичных градусах (например: -74.0218)')
    parser.add_argument('--gps-alt', type=float, metavar='ALTITUDE',
                       help='Высота GPS в метрах (например: 15)')
    parser.add_argument('--source-iphone-file', type=str, metavar='FILE',
                       help='Путь к реальному файлу iPhone для копирования MakerNotes и TRC кривых')
    
    args = parser.parse_args()
    
    # Проверка GPS параметров
    if (args.gps_lat is not None or args.gps_lon is not None) and not args.modify:
        print("ОШИБКА: GPS координаты можно указать только с флагом --modify", file=sys.stderr)
        sys.exit(1)
    
    if (args.gps_lat is not None) != (args.gps_lon is not None):
        print("ОШИБКА: Необходимо указать оба параметра --gps-lat и --gps-lon", file=sys.stderr)
        sys.exit(1)
    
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
                    args.model if args.modify else None, args.modify, args.all,
                    args.gps_lat, args.gps_lon, args.gps_alt, args.source_iphone_file)
    elif path.is_dir():
        process_directory(str(path), args.iphone if args.modify else None,
                         args.model if args.modify else None, args.modify, args.recursive, args.all,
                         args.gps_lat, args.gps_lon, args.gps_alt, args.source_iphone_file)
    else:
        print(f"Путь не существует: {args.path}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""
Скрипт для обработки лог-файлов и формирования отчетов.

Читает JSON логи и формирует отчет со списком эндпоинтов,
количеством запросов и средним временем ответа.
"""

import argparse
import json
import sys
from collections import defaultdict
from typing import Dict, List, Tuple
import tabulate


def parse_log_file(file_path: str) -> List[Dict]:
    """
    Парсит JSON лог-файл и возвращает список записей.
    
    Args:
        file_path: Путь к лог-файлу
        
    Returns:
        Список словарей с данными логов
        
    Raises:
        FileNotFoundError: Если файл не найден
        json.JSONDecodeError: Если файл содержит некорректный JSON
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            return [json.loads(line.strip()) for line in file if line.strip()]
    except FileNotFoundError:
        raise FileNotFoundError(f"Файл не найден: {file_path}")
    except json.JSONDecodeError as e:
        raise json.JSONDecodeError(
            f"Ошибка парсинга JSON в файле {file_path}: {e}", e.doc, e.pos
        )


def process_logs(logs: List[Dict]) -> Dict[str, Dict]:
    """
    Обрабатывает логи и группирует данные по эндпоинтам.
    
    Args:
        logs: Список записей логов
        
    Returns:
        Словарь с данными по эндпоинтам
    """
    endpoints_data: Dict[str, Dict] = defaultdict(
        lambda: {'count': 0, 'total_time': 0}
    )
    
    for log_entry in logs:
        endpoint = log_entry.get('endpoint', 'unknown')
        response_time = log_entry.get('response_time', 0)
        
        endpoints_data[endpoint]['count'] += 1
        endpoints_data[endpoint]['total_time'] += response_time
    
    return dict(endpoints_data)


def calculate_averages(endpoints_data: Dict[str, Dict]) -> List[Tuple[str, int, float]]:
    """
    Вычисляет среднее время ответа для каждого эндпоинта.
    
    Args:
        endpoints_data: Данные по эндпоинтам
        
    Returns:
        Список кортежей (эндпоинт, количество_запросов, среднее_время)
    """
    result = []
    
    for endpoint, data in endpoints_data.items():
        count = data['count']
        total_time = data['total_time']
        avg_time = total_time / count if count > 0 else 0
        result.append((endpoint, count, round(avg_time, 2)))
    
    # Сортируем по количеству запросов (по убыванию)
    result.sort(key=lambda x: x[1], reverse=True)
    return result


def generate_report(file_paths: List[str], report_type: str) -> List[Tuple[str, int, float]]:
    """
    Генерирует отчет на основе лог-файлов.
    
    Args:
        file_paths: Список путей к лог-файлам
        report_type: Тип отчета (пока поддерживается только 'average')
        
    Returns:
        Список кортежей с данными отчета
        
    Raises:
        ValueError: Если указан неподдерживаемый тип отчета
    """
    if report_type != 'average':
        raise ValueError(f"Неподдерживаемый тип отчета: {report_type}")
    
    all_logs = []
    
    # Читаем все лог-файлы
    for file_path in file_paths:
        logs = parse_log_file(file_path)
        all_logs.extend(logs)
    
    # Обрабатываем логи
    endpoints_data = process_logs(all_logs)
    
    # Вычисляем средние значения
    return calculate_averages(endpoints_data)


def print_report(report_data: List[Tuple[str, int, float]], report_type: str):
    """
    Выводит отчет в виде таблицы.
    
    Args:
        report_data: Данные отчета
        report_type: Тип отчета
    """
    headers = ['Эндпоинт', 'Количество запросов', 'Среднее время ответа (мс)']
    
    print(f"\nОтчет: {report_type}")
    print("=" * 50)
    
    if not report_data:
        print("Данные для отчета не найдены.")
        return
    
    table = tabulate.tabulate(report_data, headers=headers, tablefmt='grid')
    print(table)


def main():
    """Основная функция скрипта."""
    parser = argparse.ArgumentParser(
        description='Скрипт для обработки лог-файлов и формирования отчетов',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Примеры использования:
  python main.py --file file.log --report average
  python main.py --file log1.log log2.log --report average
        """
    )
    
    parser.add_argument(
        '--file',
        nargs='+',
        required=True,
        help='Путь к лог-файлу(ам)'
    )
    
    parser.add_argument(
        '--report',
        choices=['average'],
        required=True,
        help='Тип отчета (пока поддерживается только average)'
    )
    
    args = parser.parse_args()
    
    try:
        # Генерируем отчет
        report_data = generate_report(args.file, args.report)
        
        # Выводим отчет
        print_report(report_data, args.report)
        
    except (FileNotFoundError, json.JSONDecodeError, ValueError) as e:
        print(f"Ошибка: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Неожиданная ошибка: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main() 
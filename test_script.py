#!/usr/bin/env python3
"""
Простой тестовый скрипт для проверки работы основных функций.
"""

import json
from collections import defaultdict
from typing import Dict, List, Tuple

def parse_log_file(file_path: str) -> List[Dict]:
    """Парсит JSON лог-файл и возвращает список записей."""
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            return [json.loads(line.strip()) for line in file if line.strip()]
    except FileNotFoundError:
        raise FileNotFoundError(f"Файл не найден: {file_path}")
    except json.JSONDecodeError as e:
        raise json.JSONDecodeError(f"Ошибка парсинга JSON в файле {file_path}: {e}", e.doc, e.pos)

def process_logs(logs: List[Dict]) -> Dict[str, Dict]:
    """Обрабатывает логи и группирует данные по эндпоинтам."""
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
    """Вычисляет среднее время ответа для каждого эндпоинта."""
    result = []
    
    for endpoint, data in endpoints_data.items():
        count = data['count']
        total_time = data['total_time']
        avg_time = total_time / count if count > 0 else 0
        result.append((endpoint, count, round(avg_time, 2)))
    
    # Сортируем по количеству запросов (по убыванию)
    result.sort(key=lambda x: x[1], reverse=True)
    return result

def main():
    """Основная функция для тестирования."""
    print("Тестирование скрипта обработки лог-файлов...")
    
    try:
        # Читаем лог-файл
        logs = parse_log_file('sample_logs.log')
        print(f"Прочитано {len(logs)} записей из лог-файла")
        
        # Обрабатываем логи
        endpoints_data = process_logs(logs)
        print(f"Найдено {len(endpoints_data)} уникальных эндпоинтов")
        
        # Вычисляем средние значения
        result = calculate_averages(endpoints_data)
        
        # Выводим результаты
        print("\nРезультаты обработки:")
        print("=" * 60)
        print(f"{'Эндпоинт':<25} {'Количество':<12} {'Среднее время (мс)':<20}")
        print("-" * 60)
        
        for endpoint, count, avg_time in result:
            print(f"{endpoint:<25} {count:<12} {avg_time:<20}")
        
        print("=" * 60)
        print("Тестирование завершено успешно!")
        
    except Exception as e:
        print(f"Ошибка: {e}")

if __name__ == '__main__':
    main() 
"""
Тесты для скрипта обработки лог-файлов.
"""

import json
import tempfile
import os
import pytest
from unittest.mock import patch, mock_open
from main import (
    parse_log_file,
    process_logs,
    calculate_averages,
    generate_report,
    print_report
)


class TestParseLogFile:
    """Тесты для функции parse_log_file."""
    
    def test_parse_valid_log_file(self):
        """Тест парсинга корректного лог-файла."""
        test_data = [
            '{"endpoint": "/api/users", "response_time": 150}',
            '{"endpoint": "/api/posts", "response_time": 200}',
            '{"endpoint": "/api/users", "response_time": 100}'
        ]
        
        with tempfile.NamedTemporaryFile(mode='w', delete=False) as f:
            f.write('\n'.join(test_data))
            temp_file = f.name
        
        try:
            result = parse_log_file(temp_file)
            assert len(result) == 3
            assert result[0]['endpoint'] == '/api/users'
            assert result[0]['response_time'] == 150
            assert result[1]['endpoint'] == '/api/posts'
            assert result[1]['response_time'] == 200
        finally:
            os.unlink(temp_file)
    
    def test_parse_empty_file(self):
        """Тест парсинга пустого файла."""
        with tempfile.NamedTemporaryFile(mode='w', delete=False) as f:
            temp_file = f.name
        
        try:
            result = parse_log_file(temp_file)
            assert result == []
        finally:
            os.unlink(temp_file)
    
    def test_parse_file_with_empty_lines(self):
        """Тест парсинга файла с пустыми строками."""
        test_data = [
            '{"endpoint": "/api/users", "response_time": 150}',
            '',
            '{"endpoint": "/api/posts", "response_time": 200}',
            '   ',
            '{"endpoint": "/api/users", "response_time": 100}'
        ]
        
        with tempfile.NamedTemporaryFile(mode='w', delete=False) as f:
            f.write('\n'.join(test_data))
            temp_file = f.name
        
        try:
            result = parse_log_file(temp_file)
            assert len(result) == 3
        finally:
            os.unlink(temp_file)
    
    def test_parse_invalid_json(self):
        """Тест парсинга файла с некорректным JSON."""
        test_data = [
            '{"endpoint": "/api/users", "response_time": 150}',
            'invalid json line',
            '{"endpoint": "/api/posts", "response_time": 200}'
        ]
        
        with tempfile.NamedTemporaryFile(mode='w', delete=False) as f:
            f.write('\n'.join(test_data))
            temp_file = f.name
        
        try:
            with pytest.raises(json.JSONDecodeError):
                parse_log_file(temp_file)
        finally:
            os.unlink(temp_file)
    
    def test_file_not_found(self):
        """Тест обработки несуществующего файла."""
        with pytest.raises(FileNotFoundError):
            parse_log_file('nonexistent_file.log')


class TestProcessLogs:
    """Тесты для функции process_logs."""
    
    def test_process_logs_basic(self):
        """Базовый тест обработки логов."""
        logs = [
            {'endpoint': '/api/users', 'response_time': 150},
            {'endpoint': '/api/posts', 'response_time': 200},
            {'endpoint': '/api/users', 'response_time': 100},
            {'endpoint': '/api/posts', 'response_time': 250}
        ]
        
        result = process_logs(logs)
        
        assert '/api/users' in result
        assert '/api/posts' in result
        assert result['/api/users']['count'] == 2
        assert result['/api/users']['total_time'] == 250
        assert result['/api/posts']['count'] == 2
        assert result['/api/posts']['total_time'] == 450
    
    def test_process_logs_missing_fields(self):
        """Тест обработки логов с отсутствующими полями."""
        logs = [
            {'endpoint': '/api/users', 'response_time': 150},
            {'endpoint': '/api/posts'},  # отсутствует response_time
            {'response_time': 200},  # отсутствует endpoint
            {'endpoint': '/api/users', 'response_time': 100}
        ]
        
        result = process_logs(logs)
        
        assert '/api/users' in result
        assert '/api/posts' in result
        assert 'unknown' in result
        assert result['/api/users']['count'] == 2
        assert result['/api/users']['total_time'] == 250
        assert result['/api/posts']['count'] == 1
        assert result['/api/posts']['total_time'] == 0
        assert result['unknown']['count'] == 1
        assert result['unknown']['total_time'] == 200
    
    def test_process_empty_logs(self):
        """Тест обработки пустого списка логов."""
        result = process_logs([])
        assert result == {}


class TestCalculateAverages:
    """Тесты для функции calculate_averages."""
    
    def test_calculate_averages_basic(self):
        """Базовый тест вычисления средних значений."""
        endpoints_data = {
            '/api/users': {'count': 2, 'total_time': 250},
            '/api/posts': {'count': 3, 'total_time': 600},
            '/api/comments': {'count': 1, 'total_time': 100}
        }
        
        result = calculate_averages(endpoints_data)
        
        assert len(result) == 3
        # Проверяем сортировку по количеству запросов (по убыванию)
        assert result[0][0] == '/api/posts'  # 3 запроса
        assert result[1][0] == '/api/users'  # 2 запроса
        assert result[2][0] == '/api/comments'  # 1 запрос
        
        # Проверяем вычисления
        assert result[0][1] == 3  # количество
        assert result[0][2] == 200.0  # среднее время (600/3)
        assert result[1][1] == 2
        assert result[1][2] == 125.0  # (250/2)
        assert result[2][1] == 1
        assert result[2][2] == 100.0
    
    def test_calculate_averages_zero_count(self):
        """Тест вычисления средних значений с нулевым количеством."""
        endpoints_data = {
            '/api/users': {'count': 0, 'total_time': 0}
        }
        
        result = calculate_averages(endpoints_data)
        
        assert len(result) == 1
        assert result[0][1] == 0
        assert result[0][2] == 0.0
    
    def test_calculate_averages_empty_data(self):
        """Тест вычисления средних значений для пустых данных."""
        result = calculate_averages({})
        assert result == []


class TestGenerateReport:
    """Тесты для функции generate_report."""
    
    def test_generate_report_average(self):
        """Тест генерации отчета типа average."""
        test_data = [
            '{"endpoint": "/api/users", "response_time": 150}',
            '{"endpoint": "/api/posts", "response_time": 200}',
            '{"endpoint": "/api/users", "response_time": 100}'
        ]
        
        with tempfile.NamedTemporaryFile(mode='w', delete=False) as f:
            f.write('\n'.join(test_data))
            temp_file = f.name
        
        try:
            result = generate_report([temp_file], 'average')
            
            assert len(result) == 2
            # Проверяем сортировку
            assert result[0][0] == '/api/users'  # 2 запроса
            assert result[1][0] == '/api/posts'  # 1 запрос
        finally:
            os.unlink(temp_file)
    
    def test_generate_report_multiple_files(self):
        """Тест генерации отчета из нескольких файлов."""
        test_data1 = [
            '{"endpoint": "/api/users", "response_time": 150}',
            '{"endpoint": "/api/posts", "response_time": 200}'
        ]
        test_data2 = [
            '{"endpoint": "/api/users", "response_time": 100}',
            '{"endpoint": "/api/comments", "response_time": 50}'
        ]
        
        with tempfile.NamedTemporaryFile(mode='w', delete=False) as f1:
            f1.write('\n'.join(test_data1))
            temp_file1 = f1.name
        
        with tempfile.NamedTemporaryFile(mode='w', delete=False) as f2:
            f2.write('\n'.join(test_data2))
            temp_file2 = f2.name
        
        try:
            result = generate_report([temp_file1, temp_file2], 'average')
            
            assert len(result) == 3
            # Проверяем, что данные объединились
            users_data = next(item for item in result if item[0] == '/api/users')
            assert users_data[1] == 2  # общее количество запросов
            assert users_data[2] == 125.0  # среднее время ((150+100)/2)
        finally:
            os.unlink(temp_file1)
            os.unlink(temp_file2)
    
    def test_generate_report_invalid_type(self):
        """Тест генерации отчета с неподдерживаемым типом."""
        with pytest.raises(ValueError, match="Неподдерживаемый тип отчета"):
            generate_report([], 'invalid_type')


class TestPrintReport:
    """Тесты для функции print_report."""
    
    @patch('builtins.print')
    def test_print_report_with_data(self, mock_print):
        """Тест вывода отчета с данными."""
        report_data = [
            ('/api/users', 2, 125.0),
            ('/api/posts', 1, 200.0)
        ]
        
        print_report(report_data, 'average')
        
        # Проверяем, что print был вызван
        assert mock_print.called
    
    @patch('builtins.print')
    def test_print_report_empty_data(self, mock_print):
        """Тест вывода отчета с пустыми данными."""
        print_report([], 'average')
        
        # Проверяем, что выводится сообщение об отсутствии данных
        mock_print.assert_any_call("Данные для отчета не найдены.")


class TestIntegration:
    """Интеграционные тесты."""
    
    def test_full_workflow(self):
        """Тест полного рабочего процесса."""
        test_data = [
            '{"endpoint": "/api/users", "response_time": 150}',
            '{"endpoint": "/api/posts", "response_time": 200}',
            '{"endpoint": "/api/users", "response_time": 100}',
            '{"endpoint": "/api/comments", "response_time": 75}',
            '{"endpoint": "/api/posts", "response_time": 250}'
        ]
        
        with tempfile.NamedTemporaryFile(mode='w', delete=False) as f:
            f.write('\n'.join(test_data))
            temp_file = f.name
        
        try:
            # Полный процесс
            logs = parse_log_file(temp_file)
            endpoints_data = process_logs(logs)
            result = calculate_averages(endpoints_data)
            
            # Проверяем результаты
            assert len(result) == 3
            
            # Находим данные по эндпоинтам
            users_data = next(item for item in result if item[0] == '/api/users')
            posts_data = next(item for item in result if item[0] == '/api/posts')
            comments_data = next(item for item in result if item[0] == '/api/comments')
            
            # Проверяем вычисления
            assert users_data[1] == 2  # количество запросов
            assert users_data[2] == 125.0  # среднее время ((150+100)/2)
            
            assert posts_data[1] == 2
            assert posts_data[2] == 225.0  # ((200+250)/2)
            
            assert comments_data[1] == 1
            assert comments_data[2] == 75.0
        finally:
            os.unlink(temp_file) 
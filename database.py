import sqlite3
from datetime import datetime
import json
import os

class Database:
    def __init__(self, db_path='reviews.db'):
        self.db_path = db_path
        self.init_db()
    
    def get_connection(self):
        """Получить подключение к БД"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def init_db(self):
        """Создание таблиц"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Таблица отзывов
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS reviews (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL DEFAULT 'Анонимно',
                    category TEXT NOT NULL,
                    rating INTEGER DEFAULT 0,
                    text TEXT NOT NULL,
                    date TEXT NOT NULL,
                    status TEXT DEFAULT 'pending',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    moderated_at TIMESTAMP,
                    moderated_by INTEGER
                )
            ''')
            
            # Индексы
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_status ON reviews(status)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_date ON reviews(date)')
            
            conn.commit()
        
        print("✅ База данных инициализирована")
    
    def add_review(self, review_data):
        """Добавить новый отзыв"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO reviews (name, category, rating, text, date, status)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (
                review_data.get('name', 'Анонимно'),
                review_data.get('category', 'work-review'),
                review_data.get('rating', 0),
                review_data.get('text', ''),
                datetime.now().strftime('%d.%m.%Y'),
                'pending'
            ))
            review_id = cursor.lastrowid
            conn.commit()
            return review_id
    
    def get_pending_reviews(self):
        """Получить отзывы на модерации"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM reviews 
                WHERE status = 'pending' 
                ORDER BY created_at DESC
            ''')
            return [dict(row) for row in cursor.fetchall()]
    
    def get_review_by_id(self, review_id):
        """Получить отзыв по ID"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM reviews WHERE id = ?', (review_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
    
    def update_review_status(self, review_id, status, admin_id=None):
        """Обновить статус отзыва"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE reviews 
                SET status = ?, moderated_at = CURRENT_TIMESTAMP, moderated_by = ?
                WHERE id = ?
            ''', (status, admin_id, review_id))
            conn.commit()
            return cursor.rowcount > 0
    
    def get_published_reviews(self, limit=10):
        """Получить опубликованные отзывы"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM reviews 
                WHERE status = 'published' 
                ORDER BY moderated_at DESC 
                LIMIT ?
            ''', (limit,))
            return [dict(row) for row in cursor.fetchall()]
    
    def get_stats(self):
        """Получить статистику"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute("SELECT COUNT(*) FROM reviews WHERE status = 'pending'")
            pending = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM reviews WHERE status = 'published'")
            published = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM reviews WHERE status = 'rejected'")
            rejected = cursor.fetchone()[0]
            
            cursor.execute("SELECT AVG(rating) FROM reviews WHERE status = 'published' AND rating > 0")
            avg_rating = cursor.fetchone()[0] or 0
            
            return {
                'pending': pending,
                'published': published,
                'rejected': rejected,
                'total': pending + published + rejected,
                'avg_rating': round(avg_rating, 1)
            }
from flask import Flask, request, jsonify
from flask_cors import CORS
from database import Database
from config import Config
import logging
from datetime import datetime

app = Flask(__name__)
CORS(app)

db = Database()
config = Config()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def verify_api_key():
    """Проверка API ключа"""
    api_key = request.headers.get('X-API-Key')
    return api_key and api_key == config.API_KEY

@app.route('/api/submit-review', methods=['POST'])
def submit_review():
    """Принять новый отзыв"""
    try:
        data = request.json
        logger.info(f"Новый отзыв от {data.get('name', 'Аноним')}")
        
        if not data.get('text'):
            return jsonify({'error': 'Текст отзыва обязателен'}), 400
        
        review_id = db.add_review({
            'name': data.get('name', 'Анонимно'),
            'category': data.get('category', 'work-review'),
            'rating': int(data.get('rating', 0)),
            'text': data['text']
        })
        
        return jsonify({
            'success': True,
            'review_id': review_id,
            'message': 'Спасибо! Отзыв отправлен модератору'
        })
        
    except Exception as e:
        logger.error(f"Ошибка: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/reviews', methods=['GET'])
def get_reviews():
    """Получить опубликованные отзывы"""
    try:
        limit = request.args.get('limit', 10, type=int)
        reviews = db.get_published_reviews(limit)
        
        result = []
        for r in reviews:
            result.append({
                'id': r['id'],
                'name': r['name'],
                'rating': r['rating'],
                'text': r['text'],
                'date': r['date'],
                'category': r['category']
            })
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Ошибка: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/health', methods=['GET'])
def health():
    """Проверка работы"""
    return jsonify({
        'status': 'ok',
        'bot': 'running',
        'database': 'connected',
        'admin_id': config.ADMIN_ID,
        'time': datetime.now().isoformat()
    })

if __name__ == '__main__':
    print("🌐 API сервер запущен на порту 5000")
    app.run(host='0.0.0.0', port=5000, debug=False)
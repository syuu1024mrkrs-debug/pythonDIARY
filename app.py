# koment
import sqlite3
from datetime import datetime

from flask import Flask, render_template, request, redirect, url_for

app = Flask(__name__)

DB_NAME = 'diary.db'

# =========================
# データベース関連
# =========================
def get_db_connection():
    """SQLiteデータベース接続を取得"""
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def get_categories():
    """カテゴリ一覧を取得"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        'SELECT * FROM categories ORDER BY name'
    )
    categories = cursor.fetchall()

    conn.close()
    return categories


# =========================
# Jinja2 フィルタ
# =========================
@app.template_filter('format_date')
def format_date(date_string):
    """日時フォーマット変換"""
    dt = datetime.strptime(date_string, '%Y-%m-%d %H:%M:%S')
    return dt.strftime('%Y年%m月%d日 %H:%M')


# =========================
# 日記一覧・検索
# =========================
@app.route('/')
def index():
    keyword = request.args.get('keyword', '')
    year_month = request.args.get('year_month', '')
    category_filter = request.args.get('category_filter', '')

    conn = get_db_connection()
    cursor = conn.cursor()

    sql = '''
        SELECT
            diaries.*,
            categories.name AS category_name
        FROM diaries
        LEFT JOIN categories
            ON diaries.category_id = categories.id
        WHERE 1 = 1
    '''
    params = []

    # キーワード検索
    if keyword:
        sql += ' AND (diaries.title LIKE ? OR diaries.content LIKE ?)'
        search_word = f'%{keyword}%'
        params.extend([search_word, search_word])

    # 年月検索
    if year_month:
        sql += ' AND diaries.created_at LIKE ?'
        params.append(f'{year_month}%')

    # カテゴリ検索
    if category_filter:
        sql += ' AND diaries.category_id = ?'
        params.append(category_filter)

    sql += ' ORDER BY diaries.created_at DESC'

    cursor.execute(sql, params)
    diaries = cursor.fetchall()
    conn.close()

    categories = get_categories()

    return render_template(
        'index.html',
        diaries=diaries,
        categories=categories,
        keyword=keyword,
        year_month=year_month,
        category_filter=category_filter
    )


# =========================
# 日記追加
# =========================
@app.route('/add', methods=['POST'])
def add_diary():
    title = request.form['title']
    content = request.form['content']
    category_id = request.form.get('category_id') or None
    created_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        '''
        INSERT INTO diaries (title, content, category_id, created_at)
        VALUES (?, ?, ?, ?)
        ''',
        (title, content, category_id, created_at)
    )

    conn.commit()
    conn.close()

    return redirect(url_for('index'))



# =========================
# 日記詳細
# =========================
@app.route('/detail/<int:diary_id>')
def detail(diary_id):
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        '''
        SELECT
            diaries.*,
            categories.name AS category_name
        FROM diaries
        LEFT JOIN categories
            ON diaries.category_id = categories.id
        WHERE diaries.id = ?
        ''',
        (diary_id,)
    )

    diary = cursor.fetchone()
    conn.close()

    return render_template('detail.html', diary=diary)


# =========================
# 日記編集
# =========================
@app.route('/edit/<int:diary_id>')
def edit(diary_id):
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        'SELECT * FROM diaries WHERE id = ?',
        (diary_id,)
    )
    diary = cursor.fetchone()
    conn.close()

    categories = get_categories()

    return render_template(
        'edit.html',
        diary=diary,
        categories=categories
    )


# =========================
# 日記更新
# =========================
@app.route('/update/<int:diary_id>', methods=['POST'])
def update(diary_id):
    title = request.form['title']
    content = request.form['content']
    category_id = request.form.get('category_id') or None

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        '''
        UPDATE diaries
        SET title = ?, content = ?, category_id = ?
        WHERE id = ?
        ''',
        (title, content, category_id, diary_id)
    )

    conn.commit()
    conn.close()

    return redirect(url_for('detail', diary_id=diary_id))


# =========================
# 日記削除
# =========================
@app.route('/delete/<int:diary_id>')
def delete(diary_id):
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        'DELETE FROM diaries WHERE id = ?',
        (diary_id,)
    )

    conn.commit()
    conn.close()

    return redirect(url_for('index'))


# =========================
# カテゴリ管理
# =========================
@app.route('/categories')
def categories():
    """カテゴリ管理ページ"""
    categories = get_categories()
    return render_template(
        'categories.html',
        categories=categories
    )


@app.route('/categories/add', methods=['POST'])
def add_category():
    """カテゴリ追加"""
    name = request.form['name']

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            'INSERT INTO categories (name) VALUES (?)',
            (name,)
        )
        conn.commit()
    except sqlite3.IntegrityError:
        # 同じ名前のカテゴリが既に存在する場合
        pass
    finally:
        conn.close()

    return redirect(url_for('categories'))

@app.route('/categories/delete/<int:category_id>')
def delete_category(category_id):
    """カテゴリ削除"""
    conn = get_db_connection()
    cursor = conn.cursor()

    # このカテゴリを使用している日記の category_id を NULL にする
    cursor.execute(
        '''
        UPDATE diaries
        SET category_id = NULL
        WHERE category_id = ?
        ''',
        (category_id,)
    )

    # カテゴリを削除
    cursor.execute(
        'DELETE FROM categories WHERE id = ?',
        (category_id,)
    )

    conn.commit()
    conn.close()

    return redirect(url_for('categories'))


# =========================
# アプリ起動
# =========================
if __name__ == '__main__':
    app.run(
        host='127.0.0.1',
        port=8888,
        debug=True
    )

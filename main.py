# -*- coding: utf-8 -*-
"""
基于Hive的热播电视剧数据分析预测系统 - Web服务主程序
模块化架构重构版本
"""

from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from sqlalchemy import text, func
import webbrowser
import threading
import pymysql as MySQLdb

# 导入模块化组件
from modules.prediction import get_predictor

app = Flask(__name__)
CORS(app, supports_credentials=True,resources=r'/*')

class Config:
    SQLALCHEMY_DATABASE_URI = 'mysql+pymysql://root:root@127.0.0.1:3306/py_tv'


app.config.from_object(Config)

# 绑定
db = SQLAlchemy(app)


class User(db.Model):
    __tablename__ = 'user'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(255), unique=True)
    password = db.Column(db.String(255))


class TV(db.Model):
    __tablename__ = 'tv'
    id = db.Column(db.String(100), primary_key=True)
    media_id = db.Column(db.BigInteger, nullable=True)
    title = db.Column(db.String(255), nullable=True)
    actor = db.Column(db.Text, nullable=True)
    tags = db.Column(db.String(500), nullable=True)
    orders = db.Column(db.BigInteger, nullable=False)
    created = db.Column(db.TIMESTAMP, server_default=func.now(), onupdate=func.now())
    updated = db.Column(db.TIMESTAMP, nullable=True)
    number = db.Column(db.String(255), nullable=True)
    rate_count = db.Column(db.Integer, default=0)
    rate_source = db.Column(db.Float, nullable=True)

@app.route('/tv', methods=['GET'])
def get_tvs():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    title = request.args.get('title', '', type=str)

    query = TV.query

    if title:
        query = query.filter(TV.title.like(f'%{title}%'))

    pagination = query.order_by(TV.orders.asc()).paginate(page=page, per_page=per_page, error_out=False)
    tvs = pagination.items

    tvs_data = [
        {
            'id': tv.id,
            'media_id': tv.media_id,
            'title': tv.title,
            'actor': tv.actor,
            'tags': tv.tags,
            'orders': tv.orders,
            'created': tv.created,
            'updated': tv.updated,
            'number': tv.number,
            'rate_count': tv.rate_count,
            'rate_source': tv.rate_source
        }
        for tv in tvs
    ]

    return jsonify({
        'tvs':tvs_data,
        'total': pagination.total,
        'pages': pagination.pages,
        'page': pagination.page,
        'per_page': pagination.per_page
    })


# 注意：convert_number函数已移至modules.prediction模块
# 如需使用，请从该模块导入


@app.route('/login', methods=['GET'])
def login():
    # 获取名为name的参数
    username = request.args.get('username')
    password = request.args.get('password')
    a = User.query.filter(User.username == username, User.password == password).first()
    if a is None:
        return '账号或密码错误'
    else:
        return 'success'


@app.route('/register', methods=['GET'])
def register():
    # 获取名为name的参数
    username = request.args.get('username')
    password1 = request.args.get('password1')
    password2 = request.args.get('password2')
    if password1 != password2:
        return '两次密码不一致'
    a = User.query.filter(User.username == username, User.password == password1).first()
    if a is None:
        user = User(username=username, password=password1)
        db.session.add(user)
        db.session.commit()
        return 'success'
    else:
        return '用户名已存在'


@app.route('/zip/yuce', methods=['GET'])
def yuce():
    """
    评分预测接口（使用模块化预测模块）
    """
    number = request.args.get('number', '0')
    rate_count = request.args.get('rate_count', '0')
    
    try:
        # 使用模块化预测器
        predictor = get_predictor()
        
        # 如果模型未训练，先训练
        if not predictor.is_trained:
            print("模型未训练，开始训练...")
            predictor.train_from_mysql(
                host="localhost",
                user="root",
                password="root",
                database="py_tv"
            )
        
        # 格式化播放量（如果不是标准格式，添加"万次播放"后缀）
        if '万次播放' not in number and '亿次播放' not in number and '次播放' not in number:
            number = number + '万次播放'
        
        # 预测
        predicted_score = predictor.predict(number, int(rate_count))
        
        # 获取模型信息
        model_info = predictor.get_model_info()
        
        return jsonify({
            'data': round(predicted_score, 2),
            'code': 0,
            'msg': 'success',
            'model_info': model_info
        })
        
    except Exception as e:
        print(f"预测错误: {e}")
        return jsonify({
            'data': 0,
            'code': 1,
            'msg': f'预测失败: {str(e)}'
        })


@app.route('/zip/tvList', methods=['GET'])
def tvList():
    query = text("SELECT id, orders, title,number FROM tv ORDER BY  orders ASC Limit 50")
    result = db.session.execute(query)
    # 获取查询结果
    rows = result.fetchall()
    data = []
    for row in rows:
        data.append({'id':row.id,'order':row.orders,'title':row.title,'number':row.number})
    return jsonify({'data':data,'code':0,'msg':'success'})

@app.route('/zip/tvTags', methods=['GET'])
def tvTags():
    query = text("SELECT tag_name, tag_number FROM tv_tags ORDER BY  tag_number DESC ")
    result = db.session.execute(query)
    # 获取查询结果
    rows = result.fetchall()
    # 存储查询结果的数组
    chartsTitle = []
    ChartsData = []
    total = 0
    maxVal = 0
    # 处理结果
    for row in rows:
        d = row.tag_number
        total = total + d
        maxVal = getMax(maxVal,d)
        chartsTitle.append(row.tag_name)
        ChartsData.append(d)

    i, j = 0, len(chartsTitle) - 1
    while i < j:
        chartsTitle[i], chartsTitle[j] = chartsTitle[j], chartsTitle[i]
        ChartsData[i], ChartsData[j] = ChartsData[j], ChartsData[i]
        i += 1
        j -= 1
    s = 0
    pipe = {}
    index = 0
    for row in rows:
        if index > 10:
            pipe["其他"] = total - s
            break
        d = row.tag_number
        pipe[row.tag_name] = d
        s += d
        index = index +1


    return jsonify({'all': total, 'max': maxVal,'pipData':pipe,'chartTitle':chartsTitle,'chartsData':ChartsData})


@app.route('/zip/tvActor', methods=['GET'])
def tvActor():
    query = text("SELECT actor, number FROM tv_actor ORDER BY  number DESC Limit 10")
    result = db.session.execute(query)
    # 获取查询结果
    rows = result.fetchall()
    # 存储查询结果的数组
    titles = []
    rate_counts = []
    # 处理结果
    for row in rows:
        title = row.actor
        rate_count = row.number
        titles.append(title)
        rate_counts.append(rate_count)
    return jsonify({'title': titles, 'number': rate_counts})

@app.route('/zip/tvArea', methods=['GET'])
def tvArea():
    query = text("SELECT area, number FROM tv_areas ORDER BY  number DESC")
    result = db.session.execute(query)
    # 获取查询结果
    rows = result.fetchall()
    # 存储查询结果的数组
    titles = []
    rate_counts = []
    # 处理结果
    for row in rows:
        title = row.area
        rate_count = row.number
        titles.append(title)
        rate_counts.append(rate_count)
    return jsonify({'title': titles, 'number': rate_counts})

@app.route('/zip/tvRate', methods=['GET'])
def tvRate():

    query = text("SELECT id, title,rate_count FROM tv ORDER BY  rate_count DESC Limit 10")
    result = db.session.execute(query)
    # 获取查询结果
    rows = result.fetchall()
    # 存储查询结果的数组
    titles = []
    rate_counts = []
    # 处理结果
    for row in rows:
        title = row.title
        rate_count = row.rate_count
        titles.append(title)
        rate_counts.append(rate_count)
    return jsonify({'title':titles,'number':rate_counts})


def getMax(a,b):
    if a>b:
        return a
    else:
        return b


def open_browser():
    webbrowser.open_new('http://127.0.0.1:5000/static/login.html')


if __name__ == '__main__':
    threading.Timer(1, open_browser).start()
    app.run()

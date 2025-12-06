# -*- coding: utf-8 -*-
from sqlalchemy import create_engine
import pandas as pd

# 数据库连接参数
username = 'root'
password = '123456'
host = 'localhost'
port = '3306'
database = 'py_tv'

# 创建数据库连接
engine = create_engine(f'mysql+pymysql://{username}:{password}@{host}:{port}/{database}')

# SQL查询语句
query = "SELECT * FROM tv"

# 读取数据
data = pd.read_sql_query(query, engine)

# 导出到CSV文件
data.to_csv('tv.csv', index=False, encoding='utf-8-sig')

print("数据已成功导出到 tv.csv 文件")

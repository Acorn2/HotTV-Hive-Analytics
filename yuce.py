import pandas as pd
import numpy as np
import mysql.connector
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error

# 连接数据库并读取数据
mydb = mysql.connector.connect(
    host="localhost",  # 替换为实际的数据库主机地址
    user="root",  # 替换为实际的数据库用户名
    password="root",  # 替换为实际的数据库密码
    database="py_tv"  # 替换为实际的数据库名称
)
query = "SELECT number, rate_count, rate_source FROM tv"
df = pd.read_sql(query, mydb)
mydb.close()

# 处理播放数量的单位转换函数
def convert_number(x):
    if '亿次播放' in x:
        num = float(x.replace('亿次播放', '')) * 100000000
    elif '万次播放' in x:
        num = float(x.replace('万次播放', '')) * 10000
    else:
        num = float(x)
    return num

# 应用函数进行数据预处理，将播放数量转换为数值
df['number'] = df['number'].apply(convert_number)

# 提取特征和目标变量,播放量，点评人数，分数
X = df[['number', 'rate_count']].values
y = df['rate_source'].values

# 划分训练集和测试集，测试集占比30%，设置随机种子保证可重复性
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.3, random_state=42)

# 创建线性回归模型对象并训练模型
model = LinearRegression()
model.fit(X_train, y_train)

# 在测试集上进行预测并计算均方误差评估模型
y_pred = model.predict(X_test)
mse = mean_squared_error(y_test, y_pred)
print(f"均方误差：{mse}")

# 模拟新数据进行预测示例
new_data = {'number': '800', 'rate_count': 120}
new_data['number'] = convert_number(new_data['number'])
new_X = np.array([[new_data['number'], new_data['rate_count']]])
print(new_X)
predicted_score = model.predict(new_X)[0]
print(f"预测的分数：{predicted_score}")

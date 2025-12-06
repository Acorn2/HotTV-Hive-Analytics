import os

import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
plt.rcParams['font.family'] = 'Microsoft YaHei'
# 假设你的CSV文件名为tv.csv，首先读取数据
df = pd.read_csv('tv.csv')

# 将number列中的追番数和追剧数统一转换为数值类型
df['number'] = df['number'].str.replace('万次播放', '').str.replace('亿次播放', '').astype(float) * 10000

# 使用pd.to_numeric转换number列，并设置errors='coerce'参数
df['number'] = pd.to_numeric(df['number'], errors='coerce')

# 填充NaN值，这里我们用0填充，也可以选择其他合适的值
df['number'].fillna(0, inplace=True)

# 将rate_count列转换为数值类型
df['rate_count'] = df['rate_count'].astype(float)

# 计算相关性矩阵
corr = df[['number', 'rate_count']].corr()

# 使用seaborn绘制热力图
plt.figure(figsize=(10, 8))
sns.heatmap(corr, annot=True, fmt=".2f", cmap='coolwarm', linewidths=.5)
plt.title('播放量和评分热力图')
save_path = 'static/img'
plt.savefig(os.path.join(save_path, 'img1.png'))
plt.show()



# 将rate_count和rate_source转换为数值类型
df['rate_count'] = pd.to_numeric(df['rate_count'], errors='coerce')
df['rate_source'] = pd.to_numeric(df['rate_source'], errors='coerce')

# 使用seaborn绘制散点图
plt.figure(figsize=(10, 6))
sns.scatterplot(x='rate_count', y='rate_source', data=df)

# 设置图表标题和坐标轴标签
plt.title('点评人数和分数散点图')
plt.xlabel('点评人数')
plt.ylabel('分数')
save_path = 'static/img'
plt.savefig(os.path.join(save_path, 'img2.png'))
# 显示图表
plt.show()

# 将rate_source列转换为数值类型
df['rate_count'] = pd.to_numeric(df['rate_count'], errors='coerce')

# 绘制小提琴图
plt.figure(figsize=(16, 6))
sns.violinplot(x="rate_source", y="rate_count", data=df, inner="quartile")

# 设置标题和标签
plt.title('分数和点评人数小提琴图')
plt.xlabel('分数')
plt.ylabel('点评人数')
save_path = 'static/img'
plt.savefig(os.path.join(save_path, 'img3.png'))
# 显示图表
plt.show()
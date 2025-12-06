# 基于Hive的热播电视剧数据分析预测系统

## 📋 项目简介

本项目是一个完整的数据分析预测系统，从数据采集、清洗、存储到可视化和预测，实现了完整的数据科学工作流程。

**系统名称**: 基于Hive的热播电视剧数据分析预测系统设计与实现

## 🏗️ 系统架构

系统采用模块化架构，包含5个核心功能模块：

1. **爬虫模块** (`modules/crawler.py`) - 从哔哩哔哩API爬取数据
2. **数据清洗过滤模块** (`modules/data_cleaning.py`) - 数据预处理和清洗
3. **数据存储模块** (`modules/data_storage.py`) - 数据持久化（支持MySQL/Hive切换）
4. **可视化模块** (`modules/visualization.py`) - 生成数据分析图表
5. **评分预测模块** (`modules/prediction.py`) - 基于机器学习的评分预测

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置数据库

编辑 `main.py` 和 `modules/data_storage.py` 中的数据库连接配置：

```python
# MySQL配置
host = "127.0.0.1"
user = "root"
password = "root"
database = "py_tv"
```

### 3. 初始化数据库

执行 `docs/数据库/表设计.sql` 创建数据表。

### 4. 运行爬虫（可选）

```bash
# 使用新的模块化爬虫
python -c "from modules.crawler import crawl_data; crawl_data(1, 10, 30)"

# 或使用旧版爬虫（保持兼容）
python spirder.py
```

### 5. 启动Web服务

```bash
python main.py
```

访问 `http://127.0.0.1:5000/static/login.html`

## 📁 项目结构

```
HotTV-Hive-Analytics/
├── modules/              # 模块化组件
│   ├── crawler.py       # 爬虫模块
│   ├── data_cleaning.py # 数据清洗模块
│   ├── data_storage.py  # 数据存储模块
│   ├── visualization.py # 可视化模块
│   └── prediction.py    # 预测模块
├── models/              # 模型文件目录
├── static/              # 静态资源
├── docs/                 # 文档目录
├── main.py              # Web服务主程序
└── requirements.txt     # 依赖包
```

## 🔧 模块使用示例

### 爬虫模块

```python
from modules.crawler import BilibiliCrawler

crawler = BilibiliCrawler()
stats = crawler.crawl_batch(1, 10, 30)  # 爬取前10页
crawler.close()
```

### 数据清洗模块

```python
from modules.data_cleaning import DataCleaning

cleaner = DataCleaning()
cleaned_data = cleaner.clean_tv_data(raw_data)
```

### 存储模块

```python
from modules.data_storage import get_storage

# MySQL存储
storage = get_storage("mysql", host="127.0.0.1", user="root", 
                     password="root", database="py_tv")
storage.insert_tv(data_list)
storage.close()
```

### 预测模块

```python
from modules.prediction import get_predictor

predictor = get_predictor()
if not predictor.is_trained:
    predictor.train_from_mysql()
    
score = predictor.predict("800万次播放", 120)
print(f"预测评分: {score}")
```

### 可视化模块

```python
from modules.visualization import DataVisualization

viz = DataVisualization()
results = viz.generate_all()
```

## 🔄 迁移到Hive

系统已实现存储抽象接口，可以无缝切换到Hive：

1. 安装Hive环境（参考 `docs/Mac安装Hive指南.md`）
2. 实现 `HiveStorage` 类（在 `modules/data_storage.py` 中）
3. 切换存储类型：

```python
storage = get_storage("hive", host="localhost", port=10000, ...)
```

详细说明请参考 `docs/系统架构设计.md`

## 📚 文档

- [系统架构设计](docs/系统架构设计.md) - 详细的系统架构说明
- [项目分析报告](docs/项目分析报告.md) - 项目功能分析
- [Mac安装Hive指南](docs/Mac安装Hive指南.md) - Hive安装教程
- [数据库表设计](docs/数据库/表设计.sql) - 数据库表结构

## ⚙️ 配置说明

### 数据库配置

在以下文件中配置数据库连接：
- `main.py` - Flask应用配置
- `modules/data_storage.py` - 存储模块配置
- `modules/prediction.py` - 预测模块配置

### 模型配置

预测模型自动保存在 `models/rating_model.pkl`，首次预测时会自动训练。

## 🐛 常见问题

### 1. 模块导入错误

确保在项目根目录运行，或添加项目路径到 `PYTHONPATH`：

```bash
export PYTHONPATH="${PYTHONPATH}:/path/to/HotTV-Hive-Analytics"
```

### 2. 数据库连接失败

检查MySQL服务是否启动，以及连接参数是否正确。

### 3. 模型训练失败

确保数据库中有足够的训练数据（至少需要几十条有效记录）。

## 📝 更新日志

### v1.0.0 (2025-01)
- ✅ 完成模块化架构重构
- ✅ 实现5个核心功能模块
- ✅ 支持MySQL/Hive存储切换
- ✅ 优化预测模块，支持模型缓存
- ✅ 完善文档和示例代码

## 📄 许可证

本项目仅供学习和研究使用。

## 👥 贡献

欢迎提交Issue和Pull Request！

---

**注意**: 本项目当前使用MySQL作为数据存储，但架构已支持切换到Hive。详细迁移步骤请参考文档。


# 模型训练与Hive关系说明

## 🔍 核心概念澄清

### ❌ 常见误解

1. **误解1**: 训练模型必须要用到Hive
   - **事实**: ❌ 错误！训练模型**不需要**Hive，可以从MySQL或Hive加载数据

2. **误解2**: Hive是用来保存训练好的模型的
   - **事实**: ❌ 错误！Hive是**数据仓库**，用来存储**原始数据**，不是存储模型的

3. **误解3**: 每次预测都要先训练模型
   - **事实**: ❌ 错误！模型已经实现了**缓存机制**，训练一次后保存，后续直接加载使用

---

## ✅ 正确的理解

### 1. 数据源 vs 模型存储

```
┌─────────────────────────────────────────────────────────┐
│                    数据源（训练数据）                      │
├─────────────────────────────────────────────────────────┤
│  MySQL (当前)         或          Hive (未来迁移)        │
│  └─ tv表数据                    └─ tv表数据              │
│  └─ 存储原始数据                  └─ 存储原始数据         │
└─────────────────────────────────────────────────────────┘
                        │
                        ▼
              ┌─────────────────┐
              │   训练模型       │
              │  (LinearRegression)│
              └─────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────┐
│                  模型存储（训练结果）                      │
├─────────────────────────────────────────────────────────┤
│  本地文件系统: models/rating_model.pkl                  │
│  └─ 使用pickle保存训练好的模型                          │
│  └─ 不依赖MySQL或Hive                                   │
└─────────────────────────────────────────────────────────┘
```

### 2. Hive的真正作用

**Hive是数据仓库，用于存储和管理原始数据（tv表），不是用来存储模型的！**

| 组件 | 作用 | 存储内容 |
|------|------|---------|
| **MySQL/Hive** | 数据源 | 存储原始数据（tv表的number, rate_count, rate_source） |
| **本地文件系统** | 模型存储 | 存储训练好的模型（rating_model.pkl） |

---

## 📊 完整工作流程

### 阶段1: 数据采集和存储

```
爬虫 → 数据清洗 → 存储到MySQL（当前）或Hive（未来）
```

**说明**: 
- 当前：数据存储在MySQL的`tv`表中
- 未来：可以迁移到Hive的`tv`表中
- **Hive的作用**: 替代MySQL作为数据存储，提供更好的大数据处理能力

### 阶段2: 模型训练（只需一次）

```python
# 方式1: 从MySQL加载数据训练（当前使用）
predictor.train_from_mysql(
    host="localhost",
    user="root",
    password="root",
    database="py_tv"
)
# → 从MySQL的tv表读取数据
# → 训练模型
# → 保存到本地: models/rating_model.pkl

# 方式2: 从Hive加载数据训练（未来使用）
predictor.train_from_hive(
    host="localhost",
    port=10000,
    database="default"
)
# → 从Hive的tv表读取数据
# → 训练模型
# → 保存到本地: models/rating_model.pkl（同样的位置！）
```

**关键点**:
- ✅ 训练数据来源：MySQL或Hive（二选一）
- ✅ 模型保存位置：**本地文件系统**（不依赖数据库）
- ✅ 训练只需**一次**，模型会保存到本地

### 阶段3: 模型预测（可重复使用）

```python
# 获取预测器（自动加载已保存的模型）
predictor = get_predictor()

# 如果模型文件存在，直接加载，不需要重新训练
if predictor.is_trained:
    # 模型已加载，直接预测
    score = predictor.predict("800万次播放", 120)
else:
    # 模型不存在，才需要训练
    predictor.train_from_mysql(...)
    score = predictor.predict("800万次播放", 120)
```

**关键点**:
- ✅ 模型已缓存：训练一次后，后续预测**不需要重新训练**
- ✅ 自动加载：`get_predictor()`会自动尝试加载已保存的模型
- ✅ 预测时**不需要**连接数据库（MySQL或Hive）

---

## 🔄 MySQL vs Hive 对比

### 当前使用（MySQL）

```python
# 1. 数据存储：MySQL的tv表
# 2. 训练数据来源：从MySQL读取
predictor.train_from_mysql(host="localhost", database="py_tv")
# 3. 模型保存：本地文件 models/rating_model.pkl
# 4. 预测：直接使用本地模型，不需要MySQL
score = predictor.predict("800万次播放", 120)
```

### 迁移到Hive后

```python
# 1. 数据存储：Hive的tv表（替代MySQL）
# 2. 训练数据来源：从Hive读取
predictor.train_from_hive(host="localhost", port=10000, database="default")
# 3. 模型保存：本地文件 models/rating_model.pkl（**完全相同**）
# 4. 预测：直接使用本地模型，不需要Hive
score = predictor.predict("800万次播放", 120)
```

**重要**: 无论数据源是MySQL还是Hive，**模型都保存在同一个地方**（本地文件）！

---

## 💡 模型缓存机制详解

### 代码实现

```python
def get_predictor(model_path: str = "models/rating_model.pkl") -> RatingPredictor:
    """获取预测器实例（工厂方法）"""
    predictor = RatingPredictor(model_path)
    # ⭐ 关键：自动尝试加载已存在的模型
    predictor.load_model()  # 如果文件存在，直接加载，不需要训练
    return predictor

def predict(self, number: str, rate_count: int) -> float:
    """预测评分"""
    if not self.is_trained:
        # ⭐ 关键：如果模型未训练，尝试加载已保存的模型
        if not self.load_model():
            # 只有模型文件不存在时，才需要训练
            raise ValueError("模型未训练，请先调用train()方法")
    
    # 直接使用已加载的模型进行预测
    predicted_score = self.model.predict(X)[0]
    return predicted_score
```

### 使用场景

#### 场景1: 首次使用（模型不存在）

```python
predictor = get_predictor()  # 尝试加载，但文件不存在
if not predictor.is_trained:
    # 需要训练（从MySQL或Hive加载数据）
    predictor.train_from_mysql(...)
    # 训练后自动保存到 models/rating_model.pkl

# 现在可以预测了
score = predictor.predict("800万次播放", 120)
```

#### 场景2: 后续使用（模型已存在）

```python
predictor = get_predictor()  # ⭐ 自动加载 models/rating_model.pkl
# predictor.is_trained = True（模型已加载）

# 直接预测，不需要训练，不需要连接数据库
score = predictor.predict("800万次播放", 120)
```

---

## 🎯 总结

### 三个关键点

1. **训练模型不需要Hive**
   - ✅ 可以从MySQL训练（当前）
   - ✅ 可以从Hive训练（未来，可选）
   - ✅ 训练数据来源是MySQL或Hive，但训练本身不依赖Hive

2. **Hive不是用来保存模型的**
   - ✅ Hive是数据仓库，存储**原始数据**（tv表）
   - ✅ 模型保存在**本地文件系统**（models/rating_model.pkl）
   - ✅ 使用pickle序列化保存，不依赖任何数据库

3. **模型已实现缓存，不需要每次训练**
   - ✅ 训练一次后，模型保存到本地文件
   - ✅ 后续预测时自动加载，**不需要重新训练**
   - ✅ 预测时**不需要**连接MySQL或Hive

### 数据流图

```
┌─────────────┐
│  爬虫数据    │
└──────┬──────┘
       │
       ▼
┌─────────────┐      ┌─────────────┐
│   MySQL     │ 或   │    Hive     │
│  (tv表)     │      │   (tv表)    │
└──────┬──────┘      └──────┬──────┘
       │                    │
       └────────┬───────────┘
                │
                ▼
        ┌───────────────┐
        │  训练模型      │
        │ (只需一次)     │
        └───────┬───────┘
                │
                ▼
        ┌───────────────┐
        │ 保存到本地文件 │
        │rating_model.pkl│
        └───────┬───────┘
                │
                ▼
        ┌───────────────┐
        │   预测使用     │
        │ (可重复使用)   │
        │ (不需要数据库) │
        └───────────────┘
```

---

## 📝 实际使用示例

### 示例1: 使用MySQL训练（当前）

```python
from modules.prediction import get_predictor

# 获取预测器
predictor = get_predictor()

# 首次使用：训练模型（从MySQL加载数据）
if not predictor.is_trained:
    print("首次使用，开始训练...")
    metrics = predictor.train_from_mysql(
        host="localhost",
        user="root",
        password="root",
        database="py_tv"
    )
    print(f"训练完成，模型已保存: {metrics}")

# 预测（不需要MySQL连接）
score = predictor.predict("800万次播放", 120)
print(f"预测评分: {score:.2f}分")
```

### 示例2: 迁移到Hive后

```python
from modules.prediction import get_predictor

# 获取预测器
predictor = get_predictor()

# 首次使用：训练模型（从Hive加载数据）
if not predictor.is_trained:
    print("首次使用，开始训练...")
    metrics = predictor.train_from_hive(
        host="localhost",
        port=10000,
        database="default"
    )
    print(f"训练完成，模型已保存: {metrics}")

# 预测（不需要Hive连接）
score = predictor.predict("800万次播放", 120)
print(f"预测评分: {score:.2f}分")
```

**注意**: 除了训练时的数据源不同（MySQL vs Hive），其他完全一样！

---

## ❓ 常见问题

### Q1: 为什么需要Hive？

**A**: Hive不是必须的！当前使用MySQL完全可以。Hive的优势是：
- 更好的大数据处理能力
- 支持分布式存储（HDFS）
- 符合设计文档要求

### Q2: 模型保存在哪里？

**A**: 保存在本地文件系统：`models/rating_model.pkl`
- 不依赖MySQL
- 不依赖Hive
- 使用Python的pickle模块序列化

### Q3: 每次预测都要训练吗？

**A**: 不需要！模型训练一次后保存，后续直接加载使用。

### Q4: 数据更新后怎么办？

**A**: 如果数据有更新，可以重新训练：
```python
# 删除旧模型（可选）
import os
os.remove("models/rating_model.pkl")

# 重新训练
predictor.train_from_mysql(...)
```

---

**文档创建日期**: 2025年1月  
**版本**: 1.0.0


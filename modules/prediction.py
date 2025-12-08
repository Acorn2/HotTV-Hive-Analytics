# -*- coding: utf-8 -*-
"""
播放量预测模块
功能：基于演员和标签预测电视剧播放量

重要说明：
1. 训练数据来源：可以从MySQL或Hive加载数据（二选一）
2. 模型存储位置：本地文件系统（models/playcount_model.pkl），不依赖数据库
3. 模型缓存机制：训练一次后保存，后续预测直接加载，不需要重新训练
4. Hive的作用：作为数据仓库存储原始数据，不是用来存储模型的
5. 位置权重机制：默认启用，排在前面的演员/标签权重更高（主演权重1.0，依次递减）

使用流程：
- 首次使用：train_from_mysql() 或 train_from_hive() → 训练并保存模型
- 后续使用：get_predictor() → 自动加载已保存的模型 → 直接预测

特征编码说明：
- actor字段：按演员权重从高到低排序，第一个是主演
- tags字段：按标签重要性从高到低排序，第一个是最重要的标签
- 位置权重：第1个演员/标签权重1.0，第2个1.0-decay，第3个1.0-2*decay...（最小权重0.1）
"""

import pickle
import os
import numpy as np
import pandas as pd
from typing import Dict, Any, Optional, Tuple, List
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, r2_score, mean_absolute_error
from sklearn.preprocessing import StandardScaler
from collections import Counter
import mysql.connector
import warnings
warnings.filterwarnings('ignore')


class PlayCountPredictor:
    """播放量预测器"""
    
    def __init__(self, model_path: str = "models/playcount_model.pkl", 
                 use_position_weight: bool = True,
                 actor_weight_decay: float = 0.2,
                 tag_weight_decay: float = 0.2):
        """
        初始化预测器
        
        Args:
            model_path: 模型保存路径
            use_position_weight: 是否使用位置权重（排在前面的演员/标签权重更高）
            actor_weight_decay: 演员权重衰减率（每个位置递减的权重值，如0.2表示第1个1.0，第2个0.8，第3个0.6...）
            tag_weight_decay: 标签权重衰减率
        """
        self.model_path = model_path
        self.model = None
        self.actor_vocab = None       # 演员词汇表
        self.tag_vocab = None         # 标签词汇表
        self.is_trained = False
        self.use_log_transform = True  # 是否使用对数变换
        self.scaler = None            # 特征标准化器（可选）
        self.model_type = 'random_forest'  # 模型类型：'linear', 'ridge', 'random_forest', 'gradient_boosting'
        self.use_position_weight = use_position_weight  # 是否使用位置权重
        self.actor_weight_decay = actor_weight_decay    # 演员权重衰减率
        self.tag_weight_decay = tag_weight_decay         # 标签权重衰减率
        
        # 确保模型目录存在
        os.makedirs(os.path.dirname(model_path) if os.path.dirname(model_path) else '.', exist_ok=True)
    
    def convert_number(self, x: str) -> float:
        """
        处理播放数量的单位转换
        
        Args:
            x: 播放量字符串（如"800万次播放"）
            
        Returns:
            转换后的数值
        """
        if isinstance(x, (int, float)):
            return float(x)
        
        if not isinstance(x, str):
            return 0.0
        
        if '亿次播放' in x:
            num = float(x.replace('亿次播放', '')) * 100000000
        elif '万次播放' in x:
            num = float(x.replace('万次播放', '')) * 10000
        elif '次播放' in x:
            num = float(x.replace('次播放', ''))
        else:
            try:
                num = float(x)
            except:
                num = 0.0
        
        return num
    
    def parse_actors(self, actor_str: str) -> List[str]:
        """
        解析演员字符串，返回演员列表（保持原有顺序，第一个是主演）
        
        Args:
            actor_str: 演员字符串（换行分隔，按权重从高到低排序）
            
        Returns:
            演员列表（保持原有顺序，第一个是主演）
        """
        if not actor_str or pd.isna(actor_str):
            return []
        
        actors = [a.strip() for a in str(actor_str).split('\n') if a.strip()]
        # 保持原有顺序，第一个演员是主演，权重最高
        return actors
    
    def parse_tags(self, tag_str: str) -> List[str]:
        """
        解析标签字符串，返回标签列表（保持原有顺序，第一个是最重要的标签）
        
        Args:
            tag_str: 标签字符串（支持逗号、空格、换行分隔，按重要性从高到低排序）
            
        Returns:
            标签列表（保持原有顺序，第一个是最重要的标签）
        """
        if not tag_str or pd.isna(tag_str):
            return []
        
        # 支持多种分隔符：逗号、空格、换行
        tags = []
        for separator in [', ', ',', '\n', ' ']:
            if separator in str(tag_str):
                tags = [t.strip() for t in str(tag_str).split(separator) if t.strip()]
                break
        
        if not tags:
            # 如果没有分隔符，直接返回原字符串
            tags = [str(tag_str).strip()]
        
        # 保持原有顺序，第一个标签最重要，权重最高
        return tags
    
    def build_feature_vocabularies(self, actors_list: List[List[str]], 
                                   tags_list: List[List[str]], 
                                   min_freq: int = 2) -> Tuple[Dict[str, int], Dict[str, int]]:
        """
        构建特征词汇表（只保留出现频率>=min_freq的演员和标签）
        
        Args:
            actors_list: 所有电视剧的演员列表
            tags_list: 所有电视剧的标签列表
            min_freq: 最小出现频率
            
        Returns:
            (演员词汇表, 标签词汇表)
        """
        # 统计演员频率
        actor_counter = Counter()
        for actors in actors_list:
            actor_counter.update(actors)
        
        # 统计标签频率
        tag_counter = Counter()
        for tags in tags_list:
            tag_counter.update(tags)
        
        # 先过滤，再分配连续索引
        # 只保留出现频率>=min_freq的演员和标签
        filtered_actors = [(actor, count) for actor, count in actor_counter.items() if count >= min_freq]
        filtered_tags = [(tag, count) for tag, count in tag_counter.items() if count >= min_freq]
        
        # 使用连续索引构建词汇表
        actor_vocab = {actor: idx for idx, (actor, count) in enumerate(filtered_actors)}
        tag_vocab = {tag: idx for idx, (tag, count) in enumerate(filtered_tags)}
        
        print(f"构建特征词汇表：演员 {len(actor_vocab)} 个（最小频率={min_freq}），标签 {len(tag_vocab)} 个（最小频率={min_freq}）")
        
        return actor_vocab, tag_vocab
    
    def encode_features(self, actors: List[str], tags: List[str], include_counts: bool = True) -> np.ndarray:
        """
        将演员和标签编码为特征向量
        
        根据演员和标签的位置（权重）进行编码：
        - 如果启用位置权重：排在前面的演员/标签权重更高
        - 如果未启用位置权重：使用简单的独热编码
        
        Args:
            actors: 演员列表（按权重从高到低排序，第一个是主演）
            tags: 标签列表（按权重从高到低排序，第一个是最重要的标签）
            include_counts: 是否包含数量特征（演员数量、标签数量）
            
        Returns:
            特征向量（加权特征 + 可选的数量特征）
        """
        if self.actor_vocab is None or self.tag_vocab is None:
            raise ValueError("特征词汇表未初始化，请先训练模型")
        
        # 构建特征向量：演员特征 + 标签特征 + 数量特征
        base_feature_size = len(self.actor_vocab) + len(self.tag_vocab)
        feature_size = base_feature_size + (2 if include_counts else 0)
        features = np.zeros(feature_size, dtype=np.float32)
        
        # 编码演员特征（支持位置权重）
        actor_count = 0
        for position, actor in enumerate(actors):
            if actor in self.actor_vocab:
                idx = self.actor_vocab[actor]
                if self.use_position_weight:
                    # 使用位置权重：第1个演员权重1.0，第2个1.0-decay，第3个1.0-2*decay...
                    # 权重最小为0.1，确保不会完全忽略
                    weight = max(1.0 - position * self.actor_weight_decay, 0.1)
                    features[idx] = max(features[idx], weight)  # 取最大值，避免重复演员覆盖
                else:
                    # 简单独热编码
                    features[idx] = 1.0
                actor_count += 1
        
        # 编码标签特征（支持位置权重）
        tag_count = 0
        tag_start_idx = len(self.actor_vocab)
        for position, tag in enumerate(tags):
            if tag in self.tag_vocab:
                idx = tag_start_idx + self.tag_vocab[tag]
                if self.use_position_weight:
                    # 使用位置权重：第1个标签权重1.0，第2个1.0-decay，第3个1.0-2*decay...
                    # 权重最小为0.1，确保不会完全忽略
                    weight = max(1.0 - position * self.tag_weight_decay, 0.1)
                    features[idx] = max(features[idx], weight)  # 取最大值，避免重复标签覆盖
                else:
                    # 简单独热编码
                    features[idx] = 1.0
                tag_count += 1
        
        # 添加数量特征（归一化）
        if include_counts:
            # 演员数量和标签数量（归一化到0-1范围）
            max_actors = 10  # 假设最多10个演员
            max_tags = 5     # 假设最多5个标签
            features[base_feature_size] = min(actor_count / max_actors, 1.0)
            features[base_feature_size + 1] = min(tag_count / max_tags, 1.0)
        
        return features
    
    def load_data_from_mysql(self, host: str = "localhost", user: str = "root", 
                            password: str = "root", database: str = "py_tv") -> pd.DataFrame:
        """
        从MySQL加载训练数据
        
        Args:
            host: 数据库主机
            user: 用户名
            password: 密码
            database: 数据库名
            
        Returns:
            包含训练数据的DataFrame
        """
        try:
            mydb = mysql.connector.connect(
                host=host,
                user=user,
                password=password,
                database=database
            )
            query = """
                SELECT actor, tags, number 
                FROM tv 
                WHERE actor IS NOT NULL AND tags IS NOT NULL AND number IS NOT NULL
                AND actor != '' AND tags != '' AND number != ''
            """
            df = pd.read_sql(query, mydb)
            mydb.close()
            
            if not df.empty:
                print(f"从MySQL加载了 {len(df)} 条数据")
            else:
                print("警告: MySQL查询返回空结果，请检查数据")
            
            return df
        except mysql.connector.Error as e:
            print(f"MySQL连接错误: {e}")
            print(f"请检查数据库配置: host={host}, user={user}, database={database}")
            return pd.DataFrame()
        except Exception as e:
            print(f"从MySQL加载数据错误: {e}")
            return pd.DataFrame()
    
    def load_data_from_hive(self, host: str = "localhost", port: int = 10000,
                           database: str = "default", username: str = "hive",
                           query: Optional[str] = None) -> pd.DataFrame:
        """
        从Hive加载训练数据
        
        Args:
            host: HiveServer2主机
            port: HiveServer2端口（默认10000）
            database: 数据库名
            username: 用户名
            query: 自定义SQL查询（如果为None，使用默认查询）
            
        Returns:
            包含训练数据的DataFrame
        """
        try:
            from pyhive import hive
        except ImportError:
            raise ImportError(
                "请安装pyhive库以支持Hive: pip install pyhive\n"
                "如果使用MySQL，请使用 load_data_from_mysql() 方法"
            )
        
        try:
            conn = hive.Connection(
                host=host,
                port=port,
                database=database,
                username=username
            )
            
            # 默认查询语句
            if query is None:
                query = """
                    SELECT actor, tags, number 
                    FROM tv 
                    WHERE actor IS NOT NULL AND tags IS NOT NULL AND number IS NOT NULL
                    AND actor != '' AND tags != '' AND number != ''
                """
            
            df = pd.read_sql(query, conn)
            conn.close()
            
            print(f"从Hive加载了 {len(df)} 条数据")
            return df
            
        except Exception as e:
            print(f"从Hive加载数据错误: {e}")
            print("提示: 请确保HiveServer2已启动，并且可以访问")
            return pd.DataFrame()
    
    def preprocess_data(self, df: pd.DataFrame, min_freq: int = 2) -> Tuple[np.ndarray, np.ndarray]:
        """
        数据预处理
        
        Args:
            df: 原始数据DataFrame
            min_freq: 特征最小出现频率
            
        Returns:
            (特征矩阵X, 目标向量y)
        """
        # 解析演员和标签
        actors_list = df['actor'].apply(self.parse_actors).tolist()
        tags_list = df['tags'].apply(self.parse_tags).tolist()
        
        # 转换播放量
        df['number_value'] = df['number'].apply(self.convert_number)
        
        # 过滤无效数据
        valid_mask = (df['number_value'] > 0) & df['actor'].notna() & df['tags'].notna()
        df_valid = df[valid_mask].copy()
        actors_list = [actors_list[i] for i in range(len(actors_list)) if valid_mask.iloc[i]]
        tags_list = [tags_list[i] for i in range(len(tags_list)) if valid_mask.iloc[i]]
        
        if len(df_valid) == 0:
            return np.array([]), np.array([])
        
        # 构建特征词汇表
        self.actor_vocab, self.tag_vocab = self.build_feature_vocabularies(
            actors_list, tags_list, min_freq=min_freq
        )
        
        if len(self.actor_vocab) == 0 and len(self.tag_vocab) == 0:
            print("警告: 没有找到足够频率的演员或标签特征")
            return np.array([]), np.array([])
        
        # 编码特征
        X_list = []
        for actors, tags in zip(actors_list, tags_list):
            features = self.encode_features(actors, tags, include_counts=True)
            X_list.append(features)
        
        X = np.array(X_list)
        y = df_valid['number_value'].values
        
        # 对播放量进行对数变换（因为播放量分布通常是指数型的）
        if self.use_log_transform:
            # 使用 log1p 避免 log(0) 的问题，log1p(x) = log(1+x)
            y = np.log1p(y)
            print(f"已对播放量进行对数变换 (log1p)")
        
        # 打印数据统计信息
        print(f"播放量统计: 最小值={np.min(y):.2f}, 最大值={np.max(y):.2f}, 平均值={np.mean(y):.2f}, 中位数={np.median(y):.2f}")
        
        return X, y
    
    def train(self, X: np.ndarray, y: np.ndarray, test_size: float = 0.3, 
              random_state: int = 42, save_model: bool = True,
              model_type: str = 'random_forest') -> Dict[str, float]:
        """
        训练模型
        
        Args:
            X: 特征矩阵
            y: 目标向量（可能已经过对数变换）
            test_size: 测试集比例
            random_state: 随机种子
            save_model: 是否保存模型
            model_type: 模型类型 ('linear', 'ridge', 'random_forest', 'gradient_boosting')
            
        Returns:
            评估指标字典
        """
        if len(X) == 0 or len(y) == 0:
            raise ValueError("训练数据为空")
        
        self.model_type = model_type
        
        # 划分训练集和测试集
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=random_state
        )
        
        # 根据模型类型创建模型
        if model_type == 'linear':
            self.model = LinearRegression()
        elif model_type == 'ridge':
            self.model = Ridge(alpha=1.0)  # L2正则化
        elif model_type == 'random_forest':
            # 随机森林：适合处理稀疏特征和非线性关系
            self.model = RandomForestRegressor(
                n_estimators=100,
                max_depth=10,
                min_samples_split=5,
                min_samples_leaf=2,
                random_state=random_state,
                n_jobs=-1
            )
        elif model_type == 'gradient_boosting':
            # 梯度提升：更强的预测能力
            self.model = GradientBoostingRegressor(
                n_estimators=100,
                max_depth=5,
                learning_rate=0.1,
                random_state=random_state
            )
        else:
            raise ValueError(f"不支持的模型类型: {model_type}")
        
        print(f"使用模型类型: {model_type}")
        
        # 训练模型
        self.model.fit(X_train, y_train)
        
        # 评估模型（在对数空间）
        y_pred_log = self.model.predict(X_test)
        
        # 如果使用了对数变换，需要转换回原始空间进行评估
        if self.use_log_transform:
            y_test_original = np.expm1(y_test)  # expm1(x) = exp(x) - 1，是log1p的逆变换
            y_pred_original = np.expm1(y_pred_log)
        else:
            y_test_original = y_test
            y_pred_original = y_pred_log
        
        # 计算评估指标（在原始空间）
        mse = mean_squared_error(y_test_original, y_pred_original)
        mae = mean_absolute_error(y_test_original, y_pred_original)
        rmse = np.sqrt(mse)
        r2 = r2_score(y_test_original, y_pred_original)
        
        # 计算相对误差（MAPE - Mean Absolute Percentage Error）
        # 避免除零
        mask = y_test_original > 0
        if mask.sum() > 0:
            mape = np.mean(np.abs((y_test_original[mask] - y_pred_original[mask]) / y_test_original[mask])) * 100
        else:
            mape = 0.0
        
        # 计算中位数相对误差（更稳健）
        if mask.sum() > 0:
            median_ape = np.median(np.abs((y_test_original[mask] - y_pred_original[mask]) / y_test_original[mask])) * 100
        else:
            median_ape = 0.0
        
        self.is_trained = True
        
        # 保存模型
        if save_model:
            self.save_model()
        
        metrics = {
            'mse': float(mse),
            'mae': float(mae),
            'rmse': float(rmse),
            'r2_score': float(r2),
            'mape': float(mape),
            'median_ape': float(median_ape),
            'train_size': len(X_train),
            'test_size': len(X_test),
            'feature_dim': X.shape[1],
            'actor_feature_count': len(self.actor_vocab),
            'tag_feature_count': len(self.tag_vocab),
            'model_type': model_type,
            'use_log_transform': self.use_log_transform
        }
        
        print(f"模型训练完成 - RMSE: {rmse:.2f}, MAE: {mae:.2f}, R²: {r2:.4f}, MAPE: {mape:.2f}%, 中位数相对误差: {median_ape:.2f}%")
        print(f"测试集播放量范围: {y_test_original.min():.0f} - {y_test_original.max():.0f}")
        print(f"预测播放量范围: {y_pred_original.min():.0f} - {y_pred_original.max():.0f}")
        
        return metrics
    
    def train_from_mysql(self, host: str = "localhost", user: str = "root", 
                        password: str = "root", database: str = "py_tv",
                        test_size: float = 0.3, random_state: int = 42,
                        min_freq: int = 2, model_type: str = 'random_forest') -> Dict[str, float]:
        """
        从MySQL数据训练模型
        
        Args:
            host: 数据库主机
            user: 用户名
            password: 密码
            database: 数据库名
            test_size: 测试集比例
            random_state: 随机种子
            min_freq: 特征最小出现频率
            model_type: 模型类型 ('linear', 'ridge', 'random_forest', 'gradient_boosting')
            
        Returns:
            评估指标字典
        """
        print(f"正在从MySQL数据库 {database} 加载训练数据...")
        df = self.load_data_from_mysql(host, user, password, database)
        
        if df.empty:
            raise ValueError(
                f"无法从数据库加载数据。请检查：\n"
                f"1. 数据库连接是否正确（host={host}, database={database}）\n"
                f"2. tv表中是否有数据\n"
                f"3. 是否有有效的演员和标签数据（actor IS NOT NULL AND tags IS NOT NULL）"
            )
        
        print(f"成功加载 {len(df)} 条原始数据")
        X, y = self.preprocess_data(df, min_freq=min_freq)
        print(f"预处理后得到 {len(X)} 条有效训练数据")
        
        if len(X) < 10:
            raise ValueError(
                f"有效训练数据太少（{len(X)}条），至少需要10条数据才能训练模型。\n"
                f"请先运行爬虫采集更多数据。"
            )
        
        return self.train(X, y, test_size, random_state, model_type=model_type)
    
    def train_from_hive(self, host: str = "localhost", port: int = 10000,
                       database: str = "default", username: str = "hive",
                       test_size: float = 0.3, random_state: int = 42,
                       min_freq: int = 2, query: Optional[str] = None,
                       model_type: str = 'random_forest') -> Dict[str, float]:
        """
        从Hive数据训练模型
        
        Args:
            host: HiveServer2主机
            port: HiveServer2端口
            database: 数据库名
            username: 用户名
            test_size: 测试集比例
            random_state: 随机种子
            min_freq: 特征最小出现频率
            query: 自定义SQL查询（如果为None，使用默认查询）
            
        Returns:
            评估指标字典
        """
        print(f"正在从Hive数据库 {database} 加载训练数据...")
        df = self.load_data_from_hive(host, port, database, username, query)
        
        if df.empty:
            raise ValueError(
                f"无法从Hive加载数据。请检查：\n"
                f"1. HiveServer2是否已启动（host={host}, port={port}）\n"
                f"2. Hive表中是否有数据\n"
                f"3. 是否有有效的演员和标签数据"
            )
        
        print(f"成功加载 {len(df)} 条原始数据")
        X, y = self.preprocess_data(df, min_freq=min_freq)
        print(f"预处理后得到 {len(X)} 条有效训练数据")
        
        if len(X) < 10:
            raise ValueError(
                f"有效训练数据太少（{len(X)}条），至少需要10条数据才能训练模型。"
            )
        
        return self.train(X, y, test_size, random_state, model_type=model_type)
    
    def predict(self, actors: List[str], tags: List[str]) -> float:
        """
        预测播放量
        
        Args:
            actors: 演员列表
            tags: 标签列表
            
        Returns:
            预测的播放量（原始空间，未对数变换）
        """
        if not self.is_trained:
            # 尝试加载已保存的模型
            if not self.load_model():
                raise ValueError("模型未训练，请先调用train()方法")
        
        # 编码特征
        features = self.encode_features(actors, tags, include_counts=True)
        
        # 预测（在对数空间）
        predicted_log = self.model.predict(features.reshape(1, -1))[0]
        
        # 如果使用了对数变换，转换回原始空间
        if self.use_log_transform:
            predicted_count = np.expm1(predicted_log)  # expm1(x) = exp(x) - 1
        else:
            predicted_count = predicted_log
        
        # 确保播放量为非负
        predicted_count = max(0.0, predicted_count)
        
        # 合理性检查：限制预测范围
        # 根据实际数据，播放量通常在 100万 到 10亿 之间
        min_reasonable = 1000000  # 100万
        max_reasonable = 2000000000  # 20亿（留一些余量）
        
        if predicted_count < min_reasonable:
            predicted_count = min_reasonable
        elif predicted_count > max_reasonable:
            predicted_count = max_reasonable
        
        return float(predicted_count)
    
    def save_model(self):
        """保存模型到文件"""
        if self.model is None:
            return
        
        try:
            model_data = {
                'model': self.model,
                'actor_vocab': self.actor_vocab,
                'tag_vocab': self.tag_vocab,
                'use_log_transform': self.use_log_transform,
                'model_type': self.model_type,
                'use_position_weight': self.use_position_weight,
                'actor_weight_decay': self.actor_weight_decay,
                'tag_weight_decay': self.tag_weight_decay
            }
            with open(self.model_path, 'wb') as f:
                pickle.dump(model_data, f)
            print(f"模型已保存到: {self.model_path}")
            if self.use_position_weight:
                print(f"位置权重配置: 演员衰减率={self.actor_weight_decay}, 标签衰减率={self.tag_weight_decay}")
        except Exception as e:
            print(f"保存模型错误: {e}")
    
    def load_model(self) -> bool:
        """
        从文件加载模型
        
        Returns:
            是否加载成功
        """
        if not os.path.exists(self.model_path):
            return False
        
        try:
            with open(self.model_path, 'rb') as f:
                model_data = pickle.load(f)
            
            self.model = model_data.get('model')
            self.actor_vocab = model_data.get('actor_vocab')
            self.tag_vocab = model_data.get('tag_vocab')
            self.use_log_transform = model_data.get('use_log_transform', True)
            self.model_type = model_data.get('model_type', 'random_forest')
            # 加载位置权重配置（兼容旧模型）
            self.use_position_weight = model_data.get('use_position_weight', True)
            self.actor_weight_decay = model_data.get('actor_weight_decay', 0.2)
            self.tag_weight_decay = model_data.get('tag_weight_decay', 0.2)
            
            if self.model is None:
                return False
            
            self.is_trained = True
            print(f"模型已从 {self.model_path} 加载")
            print(f"模型类型: {self.model_type}, 对数变换: {self.use_log_transform}")
            print(f"特征维度：演员 {len(self.actor_vocab) if self.actor_vocab else 0} 个，标签 {len(self.tag_vocab) if self.tag_vocab else 0} 个")
            if self.use_position_weight:
                print(f"位置权重: 启用 (演员衰减率={self.actor_weight_decay}, 标签衰减率={self.tag_weight_decay})")
            else:
                print(f"位置权重: 禁用 (使用简单独热编码)")
            return True
        except Exception as e:
            print(f"加载模型错误: {e}")
            return False
    
    def get_model_info(self) -> Dict[str, Any]:
        """
        获取模型信息
        
        Returns:
            模型信息字典
        """
        if not self.is_trained or self.model is None:
            return {'is_trained': False}
        
        info = {
            'is_trained': True,
            'model_type': self.model_type,
            'model_path': self.model_path,
            'actor_feature_count': len(self.actor_vocab) if self.actor_vocab else 0,
            'tag_feature_count': len(self.tag_vocab) if self.tag_vocab else 0,
            'total_feature_count': (len(self.actor_vocab) if self.actor_vocab else 0) + 
                                   (len(self.tag_vocab) if self.tag_vocab else 0),
            'use_position_weight': self.use_position_weight,
            'actor_weight_decay': self.actor_weight_decay,
            'tag_weight_decay': self.tag_weight_decay,
            'use_log_transform': self.use_log_transform
        }
        
        if hasattr(self.model, 'coef_'):
            info['coefficients'] = self.model.coef_.tolist()
        if hasattr(self.model, 'intercept_'):
            info['intercept'] = float(self.model.intercept_)
        
        return info


def get_predictor(model_path: str = "models/playcount_model.pkl",
                 use_position_weight: bool = True,
                 actor_weight_decay: float = 0.2,
                 tag_weight_decay: float = 0.2) -> PlayCountPredictor:
    """
    获取预测器实例（工厂方法）
    
    Args:
        model_path: 模型保存路径
        use_position_weight: 是否使用位置权重（排在前面的演员/标签权重更高）
        actor_weight_decay: 演员权重衰减率（每个位置递减的权重值）
        tag_weight_decay: 标签权重衰减率
    
    Returns:
        预测器实例
    """
    predictor = PlayCountPredictor(
        model_path=model_path,
        use_position_weight=use_position_weight,
        actor_weight_decay=actor_weight_decay,
        tag_weight_decay=tag_weight_decay
    )
    # 尝试加载已存在的模型（加载时会覆盖权重配置）
    predictor.load_model()
    return predictor


if __name__ == '__main__':
    # 测试预测模块
    predictor = get_predictor()
    
    # 如果模型不存在，先训练
    if not predictor.is_trained:
        print("开始训练模型...")
        metrics = predictor.train_from_mysql(
            host="localhost",
            user="root",
            password="root",
            database="py_tv",
            min_freq=2  # 只使用出现2次以上的演员和标签
        )
        print(f"训练结果: {metrics}")
    
    # 进行预测
    # 示例：根据演员和标签预测播放量
    actors = ['唐国强']
    tags = ['剧情', '历史']
    predicted = predictor.predict(actors, tags)
    print(f"预测播放量: {predicted:.0f} 次")

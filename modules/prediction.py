# -*- coding: utf-8 -*-
"""
播放量预测模块
功能：基于演员和标签预测电视剧播放量

重要说明：
1. 训练数据来源：可以从MySQL或Hive加载数据（二选一）
2. 模型存储位置：本地文件系统（models/playcount_model.pkl），不依赖数据库
3. 模型缓存机制：训练一次后保存，后续预测直接加载，不需要重新训练
4. Hive的作用：作为数据仓库存储原始数据，不是用来存储模型的

使用流程：
- 首次使用：train_from_mysql() 或 train_from_hive() → 训练并保存模型
- 后续使用：get_predictor() → 自动加载已保存的模型 → 直接预测
"""

import pickle
import os
import numpy as np
import pandas as pd
from typing import Dict, Any, Optional, Tuple, List
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, r2_score
from collections import Counter
import mysql.connector


class PlayCountPredictor:
    """播放量预测器"""
    
    def __init__(self, model_path: str = "models/playcount_model.pkl"):
        """
        初始化预测器
        
        Args:
            model_path: 模型保存路径
        """
        self.model_path = model_path
        self.model = None
        self.actor_vocab = None       # 演员词汇表
        self.tag_vocab = None         # 标签词汇表
        self.is_trained = False
        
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
        解析演员字符串，返回演员列表
        
        Args:
            actor_str: 演员字符串（换行分隔）
            
        Returns:
            演员列表
        """
        if not actor_str or pd.isna(actor_str):
            return []
        
        actors = [a.strip() for a in str(actor_str).split('\n') if a.strip()]
        return actors
    
    def parse_tags(self, tag_str: str) -> List[str]:
        """
        解析标签字符串，返回标签列表
        
        Args:
            tag_str: 标签字符串（逗号分隔）
            
        Returns:
            标签列表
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
        
        # 只保留出现频率>=min_freq的演员和标签
        actor_vocab = {actor: idx for idx, (actor, count) 
                      in enumerate(actor_counter.items()) if count >= min_freq}
        tag_vocab = {tag: idx for idx, (tag, count) 
                    in enumerate(tag_counter.items()) if count >= min_freq}
        
        print(f"构建特征词汇表：演员 {len(actor_vocab)} 个（最小频率={min_freq}），标签 {len(tag_vocab)} 个（最小频率={min_freq}）")
        
        return actor_vocab, tag_vocab
    
    def encode_features(self, actors: List[str], tags: List[str]) -> np.ndarray:
        """
        将演员和标签编码为特征向量
        
        Args:
            actors: 演员列表
            tags: 标签列表
            
        Returns:
            特征向量（二进制特征）
        """
        if self.actor_vocab is None or self.tag_vocab is None:
            raise ValueError("特征词汇表未初始化，请先训练模型")
        
        # 构建特征向量：演员特征 + 标签特征
        feature_size = len(self.actor_vocab) + len(self.tag_vocab)
        features = np.zeros(feature_size, dtype=np.float32)
        
        # 编码演员特征（独热编码）
        for actor in actors:
            if actor in self.actor_vocab:
                idx = self.actor_vocab[actor]
                features[idx] = 1.0
        
        # 编码标签特征（独热编码）
        tag_start_idx = len(self.actor_vocab)
        for tag in tags:
            if tag in self.tag_vocab:
                idx = tag_start_idx + self.tag_vocab[tag]
                features[idx] = 1.0
        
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
            features = self.encode_features(actors, tags)
            X_list.append(features)
        
        X = np.array(X_list)
        y = df_valid['number_value'].values
        
        return X, y
    
    def train(self, X: np.ndarray, y: np.ndarray, test_size: float = 0.3, 
              random_state: int = 42, save_model: bool = True) -> Dict[str, float]:
        """
        训练模型
        
        Args:
            X: 特征矩阵
            y: 目标向量
            test_size: 测试集比例
            random_state: 随机种子
            save_model: 是否保存模型
            
        Returns:
            评估指标字典
        """
        if len(X) == 0 or len(y) == 0:
            raise ValueError("训练数据为空")
        
        # 划分训练集和测试集
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=random_state
        )
        
        # 创建并训练模型
        self.model = LinearRegression()
        self.model.fit(X_train, y_train)
        
        # 评估模型
        y_pred = self.model.predict(X_test)
        mse = mean_squared_error(y_test, y_pred)
        r2 = r2_score(y_test, y_pred)
        
        # 计算相对误差
        relative_error = np.mean(np.abs(y_test - y_pred) / (y_test + 1))  # +1避免除零
        
        self.is_trained = True
        
        # 保存模型
        if save_model:
            self.save_model()
        
        metrics = {
            'mse': float(mse),
            'rmse': float(np.sqrt(mse)),
            'r2_score': float(r2),
            'relative_error': float(relative_error),
            'train_size': len(X_train),
            'test_size': len(X_test),
            'feature_dim': X.shape[1],
            'actor_feature_count': len(self.actor_vocab),
            'tag_feature_count': len(self.tag_vocab)
        }
        
        print(f"模型训练完成 - MSE: {mse:.2f}, RMSE: {np.sqrt(mse):.2f}, R²: {r2:.4f}, 相对误差: {relative_error:.4f}")
        
        return metrics
    
    def train_from_mysql(self, host: str = "localhost", user: str = "root", 
                        password: str = "root", database: str = "py_tv",
                        test_size: float = 0.3, random_state: int = 42,
                        min_freq: int = 2) -> Dict[str, float]:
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
        
        return self.train(X, y, test_size, random_state)
    
    def train_from_hive(self, host: str = "localhost", port: int = 10000,
                       database: str = "default", username: str = "hive",
                       test_size: float = 0.3, random_state: int = 42,
                       min_freq: int = 2, query: Optional[str] = None) -> Dict[str, float]:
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
        
        return self.train(X, y, test_size, random_state)
    
    def predict(self, actors: List[str], tags: List[str]) -> float:
        """
        预测播放量
        
        Args:
            actors: 演员列表
            tags: 标签列表
            
        Returns:
            预测的播放量
        """
        if not self.is_trained:
            # 尝试加载已保存的模型
            if not self.load_model():
                raise ValueError("模型未训练，请先调用train()方法")
        
        # 编码特征
        features = self.encode_features(actors, tags)
        
        # 预测
        predicted_count = self.model.predict(features.reshape(1, -1))[0]
        
        # 确保播放量为非负
        predicted_count = max(0.0, predicted_count)
        
        return float(predicted_count)
    
    def save_model(self):
        """保存模型到文件"""
        if self.model is None:
            return
        
        try:
            model_data = {
                'model': self.model,
                'actor_vocab': self.actor_vocab,
                'tag_vocab': self.tag_vocab
            }
            with open(self.model_path, 'wb') as f:
                pickle.dump(model_data, f)
            print(f"模型已保存到: {self.model_path}")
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
            
            if self.model is None:
                return False
            
            self.is_trained = True
            print(f"模型已从 {self.model_path} 加载")
            print(f"特征维度：演员 {len(self.actor_vocab) if self.actor_vocab else 0} 个，标签 {len(self.tag_vocab) if self.tag_vocab else 0} 个")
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
            'model_type': 'LinearRegression',
            'model_path': self.model_path,
            'actor_feature_count': len(self.actor_vocab) if self.actor_vocab else 0,
            'tag_feature_count': len(self.tag_vocab) if self.tag_vocab else 0,
            'total_feature_count': (len(self.actor_vocab) if self.actor_vocab else 0) + 
                                   (len(self.tag_vocab) if self.tag_vocab else 0)
        }
        
        if hasattr(self.model, 'coef_'):
            info['coefficients'] = self.model.coef_.tolist()
        if hasattr(self.model, 'intercept_'):
            info['intercept'] = float(self.model.intercept_)
        
        return info


def get_predictor(model_path: str = "models/playcount_model.pkl") -> PlayCountPredictor:
    """
    获取预测器实例（工厂方法）
    
    Args:
        model_path: 模型保存路径
        
    Returns:
        预测器实例
    """
    predictor = PlayCountPredictor(model_path)
    # 尝试加载已存在的模型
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
    actors = ['张三', '李四']
    tags = ['剧情', '悬疑', '都市']
    predicted = predictor.predict(actors, tags)
    print(f"预测播放量: {predicted:.0f} 次")

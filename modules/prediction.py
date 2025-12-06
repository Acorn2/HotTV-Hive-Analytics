# -*- coding: utf-8 -*-
"""
评分预测模块
功能：基于播放量和评分人数预测电视剧评分

重要说明：
1. 训练数据来源：可以从MySQL或Hive加载数据（二选一）
2. 模型存储位置：本地文件系统（models/rating_model.pkl），不依赖数据库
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
from typing import Dict, Any, Optional, Tuple
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, r2_score
import mysql.connector


class RatingPredictor:
    """评分预测器"""
    
    def __init__(self, model_path: str = "models/rating_model.pkl"):
        """
        初始化预测器
        
        Args:
            model_path: 模型保存路径
        """
        self.model_path = model_path
        self.model = None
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
                SELECT number, rate_count, rate_source 
                FROM tv 
                WHERE rate_source IS NOT NULL AND rate_source > 0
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
            
            # 默认查询语句（与MySQL保持一致）
            if query is None:
                query = """
                    SELECT number, rate_count, rate_source 
                    FROM tv 
                    WHERE rate_source IS NOT NULL AND rate_source > 0
                """
            
            df = pd.read_sql(query, conn)
            conn.close()
            
            print(f"从Hive加载了 {len(df)} 条数据")
            return df
            
        except Exception as e:
            print(f"从Hive加载数据错误: {e}")
            print("提示: 请确保HiveServer2已启动，并且可以访问")
            return pd.DataFrame()
    
    def preprocess_data(self, df: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
        """
        数据预处理
        
        Args:
            df: 原始数据DataFrame
            
        Returns:
            (特征矩阵X, 目标向量y)
        """
        # 应用单位转换
        df['number'] = df['number'].apply(self.convert_number)
        
        # 移除无效数据
        df = df[(df['number'] > 0) & (df['rate_count'] >= 0) & (df['rate_source'] > 0)]
        
        # 提取特征和目标变量
        X = df[['number', 'rate_count']].values
        y = df['rate_source'].values
        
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
        
        self.is_trained = True
        
        # 保存模型
        if save_model:
            self.save_model()
        
        metrics = {
            'mse': float(mse),
            'rmse': float(np.sqrt(mse)),
            'r2_score': float(r2),
            'train_size': len(X_train),
            'test_size': len(X_test)
        }
        
        print(f"模型训练完成 - MSE: {mse:.4f}, RMSE: {np.sqrt(mse):.4f}, R²: {r2:.4f}")
        
        return metrics
    
    def train_from_mysql(self, host: str = "localhost", user: str = "root", 
                        password: str = "root", database: str = "py_tv",
                        test_size: float = 0.3, random_state: int = 42) -> Dict[str, float]:
        """
        从MySQL数据训练模型
        
        Args:
            host: 数据库主机
            user: 用户名
            password: 密码
            database: 数据库名
            test_size: 测试集比例
            random_state: 随机种子
            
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
                f"3. 是否有有效的评分数据（rate_source IS NOT NULL AND rate_source > 0）"
            )
        
        print(f"成功加载 {len(df)} 条原始数据")
        X, y = self.preprocess_data(df)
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
                       query: Optional[str] = None) -> Dict[str, float]:
        """
        从Hive数据训练模型
        
        Args:
            host: HiveServer2主机
            port: HiveServer2端口
            database: 数据库名
            username: 用户名
            test_size: 测试集比例
            random_state: 随机种子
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
                f"3. 是否有有效的评分数据"
            )
        
        print(f"成功加载 {len(df)} 条原始数据")
        X, y = self.preprocess_data(df)
        print(f"预处理后得到 {len(X)} 条有效训练数据")
        
        if len(X) < 10:
            raise ValueError(
                f"有效训练数据太少（{len(X)}条），至少需要10条数据才能训练模型。"
            )
        
        return self.train(X, y, test_size, random_state)
    
    def predict(self, number: str, rate_count: int) -> float:
        """
        预测评分
        
        Args:
            number: 播放量（如"800万次播放"）
            rate_count: 评分人数
            
        Returns:
            预测的评分
        """
        if not self.is_trained:
            # 尝试加载已保存的模型
            if not self.load_model():
                raise ValueError("模型未训练，请先调用train()方法")
        
        # 转换播放量
        number_value = self.convert_number(number)
        
        # 准备特征
        X = np.array([[number_value, rate_count]])
        
        # 预测
        predicted_score = self.model.predict(X)[0]
        
        # 限制评分范围在0-10之间
        predicted_score = max(0.0, min(10.0, predicted_score))
        
        return float(predicted_score)
    
    def save_model(self):
        """保存模型到文件"""
        if self.model is None:
            return
        
        try:
            with open(self.model_path, 'wb') as f:
                pickle.dump(self.model, f)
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
                self.model = pickle.load(f)
            self.is_trained = True
            print(f"模型已从 {self.model_path} 加载")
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
        
        return {
            'is_trained': True,
            'model_type': 'LinearRegression',
            'coefficients': self.model.coef_.tolist() if hasattr(self.model, 'coef_') else None,
            'intercept': float(self.model.intercept_) if hasattr(self.model, 'intercept_') else None,
            'model_path': self.model_path
        }


def get_predictor(model_path: str = "models/rating_model.pkl") -> RatingPredictor:
    """
    获取预测器实例（工厂方法）
    
    Args:
        model_path: 模型保存路径
        
    Returns:
        预测器实例
    """
    predictor = RatingPredictor(model_path)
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
            database="py_tv"
        )
        print(f"训练结果: {metrics}")
    
    # 进行预测
    predicted = predictor.predict("800万次播放", 120)
    print(f"预测评分: {predicted}")


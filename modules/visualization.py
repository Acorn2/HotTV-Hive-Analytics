# -*- coding: utf-8 -*-
"""
可视化模块
功能：生成数据分析可视化图表
"""

import os
import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
from typing import Optional
import mysql.connector


class DataVisualization:
    """数据可视化类"""
    
    def __init__(self, output_dir: str = "static/img"):
        """
        初始化可视化器
        
        Args:
            output_dir: 输出目录
        """
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        
        # 设置中文字体
        plt.rcParams['font.family'] = 'Microsoft YaHei'
        plt.rcParams['axes.unicode_minus'] = False
    
    def load_data_from_mysql(self, host: str = "localhost", user: str = "root", 
                            password: str = "root", database: str = "py_tv") -> pd.DataFrame:
        """
        从MySQL加载数据
        
        Args:
            host: 数据库主机
            user: 用户名
            password: 密码
            database: 数据库名
            
        Returns:
            DataFrame
        """
        try:
            mydb = mysql.connector.connect(
                host=host,
                user=user,
                password=password,
                database=database
            )
            query = "SELECT number, rate_count, rate_source FROM tv WHERE rate_source IS NOT NULL"
            df = pd.read_sql(query, mydb)
            mydb.close()
            return df
        except Exception as e:
            print(f"从MySQL加载数据错误: {e}")
            return pd.DataFrame()
    
    def load_data_from_csv(self, csv_path: str = "tv.csv") -> pd.DataFrame:
        """
        从CSV加载数据
        
        Args:
            csv_path: CSV文件路径
            
        Returns:
            DataFrame
        """
        try:
            return pd.read_csv(csv_path)
        except Exception as e:
            print(f"从CSV加载数据错误: {e}")
            return pd.DataFrame()
    
    def preprocess_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        数据预处理
        
        Args:
            df: 原始DataFrame
            
        Returns:
            处理后的DataFrame
        """
        # 转换播放量
        def convert_number(x):
            if pd.isna(x):
                return 0.0
            x_str = str(x)
            if '亿次播放' in x_str:
                return float(x_str.replace('亿次播放', '')) * 100000000
            elif '万次播放' in x_str:
                return float(x_str.replace('万次播放', '')) * 10000
            elif '次播放' in x_str:
                return float(x_str.replace('次播放', ''))
            else:
                try:
                    return float(x_str)
                except:
                    return 0.0
        
        df['number'] = df['number'].apply(convert_number)
        df['number'] = pd.to_numeric(df['number'], errors='coerce')
        df['number'].fillna(0, inplace=True)
        
        # 转换评分相关字段
        df['rate_count'] = pd.to_numeric(df['rate_count'], errors='coerce')
        df['rate_source'] = pd.to_numeric(df['rate_source'], errors='coerce')
        
        return df
    
    def generate_heatmap(self, df: Optional[pd.DataFrame] = None, 
                        save_path: Optional[str] = None) -> str:
        """
        生成播放量和评分相关性热力图
        
        Args:
            df: 数据DataFrame（如果为None，则从MySQL加载）
            save_path: 保存路径（如果为None，使用默认路径）
            
        Returns:
            保存的文件路径
        """
        if df is None:
            df = self.load_data_from_mysql()
        
        df = self.preprocess_data(df)
        
        # 计算相关性矩阵
        corr = df[['number', 'rate_count']].corr()
        
        # 绘制热力图
        plt.figure(figsize=(10, 8))
        sns.heatmap(corr, annot=True, fmt=".2f", cmap='coolwarm', linewidths=.5)
        plt.title('播放量和评分热力图')
        
        if save_path is None:
            save_path = os.path.join(self.output_dir, 'img1.png')
        
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        plt.close()
        
        print(f"热力图已保存到: {save_path}")
        return save_path
    
    def generate_scatter(self, df: Optional[pd.DataFrame] = None,
                        save_path: Optional[str] = None) -> str:
        """
        生成点评人数和分数散点图
        
        Args:
            df: 数据DataFrame（如果为None，则从MySQL加载）
            save_path: 保存路径（如果为None，使用默认路径）
            
        Returns:
            保存的文件路径
        """
        if df is None:
            df = self.load_data_from_mysql()
        
        df = self.preprocess_data(df)
        
        # 绘制散点图
        plt.figure(figsize=(10, 6))
        sns.scatterplot(x='rate_count', y='rate_source', data=df)
        plt.title('点评人数和分数散点图')
        plt.xlabel('点评人数')
        plt.ylabel('分数')
        
        if save_path is None:
            save_path = os.path.join(self.output_dir, 'img2.png')
        
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        plt.close()
        
        print(f"散点图已保存到: {save_path}")
        return save_path
    
    def generate_violin(self, df: Optional[pd.DataFrame] = None,
                       save_path: Optional[str] = None) -> str:
        """
        生成分数和点评人数小提琴图
        
        Args:
            df: 数据DataFrame（如果为None，则从MySQL加载）
            save_path: 保存路径（如果为None，使用默认路径）
            
        Returns:
            保存的文件路径
        """
        if df is None:
            df = self.load_data_from_mysql()
        
        df = self.preprocess_data(df)
        
        # 绘制小提琴图
        plt.figure(figsize=(16, 6))
        sns.violinplot(x="rate_source", y="rate_count", data=df, inner="quartile")
        plt.title('分数和点评人数小提琴图')
        plt.xlabel('分数')
        plt.ylabel('点评人数')
        
        if save_path is None:
            save_path = os.path.join(self.output_dir, 'img3.png')
        
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        plt.close()
        
        print(f"小提琴图已保存到: {save_path}")
        return save_path
    
    def generate_all(self, df: Optional[pd.DataFrame] = None) -> dict:
        """
        生成所有可视化图表
        
        Args:
            df: 数据DataFrame（如果为None，则从MySQL加载）
            
        Returns:
            包含所有图表路径的字典
        """
        if df is None:
            df = self.load_data_from_mysql()
        
        results = {
            'heatmap': self.generate_heatmap(df),
            'scatter': self.generate_scatter(df),
            'violin': self.generate_violin(df)
        }
        
        print("所有可视化图表生成完成！")
        return results


def generate_visualizations(output_dir: str = "static/img"):
    """
    生成所有可视化图表的便捷函数
    
    Args:
        output_dir: 输出目录
    """
    viz = DataVisualization(output_dir)
    return viz.generate_all()


if __name__ == '__main__':
    # 测试可视化模块
    viz = DataVisualization()
    results = viz.generate_all()
    print(f"生成的图表: {results}")


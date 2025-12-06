#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
模型训练脚本
用于基于MySQL数据库中的tv表数据训练评分预测模型
"""

import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from modules.prediction import get_predictor


def main():
    """主函数"""
    print("=" * 60)
    print("基于Hive的热播电视剧数据分析预测系统 - 模型训练")
    print("=" * 60)
    
    # 获取预测器实例
    predictor = get_predictor()
    
    # 检查模型是否已存在
    if predictor.is_trained:
        print("\n⚠️  模型已存在，是否重新训练？")
        print("当前模型信息:")
        info = predictor.get_model_info()
        print(f"  - 模型路径: {info.get('model_path', 'N/A')}")
        print(f"  - 模型类型: {info.get('model_type', 'N/A')}")
        
        choice = input("\n是否重新训练？(y/n): ").strip().lower()
        if choice != 'y':
            print("取消训练")
            return
    
    # 数据库配置（可根据实际情况修改）
    db_config = {
        'host': 'localhost',
        'user': 'root',
        'password': 'root',
        'database': 'py_tv'
    }
    
    print("\n" + "=" * 60)
    print("开始训练模型...")
    print("=" * 60)
    print(f"数据库配置: {db_config['host']}:{db_config['database']}")
    
    try:
        # 从MySQL训练模型
        metrics = predictor.train_from_mysql(
            host=db_config['host'],
            user=db_config['user'],
            password=db_config['password'],
            database=db_config['database']
        )
        
        # 显示训练结果
        print("\n" + "=" * 60)
        print("✅ 模型训练完成！")
        print("=" * 60)
        print(f"评估指标:")
        print(f"  - 均方误差 (MSE):     {metrics['mse']:.4f}")
        print(f"  - 均方根误差 (RMSE):  {metrics['rmse']:.4f}")
        print(f"  - R²决定系数:        {metrics['r2_score']:.4f}")
        print(f"  - 训练集大小:         {metrics['train_size']}")
        print(f"  - 测试集大小:         {metrics['test_size']}")
        
        # 模型质量评估
        r2 = metrics['r2_score']
        if r2 >= 0.8:
            quality = "优秀"
        elif r2 >= 0.6:
            quality = "良好"
        else:
            quality = "一般（建议增加训练数据）"
        
        print(f"\n模型质量: {quality} (R² = {r2:.4f})")
        
        # 显示模型信息
        info = predictor.get_model_info()
        print(f"\n模型已保存到: {info.get('model_path', 'N/A')}")
        if info.get('coefficients'):
            print(f"模型系数: {info['coefficients']}")
        if info.get('intercept'):
            print(f"模型截距: {info['intercept']:.4f}")
        
        # 测试预测
        print("\n" + "=" * 60)
        print("测试预测:")
        print("=" * 60)
        test_cases = [
            ("800万次播放", 120),
            ("1200万次播放", 200),
            ("500万次播放", 80),
        ]
        
        for number, rate_count in test_cases:
            try:
                score = predictor.predict(number, rate_count)
                print(f"播放量: {number:15s} | 评分人数: {rate_count:4d} | 预测评分: {score:.2f}分")
            except Exception as e:
                print(f"预测失败 ({number}, {rate_count}): {e}")
        
    except ValueError as e:
        print(f"\n❌ 训练失败: {e}")
        print("\n请检查:")
        print("1. MySQL服务是否启动")
        print("2. 数据库连接配置是否正确")
        print("3. tv表中是否有足够的有效数据（至少10条）")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ 训练过程出错: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()


# -*- coding: utf-8 -*-
"""
数据处理模块
功能：从tv表读取数据，生成tv_actor和tv_tags统计表的数据

说明：
1. tv_actor：从tv表的actor字段（换行分隔）提取演员并统计出现次数
2. tv_tags：从tv表的tags字段（逗号分隔）提取标签并统计出现次数
"""

from typing import Dict, List, Tuple, Optional
from collections import Counter, defaultdict
from datetime import datetime
import mysql.connector
import pandas as pd


class DataProcessor:
    """数据处理器"""
    
    def __init__(self, host: str = "localhost", user: str = "root", 
                 password: str = "root", database: str = "py_tv"):
        """
        初始化数据处理器
        
        Args:
            host: 数据库主机
            user: 用户名
            password: 密码
            database: 数据库名
        """
        self.host = host
        self.user = user
        self.password = password
        self.database = database
        self.conn = None
        self.cursor = None
    
    def connect(self):
        """建立数据库连接"""
        try:
            self.conn = mysql.connector.connect(
                host=self.host,
                user=self.user,
                password=self.password,
                database=self.database
            )
            self.cursor = self.conn.cursor()
            print(f"成功连接到数据库: {self.database}")
            return True
        except mysql.connector.Error as e:
            print(f"数据库连接错误: {e}")
            return False
    
    def close(self):
        """关闭数据库连接"""
        if self.cursor:
            self.cursor.close()
        if self.conn:
            self.conn.close()
        print("数据库连接已关闭")
    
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
            tag_str: 标签字符串（逗号分隔，如 "战争, 剧情, 历史"）
            
        Returns:
            标签列表
        """
        if not tag_str or pd.isna(tag_str):
            return []
        
        # 支持多种分隔符：", " 或 ","
        tags = []
        tag_str = str(tag_str).strip()
        
        if ', ' in tag_str:
            tags = [t.strip() for t in tag_str.split(', ') if t.strip()]
        elif ',' in tag_str:
            tags = [t.strip() for t in tag_str.split(',') if t.strip()]
        else:
            # 如果没有分隔符，直接返回原字符串（如果非空）
            if tag_str:
                tags = [tag_str]
        
        return tags
    
    
    def generate_tv_actor_data(self, update_existing: bool = True) -> Tuple[bool, Dict[str, int]]:
        """
        从tv表生成tv_actor统计数据
        
        Args:
            update_existing: 是否更新已存在的记录（累加计数）
            
        Returns:
            (是否成功, 统计信息字典)
        """
        try:
            print("=" * 60)
            print("开始生成tv_actor统计数据...")
            
            # 查询tv表中的演员数据
            query = """
                SELECT actor 
                FROM tv 
                WHERE actor IS NOT NULL AND actor != ''
            """
            self.cursor.execute(query)
            results = self.cursor.fetchall()
            
            if not results:
                print("警告: tv表中没有找到演员数据")
                return False, {}
            
            print(f"从tv表读取了 {len(results)} 条记录")
            
            # 统计演员出现次数
            actor_counter = Counter()
            total_tv_count = 0
            
            for row in results:
                actor_str = row[0]
                actors = self.parse_actors(actor_str)
                
                if actors:
                    total_tv_count += 1
                    # 统计每个演员出现的作品数
                    unique_actors = set(actors)  # 避免同一部作品重复计数
                    actor_counter.update(unique_actors)
            
            print(f"解析出 {len(actor_counter)} 个不同的演员")
            print(f"共有 {total_tv_count} 部作品包含演员信息")
            
            # 查询现有数据
            existing_data = {}
            if update_existing:
                query = "SELECT `id`, `number` FROM `tv_actor`"
                self.cursor.execute(query)
                existing_results = self.cursor.fetchall()
                existing_data = {row[0]: row[1] for row in existing_results}
            
            # 准备插入数据
            data_all = []
            now = datetime.now()
            
            for actor, count in actor_counter.items():
                # 如果更新已存在记录，累加计数
                if update_existing and actor in existing_data:
                    total_count = count + existing_data[actor]
                else:
                    total_count = count
                
                data_line = (actor, actor, total_count, now)
                data_all.append(data_line)
            
            if not data_all:
                print("没有数据需要插入")
                return False, {}
            
            # 执行批量插入或更新
            sql = """INSERT INTO tv_actor (id, actor, number, updated) 
                     VALUES (%s, %s, %s, %s)
                     ON DUPLICATE KEY UPDATE 
                     number=VALUES(`number`),
                     `updated`=VALUES(`updated`)"""
            
            self.cursor.executemany(sql, data_all)
            self.conn.commit()
            
            print(f"成功插入/更新 {len(data_all)} 条演员统计数据")
            
            stats = {
                'total_actors': len(actor_counter),
                'total_tv_count': total_tv_count,
                'updated_count': len(data_all)
            }
            
            return True, stats
            
        except Exception as e:
            print(f"生成tv_actor数据错误: {e}")
            if self.conn:
                self.conn.rollback()
            return False, {}
    
    def generate_tv_tags_data(self, update_existing: bool = True) -> Tuple[bool, Dict[str, int]]:
        """
        从tv表生成tv_tags统计数据
        
        Args:
            update_existing: 是否更新已存在的记录（累加计数）
            
        Returns:
            (是否成功, 统计信息字典)
        """
        try:
            print("=" * 60)
            print("开始生成tv_tags统计数据...")
            
            # 查询tv表中的标签数据
            query = """
                SELECT tags 
                FROM tv 
                WHERE tags IS NOT NULL AND tags != ''
            """
            self.cursor.execute(query)
            results = self.cursor.fetchall()
            
            if not results:
                print("警告: tv表中没有找到标签数据")
                return False, {}
            
            print(f"从tv表读取了 {len(results)} 条记录")
            
            # 统计标签出现次数
            tag_counter = Counter()
            total_tv_count = 0
            
            for row in results:
                tag_str = row[0]
                tags = self.parse_tags(tag_str)
                
                if tags:
                    total_tv_count += 1
                    # 统计每个标签出现的作品数
                    unique_tags = set(tags)  # 避免同一部作品重复计数
                    tag_counter.update(unique_tags)
            
            print(f"解析出 {len(tag_counter)} 个不同的标签")
            print(f"共有 {total_tv_count} 部作品包含标签信息")
            
            # 查询现有数据，获取tag_name -> tag_id的映射
            query = "SELECT `id`, `tag_id`, `tag_name`, `tag_number` FROM `tv_tags`"
            self.cursor.execute(query)
            existing_results = self.cursor.fetchall()
            
            existing_data = {}  # tag_name -> {id, tag_id, tag_number}
            max_tag_id = 10000  # 默认从10000开始，如果现有数据更大则使用最大值
            
            for row in existing_results:
                tag_id_str = row[0]
                tag_id = row[1]  # 可能是None
                tag_name = row[2]
                tag_number = row[3]
                
                existing_data[tag_name] = {
                    'id': tag_id_str,
                    'tag_id': tag_id,
                    'tag_number': tag_number or 0
                }
                
                # 记录最大的tag_id（忽略None值）
                if tag_id is not None and isinstance(tag_id, (int, float)) and tag_id > max_tag_id:
                    max_tag_id = int(tag_id)
            
            # 准备插入数据
            data_all = []
            now = datetime.now()
            next_tag_id = max_tag_id + 1
            
            for tag_name, count in tag_counter.items():
                # 检查标签是否已存在
                if tag_name in existing_data:
                    # 已存在，使用现有的tag_id
                    existing_tag = existing_data[tag_name]
                    tag_id = existing_tag['tag_id']
                    tag_id_str = existing_tag['id']
                    
                    # 如果tag_id为None，生成一个新的
                    if tag_id is None:
                        tag_id = next_tag_id
                        tag_id_str = str(tag_id)
                        next_tag_id += 1
                    
                    # 如果更新已存在记录，累加计数
                    if update_existing:
                        total_count = count + existing_tag['tag_number']
                    else:
                        total_count = count
                else:
                    # 新标签，生成新的tag_id
                    tag_id = next_tag_id
                    tag_id_str = str(tag_id)
                    total_count = count
                    next_tag_id += 1
                
                data_line = (tag_id_str, tag_id, tag_name, total_count, now)
                data_all.append(data_line)
            
            if not data_all:
                print("没有数据需要插入")
                return False, {}
            
            # 执行批量插入或更新
            sql = """INSERT INTO tv_tags (id, tag_id, tag_name, tag_number, updated) 
                     VALUES (%s, %s, %s, %s, %s)
                     ON DUPLICATE KEY UPDATE 
                     tag_number=VALUES(`tag_number`),
                     `updated`=VALUES(`updated`)"""
            
            self.cursor.executemany(sql, data_all)
            self.conn.commit()
            
            print(f"成功插入/更新 {len(data_all)} 条标签统计数据")
            
            stats = {
                'total_tags': len(tag_counter),
                'total_tv_count': total_tv_count,
                'updated_count': len(data_all)
            }
            
            return True, stats
            
        except Exception as e:
            print(f"生成tv_tags数据错误: {e}")
            if self.conn:
                self.conn.rollback()
            return False, {}
    
    def generate_all(self, update_existing: bool = True) -> Dict[str, any]:
        """
        生成所有统计数据
        
        Args:
            update_existing: 是否更新已存在的记录
            
        Returns:
            结果字典
        """
        if not self.conn:
            if not self.connect():
                return {'success': False, 'error': '数据库连接失败'}
        
        results = {
            'success': True,
            'tv_actor': {},
            'tv_tags': {}
        }
        
        # 生成tv_actor数据
        success, stats = self.generate_tv_actor_data(update_existing)
        results['tv_actor'] = {
            'success': success,
            'stats': stats
        }
        
        # 生成tv_tags数据
        success, stats = self.generate_tv_tags_data(update_existing)
        results['tv_tags'] = {
            'success': success,
            'stats': stats
        }
        
        return results


def process_tv_data(host: str = "localhost", user: str = "root", 
                   password: str = "root", database: str = "py_tv",
                   update_existing: bool = True):
    """
    处理tv表数据，生成统计表的便捷函数
    
    Args:
        host: 数据库主机
        user: 用户名
        password: 密码
        database: 数据库名
        update_existing: 是否更新已存在的记录
    """
    processor = DataProcessor(host, user, password, database)
    
    try:
        if not processor.connect():
            return
        
        results = processor.generate_all(update_existing)
        
        print("\n" + "=" * 60)
        print("处理结果汇总:")
        print("=" * 60)
        
        if results['tv_actor']['success']:
            stats = results['tv_actor']['stats']
            print(f"✓ tv_actor: 成功处理 {stats.get('total_actors', 0)} 个演员")
        else:
            print("✗ tv_actor: 处理失败")
        
        if results['tv_tags']['success']:
            stats = results['tv_tags']['stats']
            print(f"✓ tv_tags: 成功处理 {stats.get('total_tags', 0)} 个标签")
        else:
            print("✗ tv_tags: 处理失败")
        
    finally:
        processor.close()


if __name__ == '__main__':
    # 使用示例
    print("开始处理tv表数据，生成统计表...")
    process_tv_data(
        host="localhost",
        user="root",
        password="root",
        database="py_tv",
        update_existing=True  # 更新已存在的记录（累加计数）
    )
    print("\n处理完成！")


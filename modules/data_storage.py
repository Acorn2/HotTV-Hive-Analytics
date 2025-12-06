# -*- coding: utf-8 -*-
"""
数据存储模块
功能：提供统一的数据存储接口，支持MySQL和Hive（未来扩展）
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from datetime import datetime
from collections import defaultdict
import mysql.connector


class StorageInterface(ABC):
    """数据存储接口抽象类"""
    
    @abstractmethod
    def insert_tv(self, data_list: List[Dict[str, Any]], index_start: int = 0) -> bool:
        """插入电视剧数据"""
        pass
    
    @abstractmethod
    def insert_tags(self, data_list: List[Dict[str, Any]]) -> bool:
        """插入标签统计数据"""
        pass
    
    @abstractmethod
    def insert_actors(self, data_list: List[Dict[str, Any]]) -> bool:
        """插入演员统计数据"""
        pass
    
    @abstractmethod
    def insert_areas(self, data_list: List[Dict[str, Any]]) -> bool:
        """插入地区统计数据"""
        pass
    
    @abstractmethod
    def query_tv_list(self, page: int = 1, per_page: int = 10, title: str = '') -> Dict[str, Any]:
        """查询电视剧列表"""
        pass
    
    @abstractmethod
    def close(self):
        """关闭连接"""
        pass


class MySQLStorage(StorageInterface):
    """MySQL存储实现"""
    
    def __init__(self, host: str = "127.0.0.1", user: str = "root", 
                 password: str = "root", database: str = "py_tv"):
        """
        初始化MySQL连接
        
        Args:
            host: 数据库主机
            user: 用户名
            password: 密码
            database: 数据库名
        """
        self.conn = mysql.connector.connect(
            host=host,
            user=user,
            password=password,
            database=database
        )
        self.cursor = self.conn.cursor()
    
    def insert_tv(self, data_list: List[Dict[str, Any]], index_start: int = 0) -> bool:
        """插入电视剧数据到MySQL"""
        try:
            data_all = []
            key_value = {}
            
            for index, item in enumerate(data_list):
                if index % 2 == 0:
                    # 这是排序信息
                    key_value = item
                else:
                    # 这是电视剧数据
                    try:
                        index_start += 1
                        data = item.get('styles', [])
                        names = [style.get('name', '') for style in data]
                        result = ', '.join(names)
                        
                        media_id = item.get('media_id')
                        value = key_value.get(media_id, 0)
                        
                        data_line = (
                            str(media_id),
                            media_id,
                            item.get('title', ''),
                            item.get('actors', ''),
                            result,
                            index_start,
                            item.get('number', '0'),
                            item.get('rating', {}).get('count', 0),
                            item.get('rating', {}).get('score', 0.0),
                            datetime.now()
                        )
                        data_all.append(data_line)
                    except Exception as e:
                        print(f"处理数据错误: {e}, 数据: {item}")
            
            if not data_all:
                return False
            
            sql = """INSERT INTO tv (id, media_id, title, actor, tags, `orders`, number, rate_count, rate_source, updated) 
                     VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                     ON DUPLICATE KEY UPDATE 
                     `tags`=VALUES(`tags`), 
                     `orders`=VALUES(`orders`), 
                     `number`=VALUES(`number`),
                     `rate_count`=VALUES(`rate_count`),
                     `rate_source`=VALUES(`rate_source`),
                     `updated`=VALUES(`updated`)"""
            
            self.cursor.executemany(sql, data_all)
            self.conn.commit()
            return True
            
        except Exception as e:
            print(f"插入TV数据错误: {e}")
            self.conn.rollback()
            return False
    
    def insert_tags(self, data_list: List[Dict[str, Any]]) -> bool:
        """插入标签统计数据"""
        try:
            tag_map = defaultdict(list)
            
            for index, item in enumerate(data_list):
                if index % 2 == 0:
                    continue
                
                styles = item.get('styles', [])
                for style in styles:
                    tag_name = style.get('name', '')
                    tag_id = style.get('id', 0)
                    
                    if tag_name and tag_name not in tag_map:
                        tag_map[tag_name].append({
                            'TagID': tag_id,
                            'TagName': tag_name,
                            'TagNumber': 1
                        })
                    elif tag_name in tag_map:
                        tag_map[tag_name][0]['TagNumber'] += 1
            
            # 查询现有数据
            query = "SELECT `id`, `tag_number` FROM `tv_tags`"
            self.cursor.execute(query)
            results = self.cursor.fetchall()
            tag_number_dict = {row[0]: row[1] for row in results}
            
            # 准备插入数据
            data_all = []
            for tag_list in tag_map.values():
                tag_id = tag_list[0]['TagID']
                tag_name = tag_list[0]['TagName']
                tag_number = tag_list[0]['TagNumber']
                
                if str(tag_id) in tag_number_dict:
                    tag_number += tag_number_dict[str(tag_id)]
                
                data_line = (str(tag_id), tag_id, tag_name, tag_number, datetime.now())
                data_all.append(data_line)
            
            if not data_all:
                return True
            
            sql = """INSERT INTO tv_tags (id, tag_id, tag_name, tag_number, updated) 
                     VALUES (%s, %s, %s, %s, %s)
                     ON DUPLICATE KEY UPDATE 
                     tag_number=VALUES(`tag_number`),
                     `updated`=VALUES(`updated`)"""
            
            self.cursor.executemany(sql, data_all)
            self.conn.commit()
            return True
            
        except Exception as e:
            print(f"插入标签数据错误: {e}")
            self.conn.rollback()
            return False
    
    def insert_actors(self, data_list: List[Dict[str, Any]]) -> bool:
        """插入演员统计数据"""
        try:
            actor_map = defaultdict(list)
            
            for index, item in enumerate(data_list):
                if index % 2 == 0:
                    continue
                
                actors_str = item.get('actors', '')
                actors_list = [a.strip() for a in actors_str.split('\n') if a.strip()]
                
                for actor in actors_list:
                    if actor not in actor_map:
                        actor_map[actor].append({'Actor': actor, 'Number': 1})
                    else:
                        actor_map[actor][0]['Number'] += 1
            
            # 查询现有数据
            query = "SELECT `id`, `number` FROM `tv_actor`"
            self.cursor.execute(query)
            results = self.cursor.fetchall()
            number_dict = {row[0]: row[1] for row in results}
            
            # 准备插入数据
            data_all = []
            for actor_list in actor_map.values():
                actor = actor_list[0]['Actor']
                number = actor_list[0]['Number']
                
                if actor in number_dict:
                    number += number_dict[actor]
                
                data_line = (actor, actor, number, datetime.now())
                data_all.append(data_line)
            
            if not data_all:
                return True
            
            sql = """INSERT INTO tv_actor (id, actor, number, updated) 
                     VALUES (%s, %s, %s, %s)
                     ON DUPLICATE KEY UPDATE 
                     number=VALUES(`number`),
                     `updated`=VALUES(`updated`)"""
            
            self.cursor.executemany(sql, data_all)
            self.conn.commit()
            return True
            
        except Exception as e:
            print(f"插入演员数据错误: {e}")
            self.conn.rollback()
            return False
    
    def insert_areas(self, data_list: List[Dict[str, Any]]) -> bool:
        """插入地区统计数据"""
        try:
            area_map = defaultdict(list)
            
            for index, item in enumerate(data_list):
                if index % 2 == 0:
                    continue
                
                areas = item.get('areas', [])
                for area in areas:
                    area_name = area.get('name', '')
                    area_id = area.get('id', 0)
                    
                    if area_name and area_name not in area_map:
                        area_map[area_name].append({
                            'ID': area_id,
                            'Name': area_name,
                            'Number': 1
                        })
                    elif area_name in area_map:
                        area_map[area_name][0]['Number'] += 1
            
            # 查询现有数据
            query = "SELECT `id`, `number` FROM `tv_areas`"
            self.cursor.execute(query)
            results = self.cursor.fetchall()
            number_dict = {row[0]: row[1] for row in results}
            
            # 准备插入数据
            data_all = []
            for area_list in area_map.values():
                area_id = area_list[0]['ID']
                area_name = area_list[0]['Name']
                number = area_list[0]['Number']
                
                if str(area_id) in number_dict:
                    number += number_dict[str(area_id)]
                
                data_line = (str(area_id), area_id, area_name, number, datetime.now())
                data_all.append(data_line)
            
            if not data_all:
                return True
            
            sql = """INSERT INTO tv_areas (id, area_id, area, number, updated) 
                     VALUES (%s, %s, %s, %s, %s)
                     ON DUPLICATE KEY UPDATE 
                     number=VALUES(`number`),
                     `updated`=VALUES(`updated`)"""
            
            self.cursor.executemany(sql, data_all)
            self.conn.commit()
            return True
            
        except Exception as e:
            print(f"插入地区数据错误: {e}")
            self.conn.rollback()
            return False
    
    def query_tv_list(self, page: int = 1, per_page: int = 10, title: str = '') -> Dict[str, Any]:
        """查询电视剧列表"""
        # 此方法主要用于兼容，实际查询在main.py中通过SQLAlchemy实现
        return {}
    
    def close(self):
        """关闭连接"""
        if self.cursor:
            self.cursor.close()
        if self.conn:
            self.conn.close()


class HiveStorage(StorageInterface):
    """Hive存储实现（未来扩展）"""
    
    def __init__(self, host: str = "localhost", port: int = 10000, 
                 database: str = "default", username: str = "hive"):
        """
        初始化Hive连接
        
        Args:
            host: HiveServer2主机
            port: HiveServer2端口
            database: 数据库名
            username: 用户名
        """
        # TODO: 实现Hive连接
        # from pyhive import hive
        # self.conn = hive.Connection(host=host, port=port, database=database, username=username)
        raise NotImplementedError("Hive存储功能待实现，请先使用MySQL存储")
    
    def insert_tv(self, data_list: List[Dict[str, Any]], index_start: int = 0) -> bool:
        """插入电视剧数据到Hive"""
        raise NotImplementedError("Hive存储功能待实现")
    
    def insert_tags(self, data_list: List[Dict[str, Any]]) -> bool:
        """插入标签统计数据到Hive"""
        raise NotImplementedError("Hive存储功能待实现")
    
    def insert_actors(self, data_list: List[Dict[str, Any]]) -> bool:
        """插入演员统计数据到Hive"""
        raise NotImplementedError("Hive存储功能待实现")
    
    def insert_areas(self, data_list: List[Dict[str, Any]]) -> bool:
        """插入地区统计数据到Hive"""
        raise NotImplementedError("Hive存储功能待实现")
    
    def query_tv_list(self, page: int = 1, per_page: int = 10, title: str = '') -> Dict[str, Any]:
        """查询电视剧列表"""
        raise NotImplementedError("Hive存储功能待实现")
    
    def close(self):
        """关闭连接"""
        pass


def get_storage(storage_type: str = "mysql", **kwargs) -> StorageInterface:
    """
    获取存储实例（工厂方法）
    
    Args:
        storage_type: 存储类型 ('mysql' 或 'hive')
        **kwargs: 存储配置参数
        
    Returns:
        存储接口实例
    """
    if storage_type.lower() == "mysql":
        return MySQLStorage(**kwargs)
    elif storage_type.lower() == "hive":
        return HiveStorage(**kwargs)
    else:
        raise ValueError(f"不支持的存储类型: {storage_type}")


if __name__ == '__main__':
    # 测试MySQL存储
    storage = get_storage("mysql", host="127.0.0.1", user="root", 
                         password="root", database="py_tv")
    print("存储模块初始化成功")
    storage.close()


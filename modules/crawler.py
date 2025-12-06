# -*- coding: utf-8 -*-
"""
爬虫模块
功能：从哔哩哔哩API爬取热播电视剧数据
"""

import json
import time
import requests
from bs4 import BeautifulSoup
from typing import List, Dict, Any, Optional
from modules.data_cleaning import DataCleaning
from modules.data_storage import get_storage, StorageInterface


class BilibiliCrawler:
    """哔哩哔哩爬虫类"""
    
    def __init__(self, storage_type: str = "mysql", storage_config: Dict[str, Any] = None):
        """
        初始化爬虫
        
        Args:
            storage_type: 存储类型 ('mysql' 或 'hive')
            storage_config: 存储配置字典
        """
        self.cleaning = DataCleaning()
        
        # 初始化存储
        if storage_config is None:
            storage_config = {
                'host': '127.0.0.1',
                'user': 'root',
                'password': 'root',
                'database': 'py_tv'
            }
        
        self.storage = get_storage(storage_type, **storage_config)
        self.script_key = "window.__INITIAL_STATE__="
    
    def crawl_page(self, page: int, size: int = 30) -> bool:
        """
        爬取单页数据
        
        Args:
            page: 页码
            size: 每页数量
            
        Returns:
            是否成功
        """
        try:
            # 构建请求参数
            params = {
                "st": "5",
                "order": "2",  # 按播放量排序
                "area": "-1",
                "style_id": "-1",
                "release_date": "-1",
                "season_status": "-1",
                "sort": "0",
                "page": str(page),
                "season_type": "5",
                "pagesize": str(size),
                "type": "1"
            }
            
            req_url = "https://api.bilibili.com/pgc/season/index/result"
            headers = {
                "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/95.0.4638.69 Safari/537.36"
            }
            
            # 发送请求
            response = requests.get(req_url, params=params, verify=True, headers=headers)
            
            if response.status_code != 200:
                print(f"请求失败: {response.status_code}")
                return False
            
            print(f"第 {page} 页请求成功")
            
            # 解析响应
            data_list = response.json().get('data', {}).get('list', [])
            if not data_list:
                print(f"第 {page} 页无数据")
                return False
            
            # 处理数据
            cache = []
            for item in data_list:
                media_id = item.get('media_id')
                order = item.get('order', 0)
                
                # 保存排序信息
                cache.append({media_id: order})
                
                # 获取详细信息
                detail_info = self._get_detail_info(media_id)
                if detail_info:
                    cache.append(detail_info)
            
            # 数据清洗（可选，因为原始数据可能已经比较干净）
            # cleaned_cache = self.cleaning.filter_invalid_data(cache)
            
            # 存储数据
            index_start = (page - 1) * size
            success = self.storage.insert_tv(cache, index_start)
            if success:
                self.storage.insert_tags(cache)
                self.storage.insert_actors(cache)
                self.storage.insert_areas(cache)
                print(f"第 {page} 页数据存储成功")
            else:
                print(f"第 {page} 页数据存储失败")
            
            return success
            
        except Exception as e:
            print(f"爬取第 {page} 页时出错: {e}")
            return False
    
    def _get_detail_info(self, media_id: int) -> Optional[Dict[str, Any]]:
        """
        获取单个媒体的详细信息
        
        Args:
            media_id: 媒体ID
            
        Returns:
            详细信息字典
        """
        try:
            # 遵守爬虫礼仪，等待1秒
            time.sleep(1)
            
            req_url = f"https://www.bilibili.com/bangumi/media/md{media_id}"
            headers = {
                "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/95.0.4638.69 Safari/537.36"
            }
            
            html = requests.get(req_url, headers=headers)
            html.encoding = html.apparent_encoding
            soup = BeautifulSoup(html.content, "html.parser")
            
            # 解析页面
            json_str = self._parse_page(soup)
            if not json_str:
                return None
            
            data = json.loads(json_str)
            return data.get('mediaInfo')
            
        except Exception as e:
            print(f"获取媒体 {media_id} 详情时出错: {e}")
            return None
    
    def _parse_page(self, soup: BeautifulSoup) -> Optional[str]:
        """
        解析HTML页面，提取JSON数据
        
        Args:
            soup: BeautifulSoup对象
            
        Returns:
            JSON字符串
        """
        try:
            script_tags = soup.find_all('script')
            
            for script in script_tags:
                for child in script.children:
                    if not hasattr(child, 'string'):
                        continue
                    
                    child_data = child.string
                    if child_data and child_data.strip().startswith(self.script_key):
                        # 清理字符串
                        cleaned = self._clean_json_str(child_data.strip())
                        return cleaned
            
            return None
            
        except Exception as e:
            print(f"解析页面时出错: {e}")
            return None
    
    def _clean_json_str(self, s: str) -> str:
        """
        清理JSON字符串
        
        Args:
            s: 原始字符串
            
        Returns:
            清理后的JSON字符串
        """
        # 删除开头的标记
        s = s.replace(self.script_key, "", 1)
        
        # 找到第一个 { 和最后一个 }
        start_index = s.find('{')
        if start_index == -1:
            return ""
        
        # 从第一个 { 开始，找到匹配的 }
        kh = 0
        end_index = -1
        
        for i in range(start_index, len(s)):
            if s[i] == '{':
                kh += 1
            elif s[i] == '}':
                kh -= 1
                if kh == 0:
                    end_index = i + 1
                    break
        
        if end_index == -1:
            return ""
        
        return s[start_index:end_index]
    
    def crawl_batch(self, start_page: int = 1, end_page: int = 10, 
                    size: int = 30, delay: float = 1.0) -> Dict[str, Any]:
        """
        批量爬取数据
        
        Args:
            start_page: 起始页码
            end_page: 结束页码
            size: 每页数量
            delay: 每页之间的延迟（秒）
            
        Returns:
            爬取统计信息
        """
        stats = {
            'total_pages': end_page - start_page + 1,
            'success_pages': 0,
            'failed_pages': 0,
            'total_items': 0
        }
        
        print(f"开始爬取，从第 {start_page} 页到第 {end_page} 页，每页 {size} 条")
        
        for page in range(start_page, end_page + 1):
            print(f"\n正在爬取第 {page} 页...")
            
            success = self.crawl_page(page, size)
            
            if success:
                stats['success_pages'] += 1
                stats['total_items'] += size
            else:
                stats['failed_pages'] += 1
            
            # 延迟
            if page < end_page:
                time.sleep(delay)
        
        print(f"\n爬取完成！成功: {stats['success_pages']} 页，失败: {stats['failed_pages']} 页")
        
        return stats
    
    def close(self):
        """关闭连接"""
        if self.storage:
            self.storage.close()


def crawl_data(start_page: int = 1, end_page: int = 10, size: int = 30,
               storage_type: str = "mysql", storage_config: Dict[str, Any] = None):
    """
    爬取数据的便捷函数
    
    Args:
        start_page: 起始页码
        end_page: 结束页码
        size: 每页数量
        storage_type: 存储类型
        storage_config: 存储配置
    """
    crawler = BilibiliCrawler(storage_type, storage_config)
    try:
        stats = crawler.crawl_batch(start_page, end_page, size)
        return stats
    finally:
        crawler.close()


if __name__ == '__main__':
    # 测试爬虫
    crawler = BilibiliCrawler()
    try:
        # 爬取前3页作为测试
        stats = crawler.crawl_batch(1, 3, 30)
        print(f"爬取统计: {stats}")
    finally:
        crawler.close()


# -*- coding: utf-8 -*-
"""
数据清洗过滤模块
功能：对爬取的原始数据进行清洗、过滤和标准化处理
"""

import re
from typing import Dict, List, Any, Optional
from datetime import datetime


class DataCleaning:
    """数据清洗和过滤类"""
    
    def __init__(self):
        """初始化数据清洗器"""
        pass
    
    def clean_tv_data(self, raw_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        清洗单个电视剧数据
        
        Args:
            raw_data: 原始爬取的数据字典
            
        Returns:
            清洗后的数据字典，如果数据无效则返回None
        """
        try:
            cleaned_data = {}
            
            # 1. 基本信息清洗
            cleaned_data['id'] = str(raw_data.get('media_id', ''))
            cleaned_data['media_id'] = int(raw_data.get('media_id', 0))
            cleaned_data['title'] = self._clean_text(raw_data.get('title', ''))
            
            # 2. 演员信息清洗
            actors = raw_data.get('actors', '')
            cleaned_data['actor'] = self._clean_actors(actors)
            
            # 3. 标签信息清洗
            styles = raw_data.get('styles', [])
            cleaned_data['tags'] = self._clean_tags(styles)
            
            # 4. 播放量清洗和标准化
            number = raw_data.get('number', '0')
            cleaned_data['number'] = self._standardize_number(number)
            
            # 5. 评分信息清洗
            rating = raw_data.get('rating', {})
            cleaned_data['rate_count'] = int(rating.get('count', 0))
            cleaned_data['rate_source'] = float(rating.get('score', 0.0))
            
            # 6. 排序信息
            cleaned_data['orders'] = int(raw_data.get('orders', 0))
            
            # 7. 时间戳
            cleaned_data['created'] = datetime.now()
            cleaned_data['updated'] = datetime.now()
            
            # 8. 数据有效性验证
            if not self._validate_data(cleaned_data):
                return None
            
            return cleaned_data
            
        except Exception as e:
            print(f"数据清洗错误: {e}, 原始数据: {raw_data}")
            return None
    
    def _clean_text(self, text: str) -> str:
        """
        清洗文本数据
        
        Args:
            text: 原始文本
            
        Returns:
            清洗后的文本
        """
        if not text:
            return ''
        
        # 移除多余空格
        text = ' '.join(text.split())
        # 移除特殊字符（保留中文、英文、数字、常用标点）
        text = re.sub(r'[^\w\s\u4e00-\u9fff，。！？、；：""''（）【】]', '', text)
        return text.strip()
    
    def _clean_actors(self, actors: str) -> str:
        """
        清洗演员信息
        
        Args:
            actors: 原始演员字符串（可能包含换行符）
            
        Returns:
            清洗后的演员字符串
        """
        if not actors:
            return ''
        
        # 按换行符分割
        actor_list = [actor.strip() for actor in actors.split('\n') if actor.strip()]
        # 去重
        actor_list = list(dict.fromkeys(actor_list))
        # 重新组合
        return '\n'.join(actor_list)
    
    def _clean_tags(self, styles: List[Dict]) -> str:
        """
        清洗标签信息
        
        Args:
            styles: 标签列表
            
        Returns:
            逗号分隔的标签字符串
        """
        if not styles:
            return ''
        
        tag_names = [style.get('name', '').strip() for style in styles if style.get('name')]
        # 去重
        tag_names = list(dict.fromkeys(tag_names))
        return ', '.join(tag_names)
    
    def _standardize_number(self, number: Any) -> str:
        """
        标准化播放量数据
        
        Args:
            number: 原始播放量（可能是字符串或数字）
            
        Returns:
            标准化后的播放量字符串（如：'800万次播放'）
        """
        if not number:
            return '0'
        
        # 如果已经是字符串格式（如"800万次播放"），直接返回
        if isinstance(number, str):
            if '万次播放' in number or '亿次播放' in number:
                return number
            # 尝试转换为数字
            try:
                num = float(number)
                if num >= 10000:
                    return f"{num/10000:.1f}万次播放"
                else:
                    return f"{num}次播放"
            except:
                return str(number)
        
        # 如果是数字，转换为标准格式
        if isinstance(number, (int, float)):
            if number >= 100000000:
                return f"{number/100000000:.1f}亿次播放"
            elif number >= 10000:
                return f"{number/10000:.1f}万次播放"
            else:
                return f"{number}次播放"
        
        return str(number)
    
    def _validate_data(self, data: Dict[str, Any]) -> bool:
        """
        验证数据有效性
        
        Args:
            data: 清洗后的数据
            
        Returns:
            数据是否有效
        """
        # 必须有media_id和title
        if not data.get('media_id') or not data.get('title'):
            return False
        
        # 播放量必须有效
        if not data.get('number'):
            return False
        
        # 评分必须在合理范围内（0-10）
        rate_source = data.get('rate_source', 0)
        if rate_source < 0 or rate_source > 10:
            return False
        
        return True
    
    def filter_invalid_data(self, data_list: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        批量过滤无效数据
        
        Args:
            data_list: 数据列表
            
        Returns:
            过滤后的有效数据列表
        """
        valid_data = []
        for data in data_list:
            cleaned = self.clean_tv_data(data)
            if cleaned:
                valid_data.append(cleaned)
        return valid_data
    
    def fill_missing_values(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        填充缺失值
        
        Args:
            data: 数据字典
            
        Returns:
            填充后的数据字典
        """
        # 默认值
        defaults = {
            'actor': '',
            'tags': '',
            'number': '0',
            'rate_count': 0,
            'rate_source': 0.0,
            'orders': 0
        }
        
        for key, default_value in defaults.items():
            if key not in data or data[key] is None:
                data[key] = default_value
        
        return data


def clean_batch_data(raw_data_list: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    批量清洗数据（便捷函数）
    
    Args:
        raw_data_list: 原始数据列表
        
    Returns:
        清洗后的数据列表
    """
    cleaner = DataCleaning()
    return cleaner.filter_invalid_data(raw_data_list)


if __name__ == '__main__':
    # 测试数据清洗
    test_data = {
        'media_id': 12345,
        'title': '测试电视剧  ',
        'actors': '演员1\n演员2\n\n演员1',
        'styles': [{'name': '悬疑'}, {'name': '剧情'}],
        'number': '800万次播放',
        'rating': {'count': 120, 'score': 8.5},
        'orders': 100
    }
    
    cleaner = DataCleaning()
    cleaned = cleaner.clean_tv_data(test_data)
    print("清洗后的数据:", cleaned)


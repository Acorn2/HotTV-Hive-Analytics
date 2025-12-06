# -*- coding: utf-8 -*-
import json
import time
import urllib.parse
import requests
from bs4 import BeautifulSoup
from db import InsertTV,insertTag,insertActor,insertArea
from datetime import datetime

scriptKey = "window.__INITIAL_STATE__="

def spider(page,size):
    uv = {
        "st": "5",  # 未知 应该是 电视，电影这些的
        "order": "2",  # 顺序 0 更新时间 1 弹幕数量 2 播放数量 3 追剧人数  4 评分
        "area": "-1",  # 地区
        "style_id": "-1",  # 风格
        "release_date": "-1",  # 时间
        "season_status": "-1",  # 状态
        "sort": "0",  # 排序 0 降序，1 升序
        "page": str(page),  # 状态
        "season_type": "5",  # 未知
        "pagesize": str(size),  # 未知
        "type": "1"  # 未知
    }
    # uv = {
    #     "season_version": "-1",
    #     "spoken_language_type": "-1",
    #     "area": "-1",
    #     "is_finish": "-1",
    #     "copyright": "-1",
    #     "season_status": "-1",
    #     "season_month": "-1",
    #     "year": "-1",
    #     "style_id": "-1",
    #     "order": "3",
    #     "st": "1",
    #     "sort": "0",
    #     "page":  str(page),
    #     "season_type": "1",
    #     "pagesize": str(size),
    #     "type": "1",
    #
    # }
    reqUrl = "https://api.bilibili.com/pgc/season/index/result"
    head = {  # 模拟浏览器头部信息，向服务器发送消息
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/95.0.4638.69 Safari/537.36"}
    response = requests.get(reqUrl, params=uv, verify=True, headers=head)

    if response.status_code == 200:
        print("请求成功")  # 打印返回的 JSON 数据
    else:
        print("请求失败:", response.status_code)

    cache = []
    list = response.json()['data']['list']
    print(list)
    for v in list:
        print(v)
        cache.append({v['media_id']: v['order']})
        domInfo = GetDomInfoT(v['media_id'])
        if domInfo != None:
            data = json.loads(domInfo)
            cache.append(data['mediaInfo'])


    InsertTV(cache,(page-1)*size)
    insertTag(cache)
    insertActor(cache)
    insertArea(cache)

def GetDomInfoT(mediaID):
    time.sleep(1)
    domStr = reqDom(mediaID)
    domInfo = parse(domStr)
    return domInfo


def reqDom(mediaID):
    reqUrl = "https://www.bilibili.com/bangumi/media/md"+str(mediaID)
    head = {  # 模拟浏览器头部信息，向服务器发送消息
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/95.0.4638.69 Safari/537.36"}
    html = requests.get(reqUrl, headers=head)
    html.encoding = html.apparent_encoding
    soup = BeautifulSoup(html.content, "html.parser")
    return soup


def parse(soup):
    str = find_data(soup)
    jStr = clean_str(str, scriptKey)
    return jStr

def clean_str(s, key):
    # 删除开头的标记
    s = s.replace("window.__INITIAL_STATE__=", "", 1)

    # 用来计数的花括号深度
    kh = 0
    # 记录开始和结束索引
    start_index = -1
    end_index = -1

    # 遍历字符串
    for i, c in enumerate(s):
        if c == '{':
            kh += 1
            if start_index < 0:
                start_index = i
        elif c == '}':
            kh -= 1
            if kh == 0:
                end_index = i + 1
                break

    # 返回清理后的字符串
    return s[start_index:end_index]


def find_data(soup):

    # 查找所有的<script>标签
    script_tags = soup.find_all('script')

    for script in script_tags:
        # 查找<script>标签中的文本内容
        for child in script.children:
            child_data = child.string.strip()
            if child_data and child_data.startswith("window.__INITIAL_STATE__="):
                return child_data

    # 如果没有找到对应的键，返回错误信息
    return ""


if __name__ == '__main__':
    # 每页数量
    pagesize = 30
    page = 8888
    print("开始执行，每页"+str(pagesize)+"条，总共"+str(page)+"页")
    for index in range(page):
        print("当前页数："+str(index+1))
        spider(index+1,pagesize)
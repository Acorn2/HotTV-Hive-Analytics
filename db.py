# -*- coding: utf-8 -*-
from datetime import datetime
from collections import defaultdict

import mysql.connector
# 建立数据库连接
conn = mysql.connector.connect(
    host="127.0.0.1",
    user="root",
    password="root",
    database="py_tv"
)

def InsertTV(cache,indexStart):
    dataAll = []
    keyValue = {}
    for index, item in enumerate(cache):
        dataLine = ()
        if index % 2 == 0:
            keyValue = cache[index]
        else:
            try:
                indexStart = indexStart + 1
                data = cache[index]['styles']
                names = [item['name'] for item in data]
                result = ', '.join(names)
                value = keyValue[cache[index]['media_id']]
                dataLine += (str(cache[index]['media_id']),)
                dataLine += (cache[index]['media_id'],)
                dataLine += (cache[index]['title'],)
                dataLine += (cache[index]['actors'],)
                dataLine += (result,)
                dataLine += (indexStart,)
                dataLine += (value,)
                dataLine += (cache[index]['rating']['count'],)
                dataLine += (cache[index]['rating']['score'],)
                dataLine += (datetime.now(),)
                dataAll.append(dataLine)
            except Exception as e:
                print("=====================================================")
                print(e)

    # 创建游标对象
    cursor = conn.cursor()

    # 准备 SQL 语句
    sql = "INSERT INTO tv (id, media_id, title, actor, tags, `orders`, number, rate_count, rate_source,updated) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)" \
          " on duplicate key update `tags`=VALUES(`tags`), `orders`= VALUES(`orders`), `number` = VALUES(`number`),`rate_count` = VALUES(`rate_count`),`rate_source` = VALUES(`rate_source`),`updated` = VALUES(`updated`)"

    # 执行插入操作
    try:
        cursor.executemany(sql, dataAll)
    except Exception as e:
        print(sql)
        print(dataAll)
        print(e)

    # 提交事务
    conn.commit()



def insertTag(cache):
    # 创建游标对象
    cursor = conn.cursor()
    tag_map = defaultdict(list)

    for index, item in enumerate(cache):

        if index % 2 == 0:
            continue
        # 遍历每个条目的样式
        for style in item['styles']:
            # 获取标签名称
            tag_name = style['name']
            # 获取标签ID
            tag_id = style['id']
            # 检查字典中是否已经存在该标签名称
            if tag_name not in tag_map:
                # 如果不存在，创建一个新的tvdbs.Tags对象
                tag = {
                    'TagID': tag_id,
                    'TagName': tag_name,
                    'TagNumber': 1,
                }
                # 将新标签添加到字典中
                tag_map[tag_name].append(tag)
            else:
                # 如果存在，增加标签数量
                tag_map[tag_name][0]['TagNumber'] += 1

    # 定义SQL查询语句
    query = "SELECT `id`, `tag_number` FROM `tv_tags`"
    # 执行查询
    cursor.execute(query)
    # 获取查询结果
    results = cursor.fetchall()
    # 创建一个字典来存储结果
    tag_number_dict = {}

    # 遍历结果并将它们存入字典
    for row in results:
        tag_id = row[0]
        tag_number = row[1]
        tag_number_dict[tag_id] = tag_number

    # 将字典转换为列表
    dataAll = []
    for tag_list in tag_map.values():
        dataLine = ()
        tag_id = tag_list[0]['TagID']
        dataLine += (str(tag_id),)
        dataLine += (tag_id,)
        dataLine += (tag_list[0]['TagName'],)
        if str(tag_id) in tag_number_dict:
            dataLine += (tag_list[0]['TagNumber']+tag_number_dict[str(tag_id)],)
        else:
            dataLine += (tag_list[0]['TagNumber'],)
        dataLine += (datetime.now(),)
        dataAll.append(dataLine)



    # 准备 SQL 语句
    sql = "INSERT INTO tv_tags (id, tag_id, tag_name, tag_number, updated) VALUES (%s, %s, %s, %s, %s)" \
          "on duplicate key update tag_number=VALUES(`tag_number`),`updated`=VALUES(`updated`) "
    # 执行插入操作
    cursor.executemany(sql, dataAll)

    # 提交事务
    conn.commit()




def insertActor(cache):
    # 创建游标对象
    cursor = conn.cursor()

    actor_map = defaultdict(list)

    for index, item in enumerate(cache):
        if index % 2 == 0:
            continue
        # 获取演员列表
        actors_list = item['actors'].split('\n')
        # 遍历每个演员
        for actor in actors_list:
            # 清理演员名称
            actor = actor.strip()
            # 检查字典中是否已经存在该演员名称
            if actor not in actor_map:
                actor_obj = {
                    'Actor': actor,
                    'Number': 1,
                }
                actor_map[actor].append(actor_obj)
            else:
                # 如果存在，增加演员数量
                actor_map[actor][0]['Number'] += 1

    # 定义SQL查询语句
    query = "SELECT `id`, `number` FROM `tv_actor`"
    # 执行查询
    cursor.execute(query)
    # 获取查询结果
    results = cursor.fetchall()
    # 创建一个字典来存储结果
    number_dict = {}

    # 遍历结果并将它们存入字典
    for row in results:
        id = row[0]
        number = row[1]
        number_dict[id] = number
        # 将字典转换为列表
    dataAll = []
    for tag_list in actor_map.values():
        dataLine = ()
        actor = tag_list[0]['Actor']
        dataLine += (actor,)  # id 和 actor一样
        dataLine += (actor,)
        if actor in number_dict:
            dataLine += (tag_list[0]['Number'] + number_dict[actor],)
        else:
            dataLine += (tag_list[0]['Number'],)
        dataLine += (datetime.now(),)
        dataAll.append(dataLine)


    # 准备 SQL 语句
    sql = "INSERT INTO tv_actor (id, actor, number, updated) VALUES (%s, %s, %s, %s)" \
          "on duplicate key update number=VALUES(`number`),`updated`=VALUES(`updated`)"
    # 执行插入操作
    cursor.executemany(sql, dataAll)

    # 提交事务
    conn.commit()




def insertArea(cache):
    # 创建游标对象
    cursor = conn.cursor()
    # 创建游标对象
    cursor = conn.cursor()

    # 准备 SQL 语句
    sql = "INSERT INTO tv_areas (id, area_id, area, number, updated) VALUES (%s, %s, %s, %s, %s)" \
          "on duplicate key update number=VALUES(`number`),`updated`=VALUES(`updated`)"
    area_map = defaultdict(list)

    for index, item in enumerate(cache):
        if index % 2 == 0:
            continue
        # 获取演员列表
        areas_list = item['areas']
        # 遍历每个演员
        for area in areas_list:
            # 清理演员名称
            area_name = area['name']
            # 获取标签ID
            area_id = area['id']
            # 检查字典中是否已经存在该演员名称
            if area_name not in area_map:
                actor_obj = {
                    'ID': area_id,
                    'Name': area_name,
                    'Number': 1,
                }
                area_map[area_name].append(actor_obj)
            else:
                # 如果存在，增加演员数量
                area_map[area_name][0]['Number'] += 1

    # 定义SQL查询语句
    query = "SELECT `id`, `number` FROM `tv_areas`"
    # 执行查询
    cursor.execute(query)
    # 获取查询结果
    results = cursor.fetchall()
    # 创建一个字典来存储结果
    number_dict = {}
    # 遍历结果并将它们存入字典
    for row in results:
        id = row[0]
        number = row[1]
        number_dict[id] = number

    # 将字典转换为列表
    dataAll = []
    for tag_list in area_map.values():
        dataLine = ()
        id = tag_list[0]['ID']
        dataLine += (str(id),)
        dataLine += (tag_list[0]['ID'],)
        dataLine += (tag_list[0]['Name'],)
        if str(id) in number_dict:
            dataLine += (tag_list[0]['Number'] + number_dict[str(id)],)
        else:
            dataLine += (tag_list[0]['Number'],)
        dataLine += (datetime.now(),)
        dataAll.append(dataLine)

    # 执行插入操作
    cursor.executemany(sql, dataAll)

    # 提交事务
    conn.commit()



if __name__ == '__main__':
    InsertTV()
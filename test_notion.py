#!/usr/bin/env python3
"""测试 Notion API 连接"""

import os
import requests

NOTION_API_URL = 'https://api.notion.com/v1'
NOTION_VERSION = '2022-06-28'

def test_notion():
    notion_token = os.environ.get('NOTION_TOKEN')
    database_id = os.environ.get('NOTION_DATABASE_ID')

    print("=" * 60)
    print("Notion API 连接测试")
    print("=" * 60)
    print()
    print(f"Token (前10位): {notion_token[:10]}..." if notion_token else "Token: 未设置")
    print(f"Database ID: {database_id}")
    print()

    headers = {
        'Authorization': f'Bearer {notion_token}',
        'Content-Type': 'application/json',
        'Notion-Version': NOTION_VERSION
    }

    # 测试 1: 获取数据库信息
    print("测试 1: 获取数据库信息...")
    url = f'{NOTION_API_URL}/databases/{database_id}'
    response = requests.get(url, headers=headers)

    if response.status_code == 200:
        data = response.json()
        print(f"✅ 数据库找到: {data.get('title', [{}])[0].get('text', {}).get('content', 'N/A')}")
        print(f"   数据库类型: {data.get('object')}")
        print(f"   数据库属性:")
        for prop_name, prop_info in data.get('properties', {}).items():
            print(f"     - {prop_name}: {prop_info.get('type')}")
    else:
        print(f"❌ 获取数据库失败: {response.status_code}")
        print(f"   错误: {response.text}")

    print()

    # 测试 2: 查询数据库
    print("测试 2: 查询数据库...")
    url = f'{NOTION_API_URL}/databases/{database_id}/query'
    response = requests.post(url, headers=headers, json={})

    if response.status_code == 200:
        data = response.json()
        print(f"✅ 查询成功，当前有 {len(data.get('results', []))} 条记录")
    else:
        print(f"❌ 查询失败: {response.status_code}")
        print(f"   错误: {response.text}")

    print()

    # 测试 3: 列出可访问的数据库
    print("测试 3: 列出 Integration 可访问的所有数据库...")
    url = f'{NOTION_API_URL}/search'
    payload = {
        'filter': {
            'property': 'object',
            'value': 'database'
        }
    }
    response = requests.post(url, headers=headers, json=payload)

    if response.status_code == 200:
        data = response.json()
        databases = data.get('results', [])
        print(f"✅ 找到 {len(databases)} 个可访问的数据库:")
        for db in databases:
            db_id = db.get('id')
            title_list = db.get('title', [])
            if title_list and len(title_list) > 0:
                db_title = title_list[0].get('text', {}).get('content', '无标题')
            else:
                db_title = '无标题'
            print(f"   - {db_title}")
            print(f"     ID: {db_id}")
    else:
        print(f"❌ 搜索失败: {response.status_code}")
        print(f"   错误: {response.text}")

    print()
    print("=" * 60)

if __name__ == '__main__':
    test_notion()

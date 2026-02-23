#!/usr/bin/env python3
"""
创建 Notion 月度汇总数据库
"""

import os
import requests

NOTION_API_URL = 'https://api.notion.com/v1'
NOTION_VERSION = '2022-06-28'


def create_monthly_database(notion_token, parent_page_id):
    """创建月度汇总数据库"""

    url = f'{NOTION_API_URL}/databases'

    headers = {
        'Authorization': f'Bearer {notion_token}',
        'Content-Type': 'application/json',
        'Notion-Version': NOTION_VERSION
    }

    # 数据库属性定义
    properties = {
        '月份': {'title': {}},  # 标题字段
        '跑步总距离': {'number': {'format': 'kilometer'}},
        '跑步目标': {'number': {'format': 'kilometer'}},
        '跑步达成率': {
            'formula': {
                'expression': 'if(prop("跑步目标") == 0, 0, round(prop("跑步总距离") / prop("跑步目标") * 100)) / 100'
            }
        },
        '跑步进度条': {
            'formula': {
                'expression': 'if(prop("跑步目标") == 0, "—", format(round(prop("跑步总距离") / prop("跑步目标") * 100)) + "%")'
            }
        },
        '平均体重': {'number': {'format': 'number'}},
        '减脂进度': {
            'formula': {
                'expression': 'if(empty(prop("平均体重")), "—", format(round(prop("平均体重"))) + "斤")'
            }
        },
        '感情经营次数': {'number': {'format': 'number'}},
        '身体重塑次数': {'number': {'format': 'number'}},
        '财富增长次数': {'number': {'format': 'number'}},
        '形象管理次数': {'number': {'format': 'number'}},
        '总完成任务': {'number': {'format': 'number'}},
        '状态': {
            'select': {
                'options': [
                    {'name': '进行中', 'color': 'blue'},
                    {'name': '已完成', 'color': 'green'},
                    {'name': '未开始', 'color': 'gray'}
                ]
            }
        }
    }

    payload = {
        'parent': {'page_id': parent_page_id},
        'title': [{'type': 'text', 'text': {'content': '📊 月度汇总'}}],
        'properties': properties
    }

    response = requests.post(url, headers=headers, json=payload)

    if response.status_code == 200:
        data = response.json()
        print("✅ 月度汇总数据库创建成功!")
        print(f"   数据库 ID: {data['id']}")
        print(f"   数据库 URL: {data['url']}")
        return data['id']
    else:
        print(f"❌ 创建失败: {response.status_code}")
        print(f"   错误: {response.text}")
        return None


def list_accessible_pages(notion_token):
    """列出可访问的页面"""

    url = f'{NOTION_API_URL}/search'
    headers = {
        'Authorization': f'Bearer {notion_token}',
        'Content-Type': 'application/json',
        'Notion-Version': NOTION_VERSION
    }

    payload = {
        'filter': {'property': 'object', 'value': 'page'},
        'page_size': 20
    }

    response = requests.post(url, headers=headers, json=payload)

    if response.status_code == 200:
        data = response.json()
        pages = data.get('results', [])

        print("可访问的页面:")
        for i, page in enumerate(pages, 1):
            title_list = page.get('properties', {}).get('title', {}).get('title', [])
            if title_list:
                title = title_list[0].get('text', {}).get('content', '无标题')
            else:
                title = '无标题'
            print(f"  {i}. {title}")
            print(f"     ID: {page['id']}")

        return pages
    else:
        print(f"❌ 搜索失败: {response.status_code}")
        return []


def main():
    print("=" * 60)
    print("Notion 月度汇总数据库创建工具")
    print("=" * 60)
    print()

    notion_token = os.environ.get('NOTION_TOKEN')

    if not notion_token:
        print("错误: 请设置 NOTION_TOKEN 环境变量")
        return

    # 列出可访问的页面
    print("步骤 1: 获取可访问的页面...")
    pages = list_accessible_pages(notion_token)

    if not pages:
        print("未找到可访问的页面")
        return

    print()
    parent_page_id = input("请输入要在哪个页面下创建数据库（输入页面 ID 或序号）: ").strip()

    # 如果输入的是序号
    if parent_page_id.isdigit():
        idx = int(parent_page_id) - 1
        if 0 <= idx < len(pages):
            parent_page_id = pages[idx]['id']
        else:
            print("无效的序号")
            return

    print()
    print("步骤 2: 创建月度汇总数据库...")

    database_id = create_monthly_database(notion_token, parent_page_id)

    if database_id:
        print()
        print("=" * 60)
        print("下一步:")
        print("1. 将此数据库 ID 添加到 GitHub Secrets:")
        print(f"   NOTION_MONTHLY_DB_ID={database_id}")
        print("2. 重新运行同步脚本，将自动更新月度汇总")
        print("=" * 60)


if __name__ == '__main__':
    main()

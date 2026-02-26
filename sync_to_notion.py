#!/usr/bin/env python3
"""
Google Tasks → Notion 自动同步脚本
将过去 24 小时内完成的 Google Tasks 同步到 Notion 数据库
"""

import os
import re
import json
from datetime import datetime, timedelta
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
import requests

# ===== 配置 =====
SCOPES = ['https://www.googleapis.com/auth/tasks.readonly']
NOTION_API_URL = 'https://api.notion.com/v1'
NOTION_VERSION = '2022-06-28'

# 分类关键词映射
CATEGORY_KEYWORDS = {
    '❤️ 感情经营': ['徐翠丽', '沟通', '约会', '感情', '恋爱', '关系'],
    '🏋️ 身体重塑': ['跑步', '手臂', '训练', '健身', '运动', '锻炼', '游泳', '力量'],
    '📈 财富增长': ['股票', '投资', 'AI', '财富', '理财', '副业', '赚钱', '财务'],
    '✨ 形象管理': ['护肤', '防晒', '祛斑', '形象', '美妆', '护肤', '美容', '时尚']
}


def get_google_tasks_credentials():
    """获取 Google API 凭证"""
    client_id = os.environ.get('G_CLIENT_ID')
    client_secret = os.environ.get('G_CLIENT_SECRET')
    refresh_token = os.environ.get('G_REFRESH_TOKEN')

    if not all([client_id, client_secret, refresh_token]):
        raise ValueError("缺少必要的环境变量: G_CLIENT_ID, G_CLIENT_SECRET, G_REFRESH_TOKEN")

    # 创建凭证对象
    credentials = Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri='https://oauth2.googleapis.com/token',
        client_id=client_id,
        client_secret=client_secret,
        scopes=SCOPES
    )

    # 刷新 token
    credentials.refresh(Request())
    return credentials


def get_completed_tasks(credentials):
    """获取过去 24 小时内完成的任务"""
    # 构建 API URL
    url = 'https://tasks.googleapis.com/tasks/v1/users/@me/lists'

    headers = {
        'Authorization': f'Bearer {credentials.token}'
    }

    # 获取所有任务列表
    response = requests.get(url, headers=headers)
    response.raise_for_status()
    task_lists = response.json().get('items', [])

    completed_tasks = []
    time_threshold = datetime.utcnow() - timedelta(hours=24)

    # 遍历每个任务列表
    for task_list in task_lists:
        list_id = task_list['id']
        tasks_url = f'https://tasks.googleapis.com/tasks/v1/lists/{list_id}/tasks'

        params = {
            'showCompleted': 'true',
            'showHidden': 'true',
            'maxResults': 100
        }

        response = requests.get(tasks_url, headers=headers, params=params)
        response.raise_for_status()
        tasks = response.json().get('items', [])

        # 筛选过去 24 小时内完成的任务
        for task in tasks:
            if task.get('status') == 'completed':
                completed_time_str = task.get('completed')
                if completed_time_str:
                    # 解析 ISO 8601 格式时间
                    completed_time = datetime.fromisoformat(completed_time_str.replace('Z', '+00:00'))
                    # 移除时区信息以便比较
                    completed_time_naive = completed_time.replace(tzinfo=None)

                    if completed_time_naive > time_threshold:
                        completed_tasks.append({
                            'id': task['id'],
                            'title': task['title'],
                            'completed': completed_time_naive.isoformat(),
                            'notes': task.get('notes', '')
                        })

    return completed_tasks


def extract_value(text, pattern, default=None):
    """从文本中提取数字"""
    match = re.search(pattern, text)
    if match:
        return float(match.group(1))
    return default


def categorize_task(title):
    """根据标题关键词分类任务"""
    for category, keywords in CATEGORY_KEYWORDS.items():
        for keyword in keywords:
            if keyword in title:
                return category
    return None  # 未分类


def parse_task(task):
    """解析任务数据"""
    title = task['title']
    notes = task.get('notes', '')
    full_text = f"{title} {notes}"

    # 提取跑步距离
    run_distance = extract_value(full_text, r'跑步.*?(\d+(?:\.\d+)?)', default=5 if '跑步' in full_text else None)

    # 提取体重
    weight = extract_value(full_text, r'体重.*?(\d+(?:\.\d+)?)')

    # 分类
    category = categorize_task(title)

    return {
        'title': title,
        'category': category,
        'value': run_distance,
        'weight': weight,
        'date': task['completed'],
        'gtask_id': task['id']
    }


def check_notion_page_exists(notion_token, database_id, gtask_id):
    """检查 Notion 中是否已存在该任务（去重）"""
    url = f'{NOTION_API_URL}/databases/{database_id}/query'

    headers = {
        'Authorization': f'Bearer {notion_token}',
        'Content-Type': 'application/json',
        'Notion-Version': NOTION_VERSION
    }

    payload = {
        'filter': {
            'property': 'GTask_ID',
            'rich_text': {
                'equals': gtask_id
            }
        }
    }

    try:
        response = requests.post(url, headers=headers, json=payload)
        response.raise_for_status()
        results = response.json().get('results', [])
        return len(results) > 0
    except requests.exceptions.HTTPError as e:
        # 如果字段不存在或其他错误，假设不存在，继续创建
        print(f"  ⚠️ 检查去重时出错: {e}，将继续创建")
        return False


def create_notion_page(notion_token, database_id, task_data):
    """在 Notion 数据库中创建新页面"""
    url = f'{NOTION_API_URL}/pages'

    headers = {
        'Authorization': f'Bearer {notion_token}',
        'Content-Type': 'application/json',
        'Notion-Version': NOTION_VERSION
    }

    # 构建页面属性
    properties = {
        'Name': {
            'title': [{'text': {'content': task_data['title']}}]
        },
        'Date': {
            'date': {'start': task_data['date']}
        },
        'GTask_ID': {
            'rich_text': [{'text': {'content': task_data['gtask_id']}}]
        }
    }

    # 添加可选字段
    if task_data['category']:
        properties['Category'] = {
            'select': {'name': task_data['category']}
        }

    if task_data['value'] is not None:
        properties['Value'] = {
            'number': task_data['value']
        }

    if task_data['weight'] is not None:
        properties['Weight'] = {
            'number': task_data['weight']
        }

    payload = {
        'parent': {'database_id': database_id},
        'properties': properties
    }

    response = requests.post(url, headers=headers, json=payload)

    if response.status_code != 200:
        print(f"  ❌ 创建失败: {response.status_code}")
        print(f"  错误详情: {response.text}")
        response.raise_for_status()

    return response.json()


def get_monthly_tasks(notion_token, database_id, year, month):
    """获取指定月份的所有任务"""
    url = f'{NOTION_API_URL}/databases/{database_id}/query'

    headers = {
        'Authorization': f'Bearer {notion_token}',
        'Content-Type': 'application/json',
        'Notion-Version': NOTION_VERSION
    }

    # 构建日期范围
    start_date = f"{year}-{month:02d}-01"
    if month == 12:
        end_date = f"{year + 1}-01-01"
    else:
        end_date = f"{year}-{month + 1:02d}-01"

    payload = {
        'filter': {
            'and': [
                {
                    'property': 'Date',
                    'date': {
                        'on_or_after': start_date
                    }
                },
                {
                    'property': 'Date',
                    'date': {
                        'before': end_date
                    }
                }
            ]
        },
        'page_size': 100
    }

    response = requests.post(url, headers=headers, json=payload)
    response.raise_for_status()

    return response.json().get('results', [])


def calculate_monthly_stats(tasks):
    """计算月度统计数据"""
    stats = {
        'total_distance': 0,
        'weights': [],
        'categories': {
            '❤️ 感情经营': 0,
            '🏋️ 身体重塑': 0,
            '📈 财富增长': 0,
            '✨ 形象管理': 0
        },
        'total_tasks': len(tasks)
    }

    for task in tasks:
        properties = task.get('properties', {})

        # 跑步距离
        value_prop = properties.get('Value', {})
        if value_prop.get('number'):
            stats['total_distance'] += value_prop['number']

        # 体重
        weight_prop = properties.get('Weight', {})
        if weight_prop.get('number'):
            stats['weights'].append(weight_prop['number'])

        # 分类
        category_prop = properties.get('Category', {})
        if category_prop.get('select'):
            category_name = category_prop['select']['name']
            if category_name in stats['categories']:
                stats['categories'][category_name] += 1

    # 计算平均体重
    stats['avg_weight'] = sum(stats['weights']) / len(stats['weights']) if stats['weights'] else None

    return stats


def get_database_properties(notion_token, database_id):
    """获取数据库的所有属性名"""
    url = f'{NOTION_API_URL}/databases/{database_id}'
    headers = {
        'Authorization': f'Bearer {notion_token}',
        'Notion-Version': NOTION_VERSION
    }

    response = requests.get(url, headers=headers)
    response.raise_for_status()
    return response.json().get('properties', {})


def find_property_by_keyword(properties, keyword, prop_type=None):
    """通过关键词查找属性名"""
    for prop_name, prop_info in properties.items():
        if keyword in prop_name:
            if prop_type is None or prop_info.get('type') == prop_type:
                return prop_name
    return None


def update_monthly_summary(notion_token, monthly_db_id, year, month, stats):
    """更新或创建月度汇总"""
    url = f'{NOTION_API_URL}/databases/{monthly_db_id}/query'

    headers = {
        'Authorization': f'Bearer {notion_token}',
        'Content-Type': 'application/json',
        'Notion-Version': NOTION_VERSION
    }

    month_title = f"{year}年{month}月"

    # 获取数据库属性
    db_properties = get_database_properties(notion_token, monthly_db_id)

    # 查找标题属性
    title_prop = None
    for prop_name, prop_info in db_properties.items():
        if prop_info.get('type') == 'title':
            title_prop = prop_name
            break

    # 查找是否已存在该月份的记录
    payload = {
        'filter': {
            'property': title_prop,
            'title': {
                'equals': month_title
            }
        }
    }

    response = requests.post(url, headers=headers, json=payload)
    response.raise_for_status()
    results = response.json().get('results', [])

    # 动态查找属性名
    prop_distance = find_property_by_keyword(db_properties, '跑步总距离', 'number')
    prop_target = find_property_by_keyword(db_properties, '跑步目标', 'number')
    prop_avg_weight = find_property_by_keyword(db_properties, '平均体重', 'number')
    prop_love = find_property_by_keyword(db_properties, '感情', 'number')
    prop_body = find_property_by_keyword(db_properties, '身体', 'number')
    prop_wealth = find_property_by_keyword(db_properties, '财富', 'number')
    prop_image = find_property_by_keyword(db_properties, '形象', 'number')
    prop_total = find_property_by_keyword(db_properties, '总完成', 'number')
    prop_status = find_property_by_keyword(db_properties, '状态', 'select')

    # 准备属性数据
    properties = {}

    if title_prop:
        properties[title_prop] = {'title': [{'text': {'content': month_title}}]}

    if prop_distance:
        properties[prop_distance] = {'number': stats['total_distance']}

    if prop_target:
        properties[prop_target] = {'number': 55}  # 每月55km目标

    if prop_love:
        properties[prop_love] = {'number': stats['categories']['❤️ 感情经营']}

    if prop_body:
        properties[prop_body] = {'number': stats['categories']['🏋️ 身体重塑']}

    if prop_wealth:
        properties[prop_wealth] = {'number': stats['categories']['📈 财富增长']}

    if prop_image:
        properties[prop_image] = {'number': stats['categories']['✨ 形象管理']}

    if prop_total:
        properties[prop_total] = {'number': stats['total_tasks']}

    if prop_status:
        properties[prop_status] = {'select': {'name': '进行中'}}

    if stats['avg_weight'] and prop_avg_weight:
        properties[prop_avg_weight] = {'number': round(stats['avg_weight'], 1)}

    if results:
        # 更新现有记录
        page_id = results[0]['id']
        update_url = f'{NOTION_API_URL}/pages/{page_id}'

        response = requests.patch(update_url, headers=headers, json={'properties': properties})
        response.raise_for_status()
        print(f"  ✅ 更新月度汇总: {month_title}")
    else:
        # 创建新记录
        create_url = f'{NOTION_API_URL}/pages'

        payload = {
            'parent': {'database_id': monthly_db_id},
            'properties': properties
        }

        response = requests.post(create_url, headers=headers, json=payload)
        response.raise_for_status()
        print(f"  ✅ 创建月度汇总: {month_title}")

    # 打印统计信息
    print(f"      跑步总距离: {stats['total_distance']}km / 55km")
    if stats['avg_weight']:
        print(f"      平均体重: {round(stats['avg_weight'], 1)}斤")
    print(f"      任务分类: 感情{stats['categories']['❤️ 感情经营']}次, "
          f"身体{stats['categories']['🏋️ 身体重塑']}次, "
          f"财富{stats['categories']['📈 财富增长']}次, "
          f"形象{stats['categories']['✨ 形象管理']}次")


def get_yearly_tasks(notion_token, database_id, year):
    """获取指定年份的所有任务"""
    url = f'{NOTION_API_URL}/databases/{database_id}/query'

    headers = {
        'Authorization': f'Bearer {notion_token}',
        'Content-Type': 'application/json',
        'Notion-Version': NOTION_VERSION
    }

    start_date = f"{year}-01-01"
    end_date = f"{year + 1}-01-01"

    payload = {
        'filter': {
            'and': [
                {
                    'property': 'Date',
                    'date': {
                        'on_or_after': start_date
                    }
                },
                {
                    'property': 'Date',
                    'date': {
                        'before': end_date
                    }
                }
            ]
        },
        'page_size': 100
    }

    all_results = []
    has_more = True
    start_cursor = None

    while has_more:
        if start_cursor:
            payload['start_cursor'] = start_cursor

        response = requests.post(url, headers=headers, json=payload)
        response.raise_for_status()
        data = response.json()

        all_results.extend(data.get('results', []))
        has_more = data.get('has_more', False)
        start_cursor = data.get('next_cursor')

    return all_results


def update_yearly_summary(notion_token, yearly_db_id, year, stats):
    """更新或创建年度汇总"""
    url = f'{NOTION_API_URL}/databases/{yearly_db_id}/query'

    headers = {
        'Authorization': f'Bearer {notion_token}',
        'Content-Type': 'application/json',
        'Notion-Version': NOTION_VERSION
    }

    year_title = f"{year}年"

    # 获取数据库属性
    db_properties = get_database_properties(notion_token, yearly_db_id)

    # 查找标题属性
    title_prop = None
    for prop_name, prop_info in db_properties.items():
        if prop_info.get('type') == 'title':
            title_prop = prop_name
            break

    # 查找是否已存在该年份的记录
    payload = {
        'filter': {
            'property': title_prop,
            'title': {
                'equals': year_title
            }
        }
    }

    response = requests.post(url, headers=headers, json=payload)
    response.raise_for_status()
    results = response.json().get('results', [])

    # 动态查找属性名
    prop_distance = find_property_by_keyword(db_properties, '跑步总距离', 'number')
    prop_target = find_property_by_keyword(db_properties, '跑步目标', 'number')
    prop_avg_weight = find_property_by_keyword(db_properties, '平均体重', 'number')
    prop_love = find_property_by_keyword(db_properties, '感情', 'number')
    prop_body = find_property_by_keyword(db_properties, '身体', 'number')
    prop_wealth = find_property_by_keyword(db_properties, '财富', 'number')
    prop_image = find_property_by_keyword(db_properties, '形象', 'number')
    prop_total = find_property_by_keyword(db_properties, '总完成', 'number')
    prop_status = find_property_by_keyword(db_properties, '状态', 'select')

    # 准备属性数据
    properties = {}

    if title_prop:
        properties[title_prop] = {'title': [{'text': {'content': year_title}}]}

    if prop_distance:
        properties[prop_distance] = {'number': stats['total_distance']}

    if prop_target:
        properties[prop_target] = {'number': 660}  # 全年660km目标

    if prop_love:
        properties[prop_love] = {'number': stats['categories']['❤️ 感情经营']}

    if prop_body:
        properties[prop_body] = {'number': stats['categories']['🏋️ 身体重塑']}

    if prop_wealth:
        properties[prop_wealth] = {'number': stats['categories']['📈 财富增长']}

    if prop_image:
        properties[prop_image] = {'number': stats['categories']['✨ 形象管理']}

    if prop_total:
        properties[prop_total] = {'number': stats['total_tasks']}

    if prop_status:
        properties[prop_status] = {'select': {'name': '进行中'}}

    if stats['avg_weight'] and prop_avg_weight:
        properties[prop_avg_weight] = {'number': round(stats['avg_weight'], 1)}

    if results:
        # 更新现有记录
        page_id = results[0]['id']
        update_url = f'{NOTION_API_URL}/pages/{page_id}'

        response = requests.patch(update_url, headers=headers, json={'properties': properties})
        response.raise_for_status()
        print(f"  ✅ 更新年度汇总: {year_title}")
    else:
        # 创建新记录
        create_url = f'{NOTION_API_URL}/pages'

        payload = {
            'parent': {'database_id': yearly_db_id},
            'properties': properties
        }

        response = requests.post(create_url, headers=headers, json=payload)
        response.raise_for_status()
        print(f"  ✅ 创建年度汇总: {year_title}")

    # 打印统计信息
    print(f"      跑步总距离: {stats['total_distance']}km / 660km ({round(stats['total_distance']/660*100, 1)}%)")
    if stats['avg_weight']:
        print(f"      平均体重: {round(stats['avg_weight'], 1)}斤 (目标130斤)")
    print(f"      任务分类: 感情{stats['categories']['❤️ 感情经营']}次, "
          f"身体{stats['categories']['🏋️ 身体重塑']}次, "
          f"财富{stats['categories']['📈 财富增长']}次, "
          f"形象{stats['categories']['✨ 形象管理']}次")
    print(f"      总完成任务: {stats['total_tasks']}个")


def main():
    """主流程"""
    print("=" * 60)
    print("Google Tasks → Notion 同步脚本")
    print("=" * 60)
    print()

    # 获取环境变量
    notion_token = os.environ.get('NOTION_TOKEN')
    notion_database_id = os.environ.get('NOTION_DATABASE_ID')
    notion_monthly_db_id = os.environ.get('NOTION_MONTHLY_DB_ID')
    notion_yearly_db_id = os.environ.get('NOTION_YEARLY_DB_ID')

    if not notion_token or not notion_database_id:
        raise ValueError("缺少必要的环境变量: NOTION_TOKEN, NOTION_DATABASE_ID")

    try:
        print("步骤 1: 获取 Google API 凭证...")
        credentials = get_google_tasks_credentials()
        print("✅ 凭证获取成功")
        print()

        print("步骤 2: 获取过去 24 小时已完成的任务...")
        tasks = get_completed_tasks(credentials)
        print(f"✅ 找到 {len(tasks)} 个已完成的任务")
        print()

        if not tasks:
            print("没有需要同步的任务，跳过同步步骤")
            synced_count = 0
            skipped_count = 0
        else:
            print("步骤 3: 解析并同步到 Notion...")
            synced_count = 0
            skipped_count = 0

            for task in tasks:
                parsed_data = parse_task(task)

                # 检查是否已存在
                if check_notion_page_exists(notion_token, notion_database_id, parsed_data['gtask_id']):
                    print(f"  ⏭️  跳过（已存在）: {parsed_data['title']}")
                    skipped_count += 1
                    continue

                # 创建新页面
                create_notion_page(notion_token, notion_database_id, parsed_data)
                print(f"  ✅ 已同步: {parsed_data['title']}")
                if parsed_data['category']:
                    print(f"      分类: {parsed_data['category']}")
                if parsed_data['value'] is not None:
                    print(f"      数值: {parsed_data['value']}")
                if parsed_data['weight'] is not None:
                    print(f"      体重: {parsed_data['weight']}")
                synced_count += 1

        # 月度汇总
        if notion_monthly_db_id:
            print()
            print("步骤 4: 更新月度汇总...")
            now = datetime.now()
            monthly_tasks = get_monthly_tasks(notion_token, notion_database_id, now.year, now.month)
            stats = calculate_monthly_stats(monthly_tasks)
            update_monthly_summary(notion_token, notion_monthly_db_id, now.year, now.month, stats)

        # 年度汇总
        if notion_yearly_db_id:
            print()
            print("步骤 5: 更新年度汇总...")
            now = datetime.now()
            yearly_tasks = get_yearly_tasks(notion_token, notion_database_id, now.year)
            yearly_stats = calculate_monthly_stats(yearly_tasks)  # 使用相同的统计函数
            update_yearly_summary(notion_token, notion_yearly_db_id, now.year, yearly_stats)

        print()
        print("=" * 60)
        print("同步完成!")
        print(f"  ✅ 成功同步: {synced_count} 个任务")
        print(f"  ⏭️  跳过: {skipped_count} 个任务")
        print("=" * 60)

    except Exception as e:
        print()
        print(f"❌ 错误: {e}")
        import traceback
        traceback.print_exc()
        raise


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""
Google OAuth2 授权辅助脚本
用于获取 refresh_token，只需在本地运行一次
"""

import os
from google_auth_oauthlib.flow import Flow

# Google Tasks API 权限范围
SCOPES = ['https://www.googleapis.com/auth/tasks.readonly']
REDIRECT_URI = "http://localhost"

def main():
    print("=" * 60)
    print("Google OAuth2 授权辅助脚本")
    print("=" * 60)
    print()

    # 从环境变量获取客户端凭证
    client_id = os.environ.get('G_CLIENT_ID')
    client_secret = os.environ.get('G_CLIENT_SECRET')

    if not client_id or not client_secret:
        print("错误: 请设置以下环境变量:")
        print("  export G_CLIENT_ID='你的客户端ID'")
        print("  export G_CLIENT_SECRET='你的客户端密钥'")
        print()
        print("或者直接在下方输入:")
        client_id = input("请输入 Client ID: ").strip()
        client_secret = input("请输入 Client Secret: ").strip()

    if not client_id or not client_secret:
        print("错误: Client ID 和 Client Secret 不能为空")
        return

    # 创建客户端配置
    client_config = {
        "web": {
            "client_id": client_id,
            "client_secret": client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": [REDIRECT_URI]
        }
    }

    print()
    print("步骤 1: 正在生成授权 URL...")
    print()

    # 创建 OAuth 流程
    flow = Flow.from_client_config(client_config, SCOPES, redirect_uri=REDIRECT_URI)

    # 获取授权 URL
    auth_url, state = flow.authorization_url(
        access_type='offline',
        prompt='consent'
    )

    print("步骤 2: 请访问以下 URL 进行授权:")
    print()
    print(auth_url)
    print()
    print("提示: 在授权页面，请使用您的 Google 账号登录并授予 Google Tasks 访问权限")
    print()

    # 等待用户输入授权码
    print("步骤 3: 授权后，请从浏览器地址栏复制完整的回调 URL 并粘贴到下方")
    print("       (回调 URL 类似: http://localhost/?code=xxxxx&scope=xxxxx)")
    print()

    auth_response = input("请粘贴回调 URL: ").strip()

    if not auth_response:
        print("错误: 回调 URL 不能为空")
        return

    try:
        print()
        print("步骤 4: 正在交换令牌...")

        # 使用授权响应获取令牌
        flow.fetch_token(authorization_response=auth_response)

        # 获取 credentials
        credentials = flow.credentials

        print()
        print("=" * 60)
        print("✅ 授权成功!")
        print("=" * 60)
        print()
        print("您的 refresh_token 是:")
        print()
        print(f"  {credentials.refresh_token}")
        print()
        print("=" * 60)
        print()
        print("请将此 refresh_token 添加到 GitHub Secrets:")
        print("  仓库名称 → Settings → Secrets and variables → Actions → New repository secret")
        print("  Name: G_REFRESH_TOKEN")
        print(f"  Value: {credentials.refresh_token}")
        print()

    except Exception as e:
        print()
        print(f"❌ 错误: {e}")
        print()
        print("可能的原因:")
        print("  1. 回调 URL 不完整或不正确")
        print("  2. Client ID 或 Client Secret 错误")
        print("  3. 授权已过期，请重新访问授权 URL")
        print()

if __name__ == '__main__':
    main()

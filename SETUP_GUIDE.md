# 详细配置指南

## 第一步：创建 Google Cloud 项目并启用 API

### 1.1 访问 Google Cloud Console
1. 打开浏览器，访问 https://console.cloud.google.com/
2. 使用你的 Google 账号登录

### 1.2 创建新项目
1. 点击页面顶部的项目选择器（显示为当前项目名或 "Select a project"）
2. 在弹出窗口右上角点击 **"新建项目"** (NEW PROJECT)
3. 填写：
   - **项目名称**：例如 `notion-sync` （自定义）
   - **组织**：保持默认
4. 点击 **创建** (CREATE)
5. 等待项目创建完成（约 10-30 秒）
6. 点击右上角通知图标，选择 "选择项目" 进入新项目

### 1.3 启用 Google Tasks API
1. 在左侧导航菜单点击 **"API 和服务"** → **"库"** (APIs & Services → Library)
2. 在搜索框输入 `Google Tasks API`
3. 点击搜索结果中的 **Google Tasks API**
4. 点击 **启用** (ENABLE) 按钮
5. 等待启用完成

---

## 第二步：配置 OAuth 同意屏幕

### 2.1 开始配置
1. 左侧菜单点击 **"API 和服务"** → **"OAuth 同意屏幕"** (OAuth consent screen)
2. 选择用户类型：
   - **外部** (External) - 个人账号必须选这个
3. 点击 **创建** (CREATE)

### 2.2 填写应用信息（第 1 页：OAuth 同意屏幕）
- **应用名称**：`Notion Sync` （自定义）
- **用户支��电子邮件地址**：选择你的邮箱
- **应用徽标**：留空（可选）
- **应用首页链接**：留空
- **应用隐私权政策链接**：留空
- **应用服务条款链接**：留空
- **已授权网域**：留空
- **开发者联系信息**：填写你的邮箱
- 点击 **保存并继续** (SAVE AND CONTINUE)

### 2.3 配置作用域（第 2 页：作用域）
1. 点击 **添加或移除作用域** (ADD OR REMOVE SCOPES)
2. 搜索 `tasks` 或找到：
   - `https://www.googleapis.com/auth/tasks.readonly`
3. 勾选该作用域
4. 点击 **更新** (UPDATE)
5. 点击 **保存并继续** (SAVE AND CONTINUE)

### 2.4 添加测试用户（第 3 页：测试用户）
1. 点击 **添加用户** (ADD USERS)
2. 输入你的 Gmail 地址
3. 点击 **添加** (ADD)
4. 点击 **保存并继续** (SAVE AND CONTINUE)

### 2.5 确认配置（第 4 页：摘要）
- 检查信息无误后点击 **返回信息中心** (BACK TO DASHBOARD)

---

## 第三步：创建 OAuth 2.0 客户端 ID

### 3.1 创建凭证
1. 左侧菜单点击 **"API 和服务"** → **"凭证"** (Credentials)
2. 点击页面顶部的 **"+ 创建凭证"** (CREATE CREDENTIALS)
3. 选择 **"OAuth 客户端 ID"** (OAuth client ID)

### 3.2 配置客户端
- **应用类型**：选择 **桌面应用** (Desktop app)
- **名称**：`Notion Sync Desktop` （自定义）

### 3.3 获取凭证
1. 点击 **创建** (CREATE)
2. 在弹出窗口中你会看到：
   - **您的客户端 ID** (Your Client ID)：类似 `xxxxx.apps.googleusercontent.com`
   - **您的客户端密钥** (Your Client Secret)：类似 `GOCSPX-xxxxx`
3. **重要**：点击 **下载 JSON** (DOWNLOAD JSON) 保存凭证
4. 点击 **确定** (OK)

---

## 第四步：获取 Refresh Token

### 4.1 安装依赖
```bash
cd /Users/suxinjian/personal_goat
pip install -r requirements.txt
```

### 4.2 设置环境变量
```bash
# 替换为你从第三步获取的值
export G_CLIENT_ID="你的客户端ID.apps.googleusercontent.com"
export G_CLIENT_SECRET="GOCSPX-你的密钥"
```

### 4.3 运行授权脚本
```bash
python get_refresh_token.py
```

### 4.4 完成授权流程
1. 脚本会打印一个 URL，类似：
   ```
   https://accounts.google.com/o/oauth2/auth?...
   ```
2. **复制这个 URL**，在浏览器中打开
3. 登录你的 Google 账号
4. 会看到 "Google hasn't verified this app" 警告 → 点击 **继续** (Continue)
5. 授权请求页面 → 点击 **允许** (Allow)
6. 浏览器会跳转到一个 `http://localhost/?code=...` 的地址（可能显示无法访问）
7. **复制完整的 URL**（包含 code 参数）
8. 回到终端，粘贴这个 URL 并按回车
9. 脚本会输出你的 **refresh_token**

### 4.5 保存 Refresh Token
复制输出的 refresh_token，稍后需要配置到 GitHub Secrets。

---

## 第五步：创建 Notion Integration

### 5.1 创建 Integration
1. 访问 https://www.notion.so/my-integrations
2. 点击 **"+ 新建集成"** (New integration)
3. 填写：
   - **名称**：`Google Tasks Sync`
   - **关联工作区**：选择你的 Notion 工作区
4. 点击 **提交** (Submit)

### 5.2 获取 Token
1. 在 Integration 页面找到 **"内部集成密钥"** (Internal Integration Secret)
2. 点击 **显示** (Show) 复制这个 Token
3. 保存备用（以 `secret_` 开头）

### 5.3 获取数据库 ID
1. 在 Notion 中打开你的目标数据库
2. 查看浏览器 URL，格式类似：
   ```
   https://www.notion.so/your-workspace/xxx?v=yyy
   ```
3. 其中 `xxx` 部分就是数据库 ID（32 位字符）

### 5.4 连接 Integration 到数据库
1. 在 Notion 中打开目标数据库页面
2. 点击右上角 **"..."** → **"添加连接"** (Add connections)
3. 搜索并选择你创建的 Integration
4. 点击 **确认** (Confirm)

---

## 第六步：配置 GitHub Secrets

### 6.1 推送代码到 GitHub
```bash
cd /Users/suxinjian/personal_goat
git init
git add .
git commit -m "Initial commit: Google Tasks to Notion sync system"
git branch -M main
git remote add origin https://github.com/你的用户名/personal_goat.git
git push -u origin main
```

### 6.2 添加 Secrets
1. 打开你的 GitHub 仓库
2. 点击 **Settings** → **Secrets and variables** → **Actions**
3. 点击 **New repository secret** 添加以下 5 个：

| Name | Value |
|------|-------|
| `NOTION_TOKEN` | 你的 Notion Integration Token（以 `secret_` 开头） |
| `NOTION_DATABASE_ID` | 32 位数据库 ID |
| `G_CLIENT_ID` | Google Client ID |
| `G_CLIENT_SECRET` | Google Client Secret |
| `G_REFRESH_TOKEN` | 第四步获取的 refresh_token |

---

## 第七步：测试

### 7.1 手动触发
1. 在 GitHub 仓库页面点击 **Actions**
2. 选择 **Sync Google Tasks to Notion** workflow
3. 点击 **Run workflow** → **Run workflow**
4. 等待执行完成，查看日志

### 7.2 验证结果
- 在 Notion 数据库中查看是否有新条目被创建
- 确认分类、数值等字段是否正确

---

## 常见问题

### Q: 提示 "Google hasn't verified this app"
A: 这是正常的，因为你的应用处于测试模式。点击 "继续" 即可。

### Q: OAuth 授权后页面显示无法访问 localhost
A: 这是正常的，只需要复制浏览器地址栏的完整 URL 粘贴回终端即可。

### Q: Notion API 报错 "object not found"
A: 确保：
1. 数据库 ID 正确
2. Integration 已连接到数据库

### Q: 同步脚本报 "Invalid grant"
A: refresh_token 可能过期或无效，重新运行第四步获取新的 token。

---

## 参考资料

- [Google Tasks API Python Quickstart](https://developers.google.cn/tasks/quickstart/python?hl=zh-cn)
- [Notion API Documentation](https://developers.notion.com/)

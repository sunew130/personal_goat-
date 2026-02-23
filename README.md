# Google Tasks → Notion 自动同步系统

将 Google Tasks 已完成任务自动同步到 Notion 数据库，用于追踪 2026 年个人目标。

## 功能特性

- ✅ 自动同步过去 24 小时内完成的 Google Tasks
- ✅ 智能分类（感情经营、身体重塑、财富增长、形象管理）
- ✅ 自动提取跑步距离和体重数据
- ✅ 去重机制（避免重复同步）
- ✅ GitHub Actions 定时执行（每 6 小时）

## 文件说明

```
.
├── sync_to_notion.py      # 主同步脚本
├── get_refresh_token.py   # OAuth2 授权辅助脚本（仅需运行一次）
├��─ requirements.txt       # Python 依赖
└── .github/workflows/
    └── main.yml          # GitHub Actions 配置
```

## 配置步骤

### 1. 创建 Google Cloud 项目

1. 访问 [Google Cloud Console](https://console.cloud.google.com/)
2. 创建新项目
3. 启用 **Google Tasks API**
4. 配置 OAuth 同意屏幕：
   - 用户类型：外部
   - 应用名称：自��义
   - 测试用户：添加你的 Google 账号
5. 创建 OAuth 2.0 客户端 ID：
   - 应用类型：桌面应用
   - 获取 `Client ID` 和 `Client Secret`

### 2. 获取 Refresh Token

```bash
# 安装依赖
pip install -r requirements.txt

# 设置环境变量
export G_CLIENT_ID="你的客户端ID"
export G_CLIENT_SECRET="你的客户端密钥"

# 运行授权脚本
python get_refresh_token.py
```

按提示操作，最终获得 `refresh_token`。

### 3. 创建 Notion Integration

1. 访问 [Notion Integrations](https://www.notion.so/my-integrations)
2. 创建新 integration，获取 `Internal Token`
3. 打开目标数据库页面，点击右上角 **Share** → 添加该 integration

### 4. 创建 Notion 数据库

创建包含以下字段的数据库：

| 字段名 | 类型 | 说明 |
|--------|------|------|
| Name | Title | 任务名称 |
| Category | Select | 分类 |
| Value | Number | 跑步距离 |
| Weight | Number | 体重 |
| Date | Date | 完成时间 |
| GTask_ID | Text | Google Task ID |

### 5. 配置 GitHub Secrets

在仓库 `Settings` → `Secrets and variables` → `Actions` 中添加：

| Secret 名称 | 说明 |
|------------|------|
| `NOTION_TOKEN` | Notion Integration Token |
| `NOTION_DATABASE_ID` | Notion 数据库 ID（URL 中 32 位字符串） |
| `G_CLIENT_ID` | Google OAuth Client ID |
| `G_CLIENT_SECRET` | Google OAuth Client Secret |
| `G_REFRESH_TOKEN` | Google OAuth Refresh Token |

## 本地测试

```bash
# 设置环境变量
export NOTION_TOKEN="secret_xxx"
export NOTION_DATABASE_ID="xxx"
export G_CLIENT_ID="xxx"
export G_CLIENT_SECRET="xxx"
export G_REFRESH_TOKEN="xxx"

# 运行同步脚本
python sync_to_notion.py
```

## 分类规则

| 关键词 | 分类 |
|--------|------|
| 徐翠丽/沟通/约会/感情/恋爱/关系 | ❤️ 感情经营 |
| 跑步/手臂/训练/健身/运动/锻炼/游泳/力量 | 🏋️ 身体重塑 |
| 股票/投资/AI/财富/理财/副业/赚钱/财务 | 📈 财富增长 |
| 护肤/防晒/祛斑/形象/美妆/美容/时尚 | ✨ 形象管理 |

## 数据提取规则

- **跑步距离**：任务标题或备注中包含"跑步"时，提取数字（默认 5）
- **体重**：提取"体重"后的数字

示例：
- "跑步 5 公里" → Value: 5
- "体重 140" → Weight: 140

## Notion 公式字段（可选）

### 跑步进度条（目标 660km）

```
lets progress, target, percent, bars, result;
progress = if(empty(prop("Value")), 0, prop("Value"));
target = 660;
percent = round(progress / target * 100) / 100;
bars = slice("▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓", 0, floor(percent * 20));
result = bars + slice("░░░░░░░░░░░░░░░░░░░░", 0, 20 - floor(percent * 20));
result + " " + format(round(percent * 100)) + "%"
```

### 减脂倒计时（目标 130 斤）

```
if(empty(prop("Weight")), "", format(130 - prop("Weight")) + " 斤到达目标")
```

## 手动触发同步

在 GitHub 仓库页面：
1. 点击 **Actions** 标签
2. 选择 **Sync Google Tasks to Notion** workflow
3. 点击 **Run workflow**

## 故障排查

### 常见错误

1. **缺少环境变量**：确保所有 5 个 Secrets 都已正确配置
2. **Notion 权限错误**：确保已将 integration 添加到数据库
3. **Google Token 过期**：重新运行 `get_refresh_token.py` 获取新的 refresh_token
4. **没有同步数据**：检查 Google Tasks 中是否有过去 24 小时内完成的任务

### 查看日志

在 GitHub Actions 页面查看运行日志，了解详细错误信息。

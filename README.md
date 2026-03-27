# Wechat Publication Pipeline Skill

一个整合了**文本解析→信息图生成→微信公众号发布**全流程的OpenClaw技能，只需提供文本内容，一键完成从文字到公众号草稿的全自动化。

## ✨ 功能特性

- 📝 **智能内容解析**：自动分析文本核心观点，规划信息图结构
- 🎨 **自动生图**：集成Notion手绘风格信息图生成，批量制作配图
- 📤 **公众号发布**：自动上传图片、组装图文、创建草稿，无需手动操作
- 🔒 **安全脱敏**：所有敏感配置通过环境变量注入，无硬编码密钥
- 🛡️ **错误降级**：图片生成/上传失败时自动发布纯文本内容

## 🚀 快速开始

### 前置要求
1. OpenClaw 环境
2. 已安装依赖技能：
   - `notion-infographic`：生成信息图提示词
   - `modelscope-image-gen`：生成Notion风格图片
3. 微信公众号配置：
   - AppID（已内置：`wx8d149543ad88cfe7`）
   - AppSecret（需配置环境变量）
   - 服务器IP已添加到公众号IP白名单

### 安装
```bash
# 将技能放置在OpenClaw技能目录
mv wechat-publication-pipeline ~/.openclaw-autoclaw/skills/
```

### 配置环境变量
```powershell
# Windows (永久生效)
[System.Environment]::SetEnvironmentVariable(
  "WECHAT_APPSECRET",
  "你的公众号AppSecret",
  [System.EnvironmentVariableTarget]::User
)

# Bash
export WECHAT_APPSECRET="你的公众号AppSecret"
```

### 使用方法
```bash
# 从文本文件发布
python scripts/publish_to_wechat.py 文章内容.txt "文章标题"

# 直接输入文本发布
python scripts/publish_to_wechat.py --content "你的文章内容" "文章标题"
```

## 📋 工作流程

```
用户输入文本 → 生成信息图提示词 → 批量生成Notion风格图片 → 
上传图片到公众号素材库 → 组装图文HTML → 创建公众号草稿
```

## 📁 项目结构

```
wechat-publication-pipeline/
├── SKILL.md              # 技能元数据和使用指南（OpenClaw自动识别）
├── README.md             # 本说明文件
├── scripts/
│   └── publish_to_wechat.py  # 主执行脚本
└── references/
    └── api_docs.md       # 微信公众号API参考文档
```

## ⚙️ 配置说明

### 内置配置（无需修改）
- 公众号AppID：`wx8d149543ad88cfe7`
- 图片风格：Notion手绘风格，纯黄色主色调，16:9比例
- 评论设置：开启公开评论，所有人可评论

### 环境变量
| 变量名 | 说明 | 是否必填 |
|--------|------|----------|
| `WECHAT_APPSECRET` | 微信公众号AppSecret | ✅ 必填 |
| `MODELSCOPE_API_KEY` | 魔搭API Key | ✅ 必填（已默认配置在OpenClaw环境） |

## 📝 输出示例

```
Publishing article: 人到底为了什么而工作？
Content length: 280 characters
Generating 4 infographics...
Uploading 4 images...
Creating draft...

✅ Publication completed successfully!
Draft ID: 5kSg9GBG5lp3wTgwRNwZLWhhOzRKAZ65xBzsQCMJy5FT8j6y-vQGV7ZC0dqagy39
Title: 人到底为了什么而工作？
Images included: 4
Login to https://mp.weixin.qq.com/ to review and publish.
```

## 🔧 故障排除

### 常见问题
1. **IP白名单错误**：错误码`40164` → 将当前服务器IP添加到公众号IP白名单
2. **标题过长**：错误码`45003` → 标题自动截断到64字符以内
3. **图片生成失败** → 自动降级为纯文本发布，不影响流程
4. **AppSecret错误** → 检查环境变量`WECHAT_APPSECRET`是否正确

## 📄 许可证
MIT License

## 🤝 贡献
欢迎提交Issue和Pull Request！

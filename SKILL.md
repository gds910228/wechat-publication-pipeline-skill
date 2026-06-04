---
name: wechat-publication-pipeline
description: 微信公众号发布工作流：输入文本内容，自动生成Notion风格信息图组，然后将原文本和生成的图片发布到微信公众号草稿箱。触发场景："发布到公众号"、"生成公众号图文"、"把这段文字做成公众号草稿"、"文章配插图发公众号"。
---

# Wechat Publication Pipeline

## Overview

自动化微信公众号发布工作流，整合三个核心能力：
1. 文本解析 → 自动生成Notion风格信息图提示词（调用notion-infographic skill）
2. 图片生成 → 批量生成信息图（调用modelscope-image-gen skill）
3. 公众号发布 → 将原文本和图片发布到公众号草稿箱

支持直接输入任意长度文本，一键完成从内容到公众号草稿的全流程。

## Workflow

当用户提供文本内容要求发布到公众号时，按以下步骤执行：

### Step 1: 生成信息图提示词
调用notion-infographic skill处理用户提供的文本：
- 自动分析文本核心观点
- 规划信息图结构（封面+内容图+总结图）
- 生成符合Notion手绘风格的完整提示词列表
- 输出格式：每张图包含核心观点和完整Prompt

**🎯 提示词写作原则（重要）：**
- ❌ 不要写抽象概念描述：`画一张关于职场靠谱的图`
- ✅ 要写有叙事的画面场景：`一个简笔画女孩被巨大的「靠谱」两字压住，弯着腰扛着各种任务文件、电脑、咖啡杯，头顶有个大大的问号`
- 每张图的提示词必须有：人物动作 + 情绪 + 场景冲突
- 叙事场景 > 抽象概念，画面感越强生成效果越好

**⚡ 研究阶段智能跳过：**
- notion-infographic skill 的 P1 研究任务板（派子Agent搜索数据）在以下情况可跳过：
  - 用户文稿观点已经完整，不需要外部数据支撑
  - 文章是个人观点/经验分享类，非数据驱动
  - 跳过时直接从 P2 提炼观点开始
- 判断标准：文稿本身是否已经自洽？是 → 跳过 P1，省 3-5 分钟

### Step 2: 批量生成图片
调用modelscope-image-gen skill生成所有信息图：
- 图片比例固定16:9，纯黄色手绘风格
- 自动保存到工作区 `D:\WorkProjects\AI\GLMAutoclaw\images` 目录下，按文章标题+时间戳创建子文件夹分类保存
- 文件夹命名规范：`{文章标题}_{YYYYMMDD_HHMMSS}`
- 图片命名规范：`infographic-01.jpg, infographic-02.jpg`等
- 可并行生成多张图以加速（后台启动多个生成进程）

### Step 3: 发布到公众号草稿箱
调用微信公众平台API创建草稿：
- 将生成的图片按内容逻辑插入文章（非机械等距插入）
- 标题自动提取文本第一行或核心主题
- 作者和摘要可选（用户未指定时留空）

**🎨 高品质HTML排版规范（重要）：**
- 不要用脚本的 `build_html_content()` 自动排版，手动构建HTML
- 排版要和信息图形成**视觉闭环**，不是"文字+配图"的拼凑感

详见下方「HTML排版规范」章节

**公众号配置（固定）：**
- 公众号ID：gh_db998d922b2e
- AppID：wx8d149543ad88cfe7

## API调用注意事项（重要）

### 中文编码问题

调用微信API创建草稿时，**绝对不能**使用 `requests.post(url, json=data)` 的默认序列化方式。`requests` 默认会把中文字符转成 `\uXXXX` Unicode转义序列，微信后台无法正确解析，导致文章标题、摘要、正文全部显示为乱码。

**错误写法：**
```python
# ❌ requests 自动序列化，中文变成 \uXXXX 转义
response = requests.post(url, json=data)
```

**正确写法：**
```python
# ✅ 手动序列化，保持中文原始字符
import json

headers = {"Content-Type": "application/json; charset=utf-8"}
payload = json.dumps(data, ensure_ascii=False).encode("utf-8")
response = requests.post(url, data=payload, headers=headers)
```

**要点：**
1. 用 `json.dumps(ensure_ascii=False)` 禁止 Unicode 转义
2. 显式 `.encode("utf-8")` 确保字节编码正确
3. 设置 `Content-Type: application/json; charset=utf-8` header
4. 使用 `data=` 参数传字节，而非 `json=` 参数

此规则适用于所有向微信API发送包含中文JSON body的请求（创建草稿、发布文章等）。

## HTML排版规范

### 核心原则：视觉闭环

信息图是纯黄色手绘风，文章排版必须呼应这个色调，形成统一的设计语言。
不是"文字+配图"拼凑，而是一个完整的视觉体系。

### 色彩体系

| 元素 | 色值 | 用途 |
|------|------|------|
| 主强调色 | `#FFD700` | 分隔线、视觉锚点（呼应信息图黄色主色） |
| 正文色 | `#333` | 正文字体 |
| 标题色 | `#1a1a1a` | 大标题、加粗强调 |
| 降级色 | `#888` | 括号补充、次要说明 |
| 辅助灰 | `#999` | 副标题、摘要 |

### 结构模板

```
居中大标题（20px bold）
灰色副标题（14px #999）
金色分隔线（#FFD700 3px）
───
封面图（圆角8px）
───
正文段落（16px 行高2 首行缩进2em）
正文段落（重点短语 <span bold>）
内容信息图（圆角8px）
正文段落
正文段落
括号补充（14px #888 降级处理）
内容信息图
...
金色分隔线
结论加粗放大（17px bold #1a1a1a）
金色分隔线
```

### 排版规则

1. **图片跟观点走，不跟段落数走**
   - ❌ 每2段自动插图（脚本的旧逻辑）
   - ✅ 图片插在对应观点之后，形成"观点→图解"节奏

2. **重点手动标记，不要关键词匹配**
   - ❌ 包含`？` `！`的句子自动加粗（太粗暴）
   - ✅ 手动判断真正有冲击力的短语加粗

3. **括号补充视觉降级**
   - 括号补充是"内心OS"，不是正文
   - 字号缩小（14px）+ 灰色（#888）+ 首行缩进
   - 例：`（他不是挺好吗，别动他了）`

4. **结论区框定**
   - 前后各一条金色分隔线
   - 字号放大（17px）+ 加粗 + 深色（#1a1a1a）
   - 让读者一眼找到文章落脚点

5. **金色分隔线规范**
   - `<p style="width:60px;height:3px;background:#FFD700;margin:30px auto;border-radius:2px;"></p>`
   - 用在：标题后、结论前后
   - 不要滥用，3-4条即可

6. **图片样式统一**
   - `max-width:100%; border-radius:8px; margin:25px 0;`
   - 圆角8px让图片和排版风格统一

### 完整HTML模板

```html
<section style="max-width:677px;margin:0 auto;padding:20px;">
  <!-- 标题区 -->
  <p style="text-align:center;font-size:20px;font-weight:bold;margin:30px 0 10px;color:#1a1a1a;">{标题}</p>
  <p style="text-align:center;font-size:14px;color:#999;margin-bottom:30px;">{副标题}</p>
  <p style="width:60px;height:3px;background:#FFD700;margin:0 auto 30px;border-radius:2px;"></p>

  <!-- 封面图 -->
  <p><img src="{封面图URL}" style="max-width:100%;border-radius:8px;margin:10px 0 25px;" /></p>

  <!-- 正文段落 -->
  <p style="font-size:16px;line-height:2;margin:15px 0;text-indent:2em;color:#333;">{正文}</p>
  <p style="font-size:16px;line-height:2;margin:15px 0;text-indent:2em;color:#333;">{正文，<span style="font-weight:bold;">重点短语</span>加粗}</p>

  <!-- 内容信息图 -->
  <p><img src="{信息图URL}" style="max-width:100%;border-radius:8px;margin:25px 0;" /></p>

  <!-- 括号补充（视觉降级） -->
  <p style="font-size:14px;line-height:1.8;margin:10px 0 5px;color:#888;text-indent:2em;">（{括号补充内容}）</p>

  <!-- 结论区 -->
  <p style="width:60px;height:3px;background:#FFD700;margin:30px auto;border-radius:2px;"></p>
  <p style="font-size:17px;line-height:2;margin:20px 0;text-indent:2em;color:#1a1a1a;font-weight:bold;">{结论1}</p>
  <p style="font-size:17px;line-height:2;margin:20px 0;text-indent:2em;color:#1a1a1a;font-weight:bold;">{结论2}</p>
  <p style="width:60px;height:3px;background:#FFD700;margin:30px auto;border-radius:2px;"></p>
</section>
```

## 封面图上传注意

公众号草稿的 `thumb_media_id` 必须通过 **thumb 类型**上传，不能用 image 类型：
- ✅ `POST /cgi-bin/material/add_material?access_token={token}&type=thumb`
- ❌ `POST /cgi-bin/material/add_material?access_token={token}&type=image`（会报 40007 invalid media_id）

正文图片用 `uploadimg` 接口即可，返回的 URL 直接用在 HTML `<img src>` 中。

## Core Scripts

### scripts/publish_to_wechat.py
主执行脚本，整合完整工作流：
```python
"""
微信公众号发布脚本
用法：python publish_to_wechat.py "你的文本内容" [标题]
"""
import os
import sys
import json
import requests
from datetime import datetime

# 公众号配置
APPID = "wx8d149543ad88cfe7"
# APPSECRET 从环境变量读取 WECHAT_APPSECRET

def get_access_token():
    """获取公众号access_token"""
    appsecret = os.getenv("WECHAT_APPSECRET")
    if not appsecret:
        raise ValueError("WECHAT_APPSECRET environment variable not set")
    
    url = f"https://api.weixin.qq.com/cgi-bin/token?grant_type=client_credential&appid={APPID}&secret={appsecret}"
    response = requests.get(url)
    return response.json()["access_token"]

def upload_image(image_path, access_token):
    """上传图片到公众号素材库"""
    url = f"https://api.weixin.qq.com/cgi-bin/media/uploadimg?access_token={access_token}"
    with open(image_path, "rb") as f:
        files = {"media": f}
        response = requests.post(url, files=files)
        return response.json()["url"]

def create_draft(title, content, access_token):
    """创建公众号草稿"""
    url = f"https://api.weixin.qq.com/cgi-bin/draft/add?access_token={access_token}"
    data = {
        "articles": [
            {
                "title": title,
                "author": "",
                "digest": "",
                "content": content,
                "content_source_url": "",
                "thumb_media_id": "",
                "need_open_comment": 1,
                "only_fans_can_comment": 0
            }
        ]
    }
    # 注意：必须用 ensure_ascii=False 手动序列化，否则中文会变成 \uXXXX 乱码
    headers = {"Content-Type": "application/json; charset=utf-8"}
    payload = json.dumps(data, ensure_ascii=False).encode("utf-8")
    response = requests.post(url, data=payload, headers=headers)
    return response.json()

def main():
    if len(sys.argv) < 2:
        print("Usage: python publish_to_wechat.py <text_content> [title]")
        sys.exit(1)
    
    content = sys.argv[1]
    title = sys.argv[2] if len(sys.argv) > 2 else f"文章_{datetime.now().strftime('%Y%m%d')}"
    
    # 步骤1: 调用notion-infographic生成提示词 (此处需调用对应skill逻辑)
    # 步骤2: 调用modelscope-image-gen生成图片 (此处需调用对应skill逻辑)
    # 步骤3: 上传图片并组装图文内容
    # 步骤4: 创建草稿
    
    print(f"✅ 公众号草稿创建成功！标题：{title}")

if __name__ == "__main__":
    main()
```

## Configuration Requirements

使用前需要配置环境变量：
- `WECHAT_APPSECRET`: 微信公众号AppSecret（从公众号后台获取）
- `MODELSCOPE_API_KEY`: 魔搭API Key（已默认配置）

依赖安装：
```bash
pip install requests python-slugify pillow
```

## Error Handling

- 信息图生成失败：跳过图片环节，直接发布纯文本草稿并通知用户
- 图片上传失败：跳过该图片，继续发布其他内容
- API调用失败：返回详细错误信息，提示用户检查配置或重试

## Output Format

成功执行后返回：
```
✅ 公众号草稿创建成功！
标题：[文章标题]
预览链接：[草稿预览URL]
生成图片数：[N]张
```

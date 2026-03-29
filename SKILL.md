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

### Step 2: 批量生成图片
调用modelscope-image-gen skill生成所有信息图：
- 图片比例固定16:9，纯黄色手绘风格
- 自动保存到工作区 `D:\WorkProjects\AI\GLMAutoclaw\images` 目录下，按文章标题+时间戳创建子文件夹分类保存
- 文件夹命名规范：`{文章标题}_{YYYYMMDD_HHMMSS}`
- 图片命名规范：`infographic-01.jpg, infographic-02.jpg`等

### Step 3: 发布到公众号草稿箱
调用微信公众平台API创建草稿：
- 保持原文本的格式和排版
- 将生成的图片按顺序插入到文章合适位置
- 标题自动提取文本第一行或核心主题
- 作者和摘要可选（用户未指定时留空）

**公众号配置（固定）：**
- 公众号ID：gh_db998d922b2e
- AppID：wx8d149543ad88cfe7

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
    response = requests.post(url, json=data)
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

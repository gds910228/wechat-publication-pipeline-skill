#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
微信公众号发布工作流主脚本
整合文本解析→信息图生成→公众号发布全流程

用法：
    python publish_to_wechat.py <text_file_path> [title]
    python publish_to_wechat.py --content "直接输入文本内容" [title]
"""

import os
import sys
import json
import requests
import argparse
from pathlib import Path
from datetime import datetime
import tempfile
import codecs

# 公众号固定配置
APPID = "wx8d149543ad88cfe7"
SKILL_DIR = Path(__file__).parent.parent

def get_access_token():
    """获取公众号access_token"""
    appsecret = os.getenv("WECHAT_APPSECRET")
    if not appsecret:
        raise ValueError("Error: WECHAT_APPSECRET environment variable not set")
    
    url = f"https://api.weixin.qq.com/cgi-bin/token?grant_type=client_credential&appid={APPID}&secret={appsecret}"
    response = requests.get(url)
    result = response.json()
    
    if "errcode" in result and result["errcode"] != 0:
        raise ValueError(f"Error getting access_token: {result.get('errmsg', 'Unknown error')}")
    
    return result["access_token"]


def upload_image(image_path, access_token):
    """上传图片到公众号素材库，返回图片URL"""
    url = f"https://api.weixin.qq.com/cgi-bin/media/uploadimg?access_token={access_token}"
    
    if not Path(image_path).exists():
        raise FileNotFoundError(f"Error: Image not found: {image_path}")
    
    with open(image_path, "rb") as f:
        files = {"media": f}
        response = requests.post(url, files=files)
        result = response.json()
        
        if "errcode" in result and result["errcode"] != 0:
            raise ValueError(f"Error uploading image: {result.get('errmsg', 'Unknown error')}")
        
        return result["url"]


def upload_cover_material(image_path, access_token):
    """上传封面图到永久素材库，返回media_id"""
    url = f"https://api.weixin.qq.com/cgi-bin/material/add_material?access_token={access_token}&type=image"
    
    if not Path(image_path).exists():
        return ""
    
    with open(image_path, "rb") as f:
        files = {"media": f}
        response = requests.post(url, files=files)
        result = response.json()
        
        if "errcode" in result and result["errcode"] != 0:
            return ""
        
        return result["media_id"]


def create_draft(title, content, access_token, thumb_media_id=""):
    """创建公众号草稿"""
    url = f"https://api.weixin.qq.com/cgi-bin/draft/add?access_token={access_token}"
    
    # 确保内容是UTF-8编码
    content = content.encode('utf-8').decode('utf-8')
    
    data = {
        "articles": [
            {
                "title": title,
                "author": "",
                "digest": "",
                "content": content,
                "content_source_url": "",
                "thumb_media_id": thumb_media_id,
                "need_open_comment": 1,
                "only_fans_can_comment": 0
            }
        ]
    }
    
    # 发送请求时指定UTF-8编码
    headers = {'Content-Type': 'application/json; charset=utf-8'}
    response = requests.post(url, data=json.dumps(data, ensure_ascii=False).encode('utf-8'), headers=headers)
    result = response.json()
    
    if "errcode" in result and result["errcode"] != 0:
        raise ValueError(f"Error creating draft: {result.get('errmsg', 'Unknown error')}")
    
    return result["media_id"]


def build_html_content(original_text, image_urls):
    """构建公众号图文内容HTML，正确处理中文编码"""
    html_parts = []
    
    # 原文内容（保留换行）
    for paragraph in original_text.split("\n"):
        if paragraph.strip():
            html_parts.append(f"<p>{paragraph.strip()}</p>")
    
    # 插入图片
    if image_urls:
        html_parts.append("<h3>配图</h3>")
        for url in image_urls:
            html_parts.append(f'<p><img src="{url}" style="max-width: 100%;" /></p>')
    
    return "\n".join(html_parts)


def generate_infographics(text_content, output_dir="images"):
    """使用modelscope-image-gen生成信息图，返回图片路径列表"""
    Path(output_dir).mkdir(exist_ok=True)
    image_paths = []
    
    try:
        print("Generating infographic prompts...")
        
        # 调用notion-infographic逻辑生成提示词
        from notion_infographic import generate_prompts  # 导入提示词生成逻辑
        prompts = generate_prompts(text_content)
        
        print(f"Generating {len(prompts)} infographics...")
        for i, prompt in enumerate(prompts, 1):
            output_path = str(Path(output_dir) / f"infographic-{i:02d}.jpg")
            try:
                # 调用modelscope-image-gen生成图片
                from modelscope_image_gen import generate_image
                path = generate_image(prompt["prompt"], output_path=output_path)
                image_paths.append(path)
                print(f"Generated image {i}/{len(prompts)}: {path}")
            except Exception as e:
                print(f"Failed to generate image {i}: {str(e)}")
                continue
    
    except Exception as e:
        print(f"Warning: Infographic generation failed: {str(e)}, will publish text-only content")
        return []
    
    return image_paths


def main():
    parser = argparse.ArgumentParser(description="WeChat Official Account Publication Pipeline")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("text_file", nargs="?", help="Path to text file")
    group.add_argument("--content", help="Direct text content")
    parser.add_argument("title", nargs="?", help="Article title (optional)")
    
    args = parser.parse_args()
    
    # 读取文本内容，确保UTF-8编码
    if args.text_file:
        with codecs.open(args.text_file, "r", "utf-8") as f:
            text_content = f.read()
    else:
        text_content = args.content
    
    # 生成标题（限制在64字符以内，符合微信要求）
    if args.title:
        title = args.title[:64]
    else:
        # 取第一行作为标题
        first_line = text_content.strip().split("\n")[0][:60]
        title = first_line if first_line else f"Article_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    print(f"Publishing article: {title}")
    print(f"Content length: {len(text_content)} characters")
    
    # 步骤1: 生成信息图
    with tempfile.TemporaryDirectory() as tmpdir:
        image_paths = generate_infographics(text_content, output_dir=tmpdir)
        
        # 步骤2: 获取access_token
        print("Getting access token...")
        access_token = get_access_token()
        
        # 步骤3: 上传图片（包含所有生成的信息图）
        image_urls = []
        cover_id = ""
        
        if image_paths:
            print(f"Uploading {len(image_paths)} images...")
            
            # 第一张图作为封面
            if image_paths:
                cover_id = upload_cover_material(image_paths[0], access_token)
                if cover_id:
                    print(f"Cover image uploaded: {cover_id}")
            
            # 上传所有图片获取URL
            for path in image_paths:
                try:
                    url = upload_image(path, access_token)
                    image_urls.append(url)
                    print(f"Uploaded: {Path(path).name} -> {url}")
                except Exception as e:
                    print(f"Upload failed: {str(e)}")
                    continue
        
        # 步骤4: 构建HTML内容
        print("Building content...")
        html_content = build_html_content(text_content, image_urls)
        
        # 步骤5: 创建草稿
        print("Creating draft...")
        draft_id = create_draft(title, html_content, access_token, cover_id)
        
        print("\nPublication completed successfully!")
        print(f"Draft ID: {draft_id}")
        print(f"Title: {title}")
        print(f"Images included: {len(image_urls)}")
        print("\nLogin to WeChat Official Account Platform to review and publish: https://mp.weixin.qq.com/")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\nPublication failed: {str(e)}")
        sys.exit(1)

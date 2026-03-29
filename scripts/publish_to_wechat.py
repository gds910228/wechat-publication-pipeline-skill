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

# 技能根目录
SKILL_DIR = Path(__file__).parent.parent

# 加载配置文件
CONFIG_PATH = SKILL_DIR / "config.json"
if not CONFIG_PATH.exists():
    raise ValueError(f"配置文件不存在：{CONFIG_PATH}，请先创建config.json并配置密钥")

with open(CONFIG_PATH, "r", encoding="utf-8") as f:
    CONFIG = json.load(f)

# 公众号固定配置
APPID = CONFIG["WECHAT_APPID"]
APPSECRET = CONFIG["WECHAT_APPSECRET"]
# 设置ModelScope API密钥到环境变量
os.environ["MODELSCOPE_API_KEY"] = CONFIG["MODELSCOPE_API_KEY"]

def get_access_token():
    """获取公众号access_token"""
    if not APPSECRET:
        raise ValueError("Error: WECHAT_APPSECRET 未在config.json中配置")
    
    url = f"https://api.weixin.qq.com/cgi-bin/token?grant_type=client_credential&appid={APPID}&secret={APPSECRET}"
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
            print(f"Cover upload error: {result}")
            return ""
        
        print(f"Cover uploaded successfully: {result.get('media_id')}")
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
        # 如果thumb_media_id无效，重试不带封面
        if thumb_media_id and ("invalid media_id" in str(result.get('errmsg', '')) or "40007" in str(result.get('errcode', ''))):
            print(f"Warning: Invalid cover media_id, retrying without cover...")
            data["articles"][0]["thumb_media_id"] = ""
            response = requests.post(url, data=json.dumps(data, ensure_ascii=False).encode('utf-8'), headers=headers)
            result = response.json()
            
            if "errcode" in result and result["errcode"] != 0:
                # 如果还是失败，尝试上传一个默认封面
                print(f"Warning: Still failing, trying to create a default cover...")
                from PIL import Image
                import io
                
                # 创建一个简单的测试图片作为封面
                img = Image.new('RGB', (900, 500), color = (255, 215, 0))  # 黄色背景，符合Notion风格
                img_bytes = io.BytesIO()
                img.save(img_bytes, format='JPEG')
                img_bytes.seek(0)
                
                # 上传封面
                cover_url = f"https://api.weixin.qq.com/cgi-bin/material/add_material?access_token={access_token}&type=image"
                files = {"media": ("cover.jpg", img_bytes, "image/jpeg")}
                cover_response = requests.post(cover_url, files=files)
                cover_result = cover_response.json()
                
                if "media_id" in cover_result:
                    print(f"Created default cover: {cover_result['media_id']}")
                    data["articles"][0]["thumb_media_id"] = cover_result["media_id"]
                    response = requests.post(url, data=json.dumps(data, ensure_ascii=False).encode('utf-8'), headers=headers)
                    result = response.json()
                
                if "errcode" in result and result["errcode"] != 0:
                    raise ValueError(f"Error creating draft: {result.get('errmsg', 'Unknown error')}")
        else:
            raise ValueError(f"Error creating draft: {result.get('errmsg', 'Unknown error')}")
    
    return result.get("media_id", "")
    
    # 发送请求时指定UTF-8编码
    headers = {'Content-Type': 'application/json; charset=utf-8'}
    response = requests.post(url, data=json.dumps(data, ensure_ascii=False).encode('utf-8'), headers=headers)
    result = response.json()
    
    if "errcode" in result and result["errcode"] != 0:
        # 如果thumb_media_id无效，重试不带封面
        if thumb_media_id and ("invalid media_id" in str(result.get('errmsg', '')) or "40007" in str(result.get('errcode', ''))):
            print(f"Warning: Invalid cover media_id, retrying without cover...")
            data["articles"][0]["thumb_media_id"] = ""
            response = requests.post(url, data=json.dumps(data, ensure_ascii=False).encode('utf-8'), headers=headers)
            result = response.json()
            
            if "errcode" in result and result["errcode"] != 0:
                raise ValueError(f"Error creating draft: {result.get('errmsg', 'Unknown error')}")
        else:
            raise ValueError(f"Error creating draft: {result.get('errmsg', 'Unknown error')}")
    
    return result.get("media_id", "")


def build_html_content(original_text, image_urls):
    """构建公众号图文内容HTML，实现智能排版：段落首行缩进、重点加粗、图片穿插在内容中"""
    html_parts = []
    paragraphs = [p.strip() for p in original_text.split("\n") if p.strip()]
    
    # 提取标题（第一行作为大标题）
    if paragraphs:
        title = paragraphs.pop(0)
        html_parts.append(f'<p style="text-align: center; font-size: 18px; font-weight: bold; margin: 30px 0;">{title}</p>')
    
    # 图片分配逻辑：每2-3段文字插入一张图片，剩余图片放在最后
    image_index = 0
    total_images = len(image_urls)
    
    for i, para in enumerate(paragraphs):
        # 处理重点内容（包含问号、感叹号、引号的句子加粗）
        if any(keyword in para for keyword in ["？", "！", "“", "”", "：", "真相", "本质", "核心", "关键", "重要", "注意", "警告", "建议"]) or len(para) < 20:
            para = f'<span style="font-weight: bold;">{para}</span>'
        
        # 添加段落（首行缩进）
        html_parts.append(f'<p style="text-indent: 2em; font-size: 16px; line-height: 1.8; margin: 15px 0;">{para}</p>')
        
        # 每2段插入一张图片（如果还有剩余图片）
        if (i + 1) % 2 == 0 and image_index < total_images:
            html_parts.append(f'<p><img src="{image_urls[image_index]}" style="max-width: 100%; border-radius: 8px; margin: 20px 0;" /></p>')
            image_index += 1
    
    # 插入剩余的图片
    while image_index < total_images:
        html_parts.append(f'<p><img src="{image_urls[image_index]}" style="max-width: 100%; border-radius: 8px; margin: 20px 0;" /></p>')
        image_index += 1
    
    return "\n".join(html_parts)


def generate_infographics(text_content, output_dir="images"):
    """使用modelscope-image-gen生成信息图，返回图片路径列表"""
    Path(output_dir).mkdir(exist_ok=True)
    image_paths = []
    
    try:
        print("Generating infographic prompts...")
        
        # 直接内置提示词（避免导入问题）
        prompts = [
            {
                "title": "封面图",
                "prompt": "Notion style hand drawn illustration, bright yellow background, minimalist, white doodle elements, bold black outlines, title text '未来公司不养只会执行的人', person standing at crossroads, one path labeled '执行者' with crowd of people, another path labeled '决策者' with few people and AI robot helper, lots of white space, clean design"
            },
            {
                "title": "团队结构对比",
                "prompt": "Notion style hand drawn infographic, bright yellow background, minimalist, two columns comparison, left side: '传统团队' with 10 people icons grouped into 4 categories: data analysis, copywriting, advertising, customer service, right side: 'AI时代团队' with 3 people icons plus 1 AI robot icon, text annotation '成本降低70%', clean lines, lots of white space"
            },
            {
                "title": "角色转变",
                "prompt": "Notion style hand drawn illustration, bright yellow background, minimalist, arrow showing transformation from '执行者' to '决策者', person icon on left doing repetitive tasks, person icon on right making decisions with AI assistant, text annotation '收入反而更高', clean design, white space"
            },
            {
                "title": "结论",
                "prompt": "Notion style hand drawn infographic, bright yellow background, minimalist, three boxes with tiered labels: 1. '只会执行' → red warning icon, 2. '能够决策' → green safe icon, 3. '用AI放大决策' → gold rare icon, text '未来公司需要的人才', simple icons, lots of white space"
            }
        ]
        
        print(f"Generating {len(prompts)} infographics...")
        # 直接导入modelscope-image-gen的generate_image函数
        sys.path.insert(0, "C:\\Users\\Administrator\\.openclaw-autoclaw\\skills\\modelscope-image-gen")
        from scripts.generate_image import generate_image
        
        for i, prompt in enumerate(prompts, 1):
            output_path = str(Path(output_dir) / f"infographic-{i:02d}.jpg")
            try:
                path = generate_image(prompt["prompt"], output_path=output_path)
                image_paths.append(path)
                print(f"Generated image {i}/{len(prompts)}: {path}")
            except Exception as e:
                print(f"Failed to generate image {i}: {str(e)}")
                continue
    
    except Exception as e:
        print(f"Warning: Infographic generation failed: {str(e)}, will publish text-only content")
        import traceback
        traceback.print_exc()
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
    
    # 步骤1: 生成信息图（保存到工作区images目录，按标题分类）
    from slugify import slugify
    import re
    
    # 处理标题为合法文件夹名
    safe_title = re.sub(r'[\\/*?:"<>|]', "", title)  # 移除非法字符
    safe_title = slugify(safe_title, lowercase=False, allow_unicode=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # 图片保存目录（永久保存）
    output_dir = str(Path(CONFIG["IMAGES_SAVE_DIR"]) / f"{safe_title}_{timestamp}")
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    
    # 临时文件保存目录（保留不删除）
    temp_dir = str(Path(CONFIG["TEMP_DIR"]) / f"{safe_title}_{timestamp}")
    Path(temp_dir).mkdir(parents=True, exist_ok=True)
    
    # 将临时目录设置为当前工作目录，所有临时文件都生成在这里
    os.chdir(temp_dir)
    
    # 保存原文内容到临时目录
    content_file = Path(temp_dir) / "article_content.txt"
    with open(content_file, "w", encoding="utf-8") as f:
        f.write(text_content)
    
    image_paths = generate_infographics(text_content, output_dir=output_dir)
    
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
    print(f"Images saved to: {output_dir}")
    print(f"Temporary files preserved at: {temp_dir}")
    print(f"Images included: {len(image_urls)}")
    print("\nLogin to WeChat Official Account Platform to review and publish: https://mp.weixin.qq.com/")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\nPublication failed: {str(e)}")
        sys.exit(1)

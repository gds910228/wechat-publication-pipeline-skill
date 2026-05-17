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
    """分析文章内容生成动态提示词，再调用modelscope-image-gen生成信息图，返回图片路径列表"""
    Path(output_dir).mkdir(exist_ok=True)
    image_paths = []
    
    try:
        print("Analyzing article content to generate custom infographic prompts...")
        
        # 提取文章核心观点
        paragraphs = [p.strip() for p in text_content.split("\n") if p.strip()]
        title = paragraphs[0] if paragraphs else "AI时代核心能力"
        
        # 智能分析核心观点
        core_points = []
        for p in paragraphs:
            if any(keyword in p for keyword in ["第一", "第二", "第三", "第四", "第五", "1.", "2.", "3.", "4.", "5."]) and len(p) < 50:
                core_points.append(p.strip("0123456789.、 "))
            elif "能力" in p and len(p) < 30:
                core_points.append(p)
        
        # 如果没提取到明确的点，自动切分内容
        if len(core_points) < 3:
            # 按内容分段提取核心
            for i in range(1, len(paragraphs), 4):
                if i < len(paragraphs):
                    point = paragraphs[i][:20] + "..." if len(paragraphs[i]) > 20 else paragraphs[i]
                    core_points.append(point)
        
        # 限制最多5个核心点
        core_points = core_points[:4]
        print(f"Extracted {len(core_points)} core points from article")
        
        # 生成动态提示词
        prompts = []
        
        # 封面图（根据标题关键词动态调整场景）
        safe_title = title.replace("'", "").replace('"', "")[:30]
        
        # 根据标题关键词选择不同场景
        if any(keyword in title for keyword in ["求职", "面试", "找工作", "offer", "简历"]):
            cover_scene = "young person sitting at desk with laptop and resume, looking out window hopefully, warm light"
        elif any(keyword in title for keyword in ["AI", "程序员", "编程", "代码", "技术"]):
            cover_scene = "person standing in front of computer screen showing code, thinking about architecture, clean minimal"
        elif any(keyword in title for keyword in ["焦虑", "压力", "心情", "说话"]):
            cover_scene = "person sitting by window with coffee, comforting speech concept, soft warm feeling"
        elif any(keyword in title for keyword in ["产品", "经理", "需求", "用户"]):
            cover_scene = "person drawing product roadmap on whiteboard, brainstorming concept"
        else:
            cover_scene = "person thinking with simple icons around, clean open composition"
        
        prompts.append({
            "title": "封面图",
            "prompt": f"Notion style hand drawn illustration, bright yellow background, minimalist, white doodle elements, bold black outlines, title text '{safe_title}', {cover_scene}, lots of white space, clean design"
        })
        
        # 内容图（每个核心观点一张图，根据内容长度调整描述）
        for i, point in enumerate(core_points, 1):
            safe_point = point.replace("'", "").replace('"', "")[:25]
            
            # 根据内容关键词生成更具体的场景描述
            if "求职" in point or "面试" in point or "工作" in point:
                scene = f"simple scene illustrating '{safe_point}', person holding resume, minimalist composition"
            elif "AI" in point or "代码" in point or "程序" in point:
                scene = f"simple scene illustrating '{safe_point}', computer screen with code, minimalist composition"
            elif "能力" in point or "练习" in point or "硬" in point:
                scene = f"simple scene illustrating '{safe_point}', person sharpening a sword, strength concept"
            elif "危险" in point or "取代" in point:
                scene = f"simple scene illustrating '{safe_point}', warning sign on road, concept visualization"
            else:
                scene = f"simple illustration representing '{safe_point}', clean composition with short text label"
            
            prompts.append({
                "title": f"内容图{i}",
                "prompt": f"Notion style hand drawn infographic, bright yellow background, minimalist, {scene}, clean lines, lots of white space"
            })
        
        # 总结图：根据文章最后一段内容生成，不固定写死
        if paragraphs and len(prompts) < 5:
            last_para = paragraphs[-1].strip()
            safe_point = last_para.replace("'", "").replace('"', "")[:25]
            if len(safe_point) > 3:
                prompts.append({
                    "title": "总结图",
                    "prompt": f"Notion style hand drawn infographic, bright yellow background, minimalist, simple illustration representing '{safe_point}', short text label, clean lines, lots of white space"
                })
        
        # 确保至少3张图，最多5张图
        while len(prompts) < 3:
            prompts.append({
                "title": f"补充图{len(prompts)+1}",
                "prompt": "Notion style hand drawn illustration, bright yellow background, minimalist, simple icon with clean lines, lots of white space"
            })
        
        print(f"Generated {len(prompts)} custom prompts based on article content")
        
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
    parser.add_argument("text_file", nargs="?", help="Path to text file")
    parser.add_argument("--content", help="Direct text content")
    parser.add_argument("--title", help="Article title (optional)")
    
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

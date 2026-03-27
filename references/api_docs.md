# 微信公众平台API参考文档

## 接口列表

### 1. 获取access_token
**接口地址：** `GET https://api.weixin.qq.com/cgi-bin/token`
**参数：**
- grant_type: 固定值 `client_credential`
- appid: 公众号AppID（wx8d149543ad88cfe7）
- secret: 公众号AppSecret

**返回示例：**
```json
{
  "access_token": "ACCESS_TOKEN",
  "expires_in": 7200
}
```

### 2. 上传图片
**接口地址：** `POST https://api.weixin.qq.com/cgi-bin/media/uploadimg`
**参数：**
- access_token: 接口调用凭证
- media: 图片文件（form-data）

**返回示例：**
```json
{
  "url": "http://mmbiz.qpic.cn/mmbiz/xxxxxxxx/0"
}
```

### 3. 创建草稿
**接口地址：** `POST https://api.weixin.qq.com/cgi-bin/draft/add`
**参数：**
- access_token: 接口调用凭证
- articles: 图文消息数组，最多8篇

**请求示例：**
```json
{
  "articles": [
    {
      "title": "标题",
      "author": "作者",
      "digest": "摘要",
      "content": "图文内容（HTML格式）",
      "content_source_url": "原文链接",
      "thumb_media_id": "封面媒体ID",
      "need_open_comment": 1,
      "only_fans_can_comment": 0
    }
  ]
}
```

**返回示例：**
```json
{
  "media_id": "MEDIA_ID"
}
```

## 权限说明

当前公众号已开通的接口权限：
- 草稿箱管理：创建、查询、删除草稿
- 素材管理：上传图文消息内的图片
- 图文消息发布：发布草稿到公众号

## 错误码参考

- 40001: 无效的access_token
- 40007: 无效的媒体ID
- 40013: 不合法的AppID
- 45009: 接口调用超过频率限制
- 48001: API功能未授权

## 注意事项

1. access_token有效期为2小时，需要定期刷新
2. 上传的图片大小不能超过10MB，支持JPG、PNG格式
3. 图文内容中的图片必须先上传到微信服务器，使用返回的url
4. 草稿创建后可以在公众号后台编辑和发布

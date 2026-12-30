<div align="center">

# Bookmark

**把个人书签加密后放上云端，输入密码才能看的纯 Python 导航页**

Chrome 导出的书签在本地用密码加密成密文，网页端由浏览器在本地解密。<br>
服务器和爬虫拿到的只有密文，密码本身不落盘、不上传、不需要 Node.js。

<br>

<img src="https://img.shields.io/badge/Python-3.9%2B-blue?logo=python&logoColor=white" alt="Python 3.9+">
<a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-green" alt="License: MIT"></a>
<img src="https://img.shields.io/badge/工具链-纯%20Python-orange" alt="纯 Python">

<br>
<br>

<a href="#界面预览">界面预览</a> ·
<a href="#功能特性">功能特性</a> ·
<a href="#目录结构">目录结构</a> ·
<a href="#快速开始">快速开始</a> ·
<a href="#部署与日常维护">部署与维护</a> ·
<a href="#工作原理与安全边界">安全边界</a> ·
<a href="#常见问题">常见问题</a>

</div>

## 界面预览

| 桌面端 | 移动端 |
| --- | --- |
| ![桌面端解锁效果](img/2025-02-02_15-11-45.png) | ![移动端解锁效果](img/2025-02-02_15-11-55.png) |

## 功能特性

- **数据真加密**：采用 AES-256-GCM 加密书签内容，密钥由密码经 PBKDF2-HMAC-SHA256（600,000 次迭代、随机盐）派生，`data.json` 只存密文。
- **密码零残留**：密码不写入 HTML、JSON 或 `localStorage`，也不发送给服务器；解密全程在浏览器本地完成，点错密码无法通过完整性校验。
- **少点一次**：顶层只有“书签栏”一个目录时自动省略这层外壳，直接展示内部文件夹和直链书签；所有链接默认在新标签页打开。
- **纯 Python 工具链**：只需 Python 3.9+ 和两个第三方包（`beautifulsoup4`、`cryptography`），预览服务器直接用标准库实现。
- **安全渲染**：书签标题和目录名一律按纯文本插入页面，拦截 HTML 注入；只显示 `http://` 和 `https://` 链接。

## 目录结构

```text
bookmark/
├── src/                        # 网页源码
│   ├── index.html              # 页面模板（含解锁表单）
│   ├── style.css               # 页面样式
│   └── script.js               # 本地解密与目录渲染逻辑
├── script/
│   ├── generate_data.py        # 解析 Chrome 书签并加密生成 dist/data.json
│   ├── build.py                # 将 CSS/JS 内联构建到 dist/index.html
│   └── serve.py                # 本机预览服务（仅绑定 127.0.0.1）
├── dist/                       # 构建与部署目录
├── img/                        # README 截图
├── requirements.txt            # Python 第三方依赖清单
└── LICENSE                     # MIT 许可证
```

## 快速开始

### 1. 安装依赖

确认本机 Python 版本不低于 3.9，安装依赖：

```bash
python --version
python -m pip install -r requirements.txt
```

### 2. 生成加密书签数据

从 Chrome 导出书签：**右上角菜单 → 书签和清单 → 书签管理器 → 右上角菜单 → 导出书签**。导出的 书签文件需手动改名为`bookmarks.html`，把文件放到 `script/bookmarks.html`，然后运行生成脚本：

```bash
# 默认读取 script/bookmarks.html，输出加密密文到 dist/data.json
python script/generate_data.py

# 也可以指定输入路径，或同时指定输出路径
python script/generate_data.py path/to/bookmarks.html
python script/generate_data.py path/to/bookmarks.html dist/data.json
```

脚本会提示输入两次密码并校验一致（终端隐藏输入、不回显）。输入的 `bookmarks.html` 和生成的 `data.json` 均已写入 `.gitignore`，不会被误提交到 Git。

> [!TIP]
> 自动化场景可通过环境变量 `BOOKMARK_PASSWORD` 传入密码。注意不要在命令行直接写死明文密码，以免留在 shell 历史记录中：
> ```bash
> BOOKMARK_PASSWORD='你的强密码' python script/generate_data.py
> ```

### 3. 构建网页

```bash
python script/build.py
```

构建会把 `style.css` 和 `script.js` 内联进 `dist/index.html`（约 10 KB），**不会覆盖**已有的 `dist/data.json`。为保持构建脚本零额外依赖，JS/CSS 不做压缩，界面和交互不受影响。仅在首次部署或修改过 `src/` 源码后需要执行。

### 4. 本地预览

```bash
# 默认启动在 8080 端口，可附加参数指定其他端口：python script/serve.py 8081
python script/serve.py
```

浏览器打开 `http://localhost:8080` 输入密码测试。预览服务只绑定 `127.0.0.1`（局域网其他设备无法访问），按 `Ctrl + C` 停止。

## 部署与日常维护

部署时只需把 **`dist/index.html`** 和加密后的 **`dist/data.json`** 上传到服务器的同一目录。

| 场景 | 本地执行 | 需要上传到服务器的文件 |
| --- | --- | --- |
| 首次部署 | `python script/generate_data.py` + `python script/build.py` | `dist/index.html`、`dist/data.json` |
| 更新书签内容 | 替换 `bookmarks.html` 后运行 `python script/generate_data.py` | 仅 `dist/data.json` |
| 更换访问密码 | 重跑 `python script/generate_data.py` 并输入新密码 | 仅 `dist/data.json` |
| 修改页面样式或逻辑 | 修改 `src/` 后运行 `python script/build.py` | 仅 `dist/index.html` |

替换 `data.json` 后页面请求已禁用浏览器缓存（`no-store`）；替换 `index.html` 后如浏览器仍显示旧样式，按 `Ctrl + F5` 强制刷新。

> [!IMPORTANT]
> - **线上必须启用 HTTPS**：浏览器只在安全上下文（`https://` 或 `http://localhost`）开放 Web Crypto 解密接口，裸 `http://` 域名或 IP 无法解锁。
> - **绝不把 `bookmarks.html` 传到服务器**：原始导出文件是明文书签，公开目录下只能放加密后的 `dist/data.json`。
> - **保留好本地原始 `bookmarks.html`**：密码无法找回，忘记密码时只能靠本地原始文件重新加密生成。

## 工作原理与安全边界

### 加密与解密流程

1. **本地加密**：`generate_data.py` 解析书签树后，使用随机生成的 16 字节盐派生密钥，通过 AES-256-GCM（12 字节随机 IV，密文附带认证标签）加密，输出 JSON 格式的密文文件 `dist/data.json`。
2. **静态托管**：服务器只存放 `index.html` 和密文 `data.json`，不需要后端程序或数据库。页面带有 `noindex, nofollow, noarchive` 的 robots 元标签。
3. **浏览器解锁**：访问者在网页输入密码，浏览器调用 Web Crypto API 本地推导密钥并解密；若输入密码错误，AES-GCM 认证标签校验失败，页面只提示“密码错误或数据已损坏”，不渲染任何链接。

> [!WARNING]
> 静态网页无法阻止别人下载 `data.json`，robots 元标签也只能约束守规矩的搜索引擎。**真正保护隐私的是密文本身**：
> - 别人下载密文后可以在本地离线暴力试密码，60 万次迭代只能增加破解耗时，不能替代强密码。请使用 **12 位以上复杂密码**或 5 个以上随机词（少于 12 位脚本会打印警告）。
> - 如果希望连“下载密文文件”这一步都拦在门外，需要在服务器层加访问控制（如 Cloudflare Access 或 Nginx Basic Auth），单靠前端密码框做不到。

## 常见问题

**可以直接双击 `dist/index.html` 打开吗？**
不行。页面通过 `fetch('data.json')` 读取密文，`file://` 协议会被浏览器跨域策略拦截，请使用 `python script/serve.py` 或部署后的 HTTPS 地址访问。

**为什么有些书签没有显示？**
页面只渲染 `http://` 和 `https://` 普通网址，不渲染 `javascript:` 开头的书签脚本（bookmarklet）。这类脚本原本设计为在目标网页内执行，放到导航页点击只会作用于导航页本身，通常达不到预期效果，统一拦截也更安全。

**为什么顶层有时有“书签栏”标题、有时没有？**
当导出数据的最外层只有 1 个文件夹（通常就是“书签栏”）时，页面会自动省略这层标题直接展示内容；如果最外层还并列着其他非空目录（如存有书签的“其他书签”），则会保留顶层目录标题，避免误藏其他分组。

## License

本项目基于 [MIT 许可证](LICENSE) 开源。

# Project 3 · Kang Personal Blog

Python 程序设计课程项目三。使用 Django 5.2、SQLite 和 Django 自带认证，构建可以公开阅读、登录后发布、且只有作者能够修改原文章的个人博客。

## 1. 环境与启动

需要 Python 3.10 或更高版本，本次实测 Python 3.12.13、Django 5.2.20。克隆仓库或下载并解压源码后，在包含 `manage.py` 的目录中打开 PowerShell。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8001
```

访问 <http://127.0.0.1:8001/>。在管理员命令的提示中自行填写用户名、邮箱（可留空）和密码。项目使用本地开发设置，首次启动自动创建 `.django-secret-key`，SQLite 数据保存在 `db.sqlite3`，两者均被 Git 忽略。也可通过环境变量 `DJANGO_SECRET_KEY` 提供开发密钥。

如已有本地 `.venv` 和数据库，可直接运行 `manage.py runserver 127.0.0.1:8001`；按 `Ctrl+C` 停止服务。若 8001 被占用，改用其他空闲端口。

## 2. 按作业要求准备两篇初始文章

1. 在 <http://127.0.0.1:8001/admin/> 使用上一步创建的超级用户登录。
2. 在 Users（用户）中创建两个普通用户，例如 `demo_author`、`demo_reader`，为两个用户分别设置密码，并保持 Staff status（工作人员状态）和 Superuser status（超级用户状态）关闭。
3. 打开 Blogs → 博文 → 增加博文。输入标题「第一篇博客」，正文填写「今天我用 Django 搭建了个人博客。」选择 `demo_author` 作为作者，点击保存。
4. 再为 `demo_author` 添加一篇博文，标题填写「阅读笔记」，正文填写「点击首页的文章标题，就能打开全文。」发布时间由 Django 自动记录。
5. 注销管理员，再打开首页。按日期从新到旧显示文章，点击标题即可读全文。

本地管理员能够管理所有数据库记录。普通用户通过博客的发布、编辑页面写文章，编辑权限由 `edit_post` 检查。可通过后台或 `python manage.py changepassword 用户名` 修改本地账号密码。

## 3. 验收

| 身份 | 操作 | 预期结果 |
|---|---|---|
| 访客 | `/`、`/posts/1/`（用实际文章 ID） | 200，公开阅读 |
| 访客 | `/posts/new/`、`/posts/1/edit/` | 302，前往登录 |
| `demo_author` | 发布一篇新文章 | 302 到详情页，文章总数加一 |
| 原作者 | 进入编辑页，修改标题后保存并刷新 | 同一 ID，标题更新，数量不变 |
| `demo_reader` | 直接访问原作者文章编辑地址 | 403，原内容不变 |

普通用户可在 `/accounts/login/` 登录，通过导航中的退出按钮注销。`BlogPost` 模型的作者由视图在服务端赋值，编辑权在接收表单之前核对。

## 4. 自动化测试

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe manage.py test blogs -v 2
```

测试使用 Django 临时测试数据库，覆盖访客公开阅读、日期排序、访客写入拦截、登录与注销、新增数据验证、作者归属、原记录更新、越权 GET/POST、404 与 CSRF。

## 5. 项目结构和请求流程

```text
Blog/                       # Django 项目设置及总路由
blogs/
  models.py                 # BlogPost 的四个字段及数据库顺序
  forms.py                  # title、text 表单验证
  views.py                  # 首页、详情、新增、编辑与权限检查
  urls.py                   # 应用路由
  admin.py                  # 管理后台模型登记
  migrations/               # 数据库迁移文件
  templates/                # 共用布局、首页、详情、表单、登录与 403 页面
  static/blogs/              # CSS 和 favicon
  tests.py                  # 功能与权限测试
requirements.txt
manage.py
```

- 阅读：`GET /posts/<pk>/` → `urls.py` → `detail` → ORM 查询文章 → `detail.html` → HTML 响应。
- 发布：登录后 `GET /posts/new/` 显示空表单，POST 通过验证后为当前用户创建一条记录，再重定向至详情页。
- 编辑：登录后 `GET/POST /posts/<pk>/edit/` 先根据 ID 取文章并检查作者，再使用 `PostForm(instance=post)` 读取或更新原记录，保存后重定向。

## 6. 原站复用与参考材料

个人主页 [693720.xyz](https://693720.xyz/) 和 [备用站](https://tmskang.cmd.page/) 的 `index.html`、`favicon.svg` 与 `og.png` 均与公开建站仓库 [iKangzm/iKangzm.github.io](https://github.com/iKangzm/iKangzm.github.io) 的 `main` 分支一致。核对时的提交为 `529fb9dbd4e952f836ce8e43ee7c2825873ffb71`，首页 SHA-256 为 `2237157a9c649ee5fbb8b6fa2af721fef55e8a4dd99a25630c76289916226e7c`。

本项目采用原站浅色配色、网格背景、黄色检测标签、K 标识、公开个人简介和研究兴趣，复用其 favicon，另行实现博客模板和数据功能。日常 GitHub 链接使用 `tmskang`。原站的项目宣传、域名配置、部署文件和社交分享图片无需作为此次博客资源。

课程资料包括《项目三- Web开发-个人博客作业要求.pptx》《项目三- Web开发-Django.pptx》和《项目三- Web开发-Web Mechanics.pptx》。

## 7. 提交

在 GitHub 准备可供教师与助教访问的仓库链接，并提交 PDF 实验报告。报告中的个人贡献由学生根据亲自完成和理解的工作填写。此仓库的数据库、密码、开发密钥和环境目录不纳入版本控制。

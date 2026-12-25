# Project 3 · Kang Personal Blog

Python 程序设计课程项目三。使用 Django 5.2、SQLite 和 Django 自带认证，构建可以公开阅读、登录后发布、且只有作者能够修改原文章的个人博客。

## 1. 环境与启动

需要 Python 3.10 或更高版本，本次实测 Python 3.12.13、Django 5.2.20。克隆仓库或下载并解压源码后，在包含 `manage.py` 的目录中打开 PowerShell。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py runserver
```

访问 <http://127.0.0.1:8000/>。在管理员命令的提示中自行填写用户名、邮箱（可留空）和密码。项目使用本地开发设置，首次启动自动创建 `.django-secret-key`，SQLite 数据保存在 `db.sqlite3`，两者均被 Git 忽略。也可通过环境变量 `DJANGO_SECRET_KEY` 提供开发密钥。

如已有本地 `.venv` 和数据库，可直接运行 `manage.py runserver`；按 `Ctrl+C` 停止服务。若 8000 被占用，改用其他空闲端口。

## 2. 按作业要求准备两篇初始文章

1. 在 <http://127.0.0.1:8000/admin/> 使用上一步创建的超级用户登录。
2. 在 Users（用户）中创建两个普通用户，例如 `demo_author`、`demo_reader`，保持工作人员和超级用户选项关闭。若已在前台注册过这两个账号，可直接使用。
3. 打开 Blogs → 博文 → 增加博文。输入标题「第一篇博客」，正文填写「今天我用 Django 搭建了个人博客。」选择 `demo_author` 作为作者，点击保存。
4. 再为 `demo_author` 添加一篇博文，标题填写「阅读笔记」，正文填写「点击首页的文章标题，就能打开全文。」发布时间由 Django 自动记录。
5. 注销管理员，再打开首页。按日期从新到旧显示文章，点击标题即可读全文。

本地管理员能够管理所有数据库记录。普通用户通过博客的发布、编辑页面写文章，编辑权限由 `edit_post` 检查。可通过后台或 `python manage.py changepassword 用户名` 修改本地账号密码。

## 3. 注册与验收

访客可以点击导航栏的「注册」或登录页的「立即注册」，进入 [注册页](http://127.0.0.1:8000/accounts/register/)。填写用户名、密码和确认密码后点击「注册并登录」。注册成功后会自动登录并回到首页。如果先访问了发布页，再从登录页转去注册，注册成功后会直接回到发布页。

自助注册的账号没有后台管理权限。任意注册用户都能发布公开文章，用户名会作为作者显示，只有原作者可以在前台编辑该文章。

| 身份 | 操作 | 预期结果 |
|---|---|---|
| 访客 | `/`、`/posts/1/`（用实际文章 ID） | 200，公开阅读 |
| 访客 | 注册时用户名重复、密码过弱或两次输入不一致 | 页面提示错误，不创建账号 |
| 访客 | 注册成功后发布文章 | 自动登录，文章作者为新账号 |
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

测试使用 Django 临时测试数据库，覆盖注册与自动登录、注册校验、普通用户权限、公开阅读、日期排序、访客写入拦截、登录与注销、新增数据验证、作者归属、原记录更新、越权 GET/POST、404 与 CSRF。

## 5. 项目结构和请求流程

```text
Blog/                       # Django 项目设置及总路由
blogs/
  models.py                 # BlogPost 的四个字段及数据库顺序
  forms.py                  # title、text 表单验证
  views.py                  # 注册、首页、详情、新增、编辑与权限检查
  urls.py                   # 应用路由
  admin.py                  # 管理后台模型登记
  migrations/               # 数据库迁移文件
  templates/                # 共用布局、首页、详情、表单、注册、登录与 403 页面
  static/blogs/              # CSS 和 favicon
  tests.py                  # 功能与权限测试
requirements.txt
manage.py
```

- 注册时，`Blog/urls.py` 将 `/accounts/register/` 交给 `blogs/views.py` 中的 `register`。Django 的 `UserCreationForm` 校验用户名和密码，`form.save()` 保存普通用户和密码哈希，`login()` 建立登录会话。
- 阅读：`GET /posts/<pk>/` → `urls.py` → `detail` → ORM 查询文章 → `detail.html` → HTML 响应。
- 发布：登录后 `GET /posts/new/` 显示空表单，POST 通过验证后为当前用户创建一条记录，再重定向至详情页。
- 编辑：登录后 `GET/POST /posts/<pk>/edit/` 先根据 ID 取文章并检查作者，再使用 `PostForm(instance=post)` 读取或更新原记录，保存后重定向。

## 6. 设计来源与参考材料

本博客是独立的 Django 项目，可在本地运行。首页沿用[个人主页源码](https://github.com/iKangzm/iKangzm.github.io)中的网格背景、黄色检测标签、K 标识和站点图标，并保留公开的个人简介与研究兴趣。

博客使用 Django 模板渲染页面，从 SQLite 数据库读取文章，并支持浅色与深色主题切换。

课程资料包括《项目三- Web开发-个人博客作业要求.pptx》《项目三- Web开发-Django.pptx》和《项目三- Web开发-Web Mechanics.pptx》。

## 7. 提交

在 GitHub 准备可供教师与助教访问的仓库链接，并提交 PDF 实验报告。报告中的个人贡献由学生根据亲自完成和理解的工作填写。此仓库的数据库、密码、开发密钥和环境目录不纳入版本控制。

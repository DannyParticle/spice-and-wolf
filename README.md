# 狼与香辛料 · 狼与羊皮纸 阅读站

《狼与香辛料》《狼与羊皮纸（新说）》的简体中文在线阅读站。

- 框架：**Astro + Starlight**（侧边栏 / 页面内目录 / Pagefind 全站搜索）
- 排版：自托管中文字体（霞鹜文楷、思源宋体、MiSans、HarmonyOS Sans），顶栏可切换 **字体 / 字号 / 简繁**
- 图片：从 EPUB 提取并按原书位置嵌入（WebP），正文图片点击放大（滚轮 / 双指缩放、拖动、双击还原）
- 下载：站内保留 39 本 EPUB 与两套全文 TXT
- 部署：GitHub Actions → GitHub Pages

> 线上地址（默认仓库名 `spice-and-wolf`）：<https://dannyparticle.github.io/spice-and-wolf/>

## 目录结构

```
src/
├─ content/docs/
│  ├─ index.mdx              首页（书架）
│  ├─ about.md               关于与说明（手写）
│  ├─ download.md            下载页（脚本生成）
│  ├─ 01.md … 24.md          《狼与香辛料》1–24 卷（脚本生成）
│  ├─ fanwai.md / short-stories.md / spring-log-fan.md
│  └─ wolf-and-parchment/    《狼与羊皮纸（新说）》1–12 卷（脚本生成）
├─ components/
│  ├─ SiteSwitches.astro     字体 / 字号 / 简繁 切换器（顶栏 + 手机菜单）
│  ├─ ImageZoom.astro        图片灯箱
│  └─ overrides/             ThemeSelect、Footer 覆盖
├─ data/novels.mjs           侧边栏（脚本生成）
├─ styles/custom.css         主题与排版
└─ content.config.ts         文档 / i18n 集合
public/
├─ images/novels/…           从 EPUB 提取的插图（WebP，约 36 MB）
├─ epubs/…                   39 本 EPUB（约 89 MB）
├─ downloads/…               两份全文 TXT（网站版译文，约 13 MB）
├─ fonts/…                   自托管字体（约 56 MB）
└─ favicon.svg
tools/build_content.py       从 EPUB 生成页面、插图、侧边栏与下载页
.github/workflows/deploy.yml GitHub Pages 部署
```

## 本地开发

需要 Node 20+（CI 用 Node 22）。

```bash
npm install            # 国内可加 --registry=https://registry.npmmirror.com
npm run dev            # http://localhost:4321/spice-and-wolf/
npm run build          # 输出到 dist/
npm run preview        # 预览构建结果
```

## 部署到 GitHub Pages

线上地址：<https://dannyparticle.github.io/spice-and-wolf/>（仓库 `DannyParticle/spice-and-wolf`，Pages 为**项目页**）。
当前 Pages 配置为 **Deploy from a branch → `gh-pages` / (root)**，即直接发布构建产物，不依赖 Actions。

更新内容后重新发布（构建 + 推送 `gh-pages`）：

```bash
npm run build                    # 生成 dist/
node tools/deploy-gh-pages.mjs   # 把 dist/ 推到 gh-pages 分支（自动 .nojekyll、强推）
```

`tools/deploy-gh-pages.mjs` 用本机 git 凭据推送，不需要额外 token 权限。

### 可选：改成 Actions 自动部署（push 即自动构建）

仓库里保留了 Actions 工作流文件 `tools/deploy-workflow.yml`（与个人站同一套：npm install → astro build → deploy-pages）。
它没有被放进 `.github/workflows/`，是因为创建带有 workflow 的文件需要 **classic token 勾选 `workflow` 权限**（本次提供的 token 只有 `repo` 权限）。要用的话二选一：

- 在 GitHub 网页上新建文件 `.github/workflows/deploy.yml`，内容粘贴 `tools/deploy-workflow.yml`；
- 或换一个带 `repo` + `workflow` 权限的 token，把文件放回 `.github/workflows/deploy.yml` 再推送。

然后把 **Settings → Pages → Source** 改成 **GitHub Actions**，之后 push 到 `main` 就会自动构建部署。

### 换个仓库名 / 自定义域名

站点部署为**项目页**，`astro.config.mjs` 里 `base = '/spice-and-wolf/'` 与仓库名对应。改名后：

```bash
SITE_BASE=/新仓库名 python tools/build_content.py   # 重新生成正文里的图片/下载链接
# 同时改 astro.config.mjs 的 base 与 site
```

## 内容是怎么来的

正文由 `tools/build_content.py` 从整理好的 39 本简体 EPUB 生成：

- Markdown：每卷一页，章节标题统一为 `##`（页面 h1 是卷名）；书名/卷名会重复的标题自动跳过
- 插图：`<img>` / SVG `<image>` 转为 WebP（最长边 1600px、质量 82），按原书位置插入；按卷放在
  `public/images/novels/`。原书 EPUB 里共约 550 张图
- 侧边栏：`src/data/novels.mjs`
- EPUB 与全文 TXT 复制到 `public/`
- 下载页：`src/content/docs/download.md`

重新生成（在仓库根目录，需要 Python 3 + `lxml` + `Pillow`）：

```bash
# EPUB_SRC / TXT_SRC 指向“简体 EPUB 所在目录”（`01_简体中文版`）
python tools/build_content.py
# 构建
npm run build
```

生成脚本默认读取**仓库上一级的 `01_简体中文版` 目录**（即整理时的 EPUB 输出目录）；换机器时用 `EPUB_SRC` 环境变量指定。

### 内容与译本说明

- 阅读页正文：EPUB 简体文本（第 1–21 卷、番外篇 = 台湾角川版；第 22、23 卷 = 吴松谚译本；第 24 卷 = 贴吧“賢狼的天鱗汉化”）。
- 第 6–12、14、24 卷：**文库网站版与 EPUB 是不同译本**；阅读页用 EPUB 文本（带插图），网站版译文在下载页的 TXT 中。
- 短篇集（短篇 13 + BD 特典 5）、后日谈短篇 Spring Log（网译版 23）、狼与羊皮纸第 9–12 卷：来自文库网站文本（本身即简体）。
- 封面与插图里的文字是图片，不随简繁切换变化。

## 字体

`public/fonts/` 复制自个人站（`DannyParticle.github.io`）的自托管字体，CSS 里的 `url("/fonts/...")` 已改成相对路径（相对 CSS 文件），所以换仓库名不需要改字体路径。

- 霞鹜文楷 屏幕阅读版、思源宋体：SIL OFL 1.1，unicode-range 分片
- MiSans（小米许可）、HarmonyOS Sans SC（华为许可）：整包，选中才加载

## 免责声明

本站内容版权归原作者、译者及出版方所有，仅供个人学习交流使用，请勿用于商业用途；如侵权请联系删除。

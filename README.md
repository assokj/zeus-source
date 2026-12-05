# README

# 自己建源完整步骤（Zeus / SideStore 通用）

给 Zeus 用的自动更新源，已配好两个 App：**糖葫芦Haw**、**随身听书**。
文件都是新版源格式、占位符已替换成 `assokj/zeus-source`，直接拖进去就能用。

---

## 第一步：把文件传进仓库

你之前建的 `assokj/zeus-source` 仓库直接用，别删。

打开 [https://github.com/assokj/zeus-source](https://github.com/assokj/zeus-source) ，点 **Add file → Upload files**，
把这个文件夹里的**全部文件**拖进去，包括两个隐藏目录：

```
source.json
update_source.py
README.md
.github/workflows/update-source.yml   ← 隐藏目录，别漏
icons/                                ← 隐藏目录（备用，可传可不传）
```

> 拖文件夹时，GitHub 会自动保留 `.github/` 和 `icons/` 路径。
> 传完拉到页面底部，点 **Commit changes**。

## 第二步：开启 Pages

1. 仓库页面点 **Settings**（设置）
2. 左侧找 **Pages**
3. **Build and deployment → Source** 选 **Deploy from a branch**
4. Branch 选 **main**，目录选 **/(root)**
5. 点 **Save**

等 1-2 分钟，刷新页面顶部会出现一个网址：
`https://assokj.github.io/zeus-source/`

## 第三步：确认 Actions 开着

1. 仓库页面点 **Actions** 标签
2. 如果显示 "Get started with GitHub Actions"，点 **Enable workflows**（启用）
3. 之后它会自动建好那个 `Auto Update SideLoad Source` 工作流

## 第四步：在 Zeus 里添加源

1. Zeus → **Sources** → 右上角 **+**
2. 粘贴源地址：

```
https://assokj.github.io/zeus-source/source.json
```

1. 添加后下拉刷新，应该能看到 **糖葫芦Haw** 和 **随身听书** 两个 App。

---

## 自动更新怎么工作

`.github/workflows/update-source.yml` 里设了 `cron: "0 */6 * * *"`，
即**每 6 小时**自动跑一次 `update_source.py`：

- 检查 never88gone/THLRedGuo、whykang/ssts--Android 的最新 Release
- 有新版 IPA → 下载 → 读真实版本号/build/最低系统 → 写进 `source.json` 的 `versions` 数组 → 自动 commit
- 你在 Zeus 里下拉刷新源 → 看到更新提示 → 点更新即可

也可以随时手动触发：Actions 页面 → 选中工作流 → **Run workflow**。

---

## 常见问题

**Q：App 显示 0 个？**
确认 `source.json` 用的是新版格式（每个 app 有 `bundleIdentifier` 和 `versions` 数组），
不是老版的 `bundleID` + 平铺 `version` 字段。本文件夹里已是新版。

**Q：Pages 打开 404？**
等 1-2 分钟再刷；确认分支选的是 main、目录是 /(root)。

**Q：图标不显示？**
图标用的是 `https://github.com/用户名.png` 头像链接，需要能访问 GitHub。

**Q：想加别的 App？**
编辑 `source.json` 的 `apps` 数组，按现有格式加一项；
同时在 `update_source.py` 顶部的 `APPS` 字典里加一行 `bundleIdentifier: owner/repo`，
这样新 App 也能自动跟踪更新。

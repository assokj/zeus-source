#!/usr/bin/env python3
"""
自动更新侧载源（新版 AltStore 源格式）：
- 跟踪配置中的 GitHub 仓库 Release
- 找到 iOS 的 .ipa 资产
- 下载 IPA，读取 Info.plist 拿到真实版本 / build / 最低系统
- 有新版本则在 app 的 versions 数组头部插入新版本记录

由 GitHub Actions 每 6 小时运行一次。
"""
import json, os, re, shutil, tempfile, urllib.request, zipfile, plistlib
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "source.json"

# 要跟踪的仓库：键是 source.json 里的 bundleIdentifier，值是 GitHub 的 owner/repo
APPS = {
    "com.never88gone.redlook": "never88gone/THLRedGuo",
    "com.wang.ssts": "whykang/ssts--Android",
    "ren.onekb.openuu": "onekb/OpenUU",
    "com.huami.wclab": "huami1314/WCLab",
}
UA = {"User-Agent": "Mozilla/5.0 (sideload-source-updater)"}


def gh_api(url):
    req = urllib.request.Request(url, headers=UA)
    token = os.environ.get("GITHUB_TOKEN", "")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def pick_ipa(release):
    assets = release.get("assets", [])
    # 只取普通 .ipa：排除 .tipa（TrollStore 专用）和 tvOS 包
    ipas = [a for a in assets
            if a["name"].lower().endswith(".ipa")
            and not a["name"].lower().endswith(".tipa")
            and "tvos" not in a["name"].lower()]
    for a in ipas:
        if "ios" in a["name"].lower():
            return a
    # 兼容不带 "ios" 字样的命名（如 WCLab_1.0.4.ipa）
    return ipas[0] if ipas else None


def read_ipa_meta(url, tmpdir):
    ipa_path = Path(tmpdir) / "app.ipa"
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=180) as r, open(ipa_path, "wb") as f:
        shutil.copyfileobj(r, f)
    with zipfile.ZipFile(ipa_path) as z:
        pl = next((n for n in z.namelist() if re.match(r"^Payload/[^/]+\.app/Info\.plist$", n)), None)
        if not pl:
            return None
        info = plistlib.loads(z.read(pl))
        return {
            "short": info.get("CFBundleShortVersionString", ""),
            "build": info.get("CFBundleVersion", ""),
            "minOS": info.get("MinimumOSVersion", ""),
        }


def main():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    # 心跳：每次运行都记录检查时间，便于确认 workflow 是否真的在自动跑
    data.setdefault("_meta", {})["lastCheck"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    apps = {a["bundleIdentifier"]: a for a in data.get("apps", [])}
    changed = False

    with tempfile.TemporaryDirectory() as tmpdir:
        for bid, repo in APPS.items():
            if bid not in apps:
                print(f"skip: {bid} not in source.json")
                continue
            try:
                releases = gh_api(f"https://api.github.com/repos/{repo}/releases?per_page=10")
                target = asset = None
                for rel in releases:
                    a = pick_ipa(rel)
                    if a:
                        target, asset = rel, a
                        break
                if not asset:
                    print(f"skip {bid}: no ipa asset")
                    continue

                raw_dl = asset["browser_download_url"]
                # 下载走国内加速镜像（直连 GitHub 慢）
                PROXY = "https://gh-proxy.com/"
                dl = PROXY + raw_dl
                app = apps[bid]
                versions = app.get("versions", [])
                if versions and versions[0].get("downloadURL") == dl:
                    print(f"unchanged: {bid} ({versions[0].get('version')})")
                    continue

                # 下载链接变了就算更新（覆盖"版本号不变但构建号变"的滚动更新）
                # 读 IPA 元数据时走原始直链（脚本在境外，直连更快更稳）
                meta = read_ipa_meta(raw_dl, tmpdir)
                if not meta:
                    print(f"skip {bid}: cannot read ipa")
                    continue

                # 同步上游更新日志（release 说明），去掉图片语法，截断到 1500 字
                notes = (target.get("body") or "").strip()
                notes = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", notes)  # 去掉 ![...](...) 图片
                notes = re.sub(r"\n{3,}", "\n\n", notes)
                if len(notes) > 1500:
                    notes = notes[:1500].rsplit("\n", 1)[0] + "\n…"
                if not notes:
                    notes = f"{meta['short']} (Build {meta['build']}) — 自动同步自上游 Release。"

                new_ver = {
                    "version": meta["short"],
                    "buildVersion": meta["build"],
                    "date": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "localizedDescription": notes,
                    "downloadURL": dl,
                    "size": asset.get("size", 0),
                    "minOSVersion": meta["minOS"],
                }
                # 滚动更新源：上游会删除旧 IPA，旧链接会失效，只保留最新版本
                app["versions"] = [new_ver]
                changed = True
                print(f"updated: {bid} -> {new_ver['version']} build {new_ver['buildVersion']} ({dl})")
            except Exception as e:
                print(f"error {bid}: {e}")

    # 每次都写回：即使 App 无更新，也要刷新 lastCheck 心跳（workflow 会据此提交）
    SOURCE.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("source.json written." + (" (app updated)" if changed else " (heartbeat only)"))


if __name__ == "__main__":
    main()

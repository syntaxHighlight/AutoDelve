# 发布 AutoDelve

## 自动检查

推送到任意分支或向 `main` 提交 PR 时，GitHub Actions 会检查版本号和中英文翻译键，运行打包脚本测试和 .NET 单元测试。这些检查无需安装游戏，也不会创建 Release。

## 本机打包

在装有游戏、SMAPI、Python 3 和 .NET SDK（8 或更高版本）的电脑上，从仓库根目录运行 `python3 tools/release.py`。如果找不到游戏，设置 `AUTOSTAIRCASE_GAME_PATH` 指向包含 `Stardew Valley.dll` 和 `StardewModdingAPI.dll` 的目录。构建完成后，玩家版 ZIP 位于 `dist/`，不会安装到游戏目录。

要单独检查已有包，运行 `python3 tools/release.py --verify dist/AutoDelve-v2.0.1.zip`，将文件名换为当前版本。

## 首次配置

2.0.1 手动发布。从 2.0.2 开始，创建与源码版本一致的正式标签（例如 `v2.0.2`）会触发三站发布。预发布标签不会触发。先把工作流合入 GitHub 默认分支，再在仓库的 Settings → Secrets and variables → Actions 中配置以下项目。

| 类型 | 名称 | 取值 |
| --- | --- | --- |
| Secret | `NEXUSMODS_API_KEY` | [Nexus 账户 API Key](https://www.nexusmods.com/settings/api-keys) |
| Secret | `CURSEFORGE_API_TOKEN` | [CurseForge 上传令牌](https://support.curseforge.com/support/solutions/articles/9000197321-curseforge-upload-api) |
| Variable | `NEXUSMODS_FILE_ID` | 首次上传后在 Nexus 的 Files → Advanced 获取[主文件 ID](https://github.com/Nexus-Mods/upload-action#how-to-find-the-file-id--mod-id)，不要填模组 ID 57386 |
| Variable | `CURSEFORGE_PROJECT_ID` | CurseForge 项目概览里的数字 ID |

GitHub 自动提供工作流令牌。本机需要已登录的 GitHub CLI、触发工作流和上传附件的权限，以及向 origin 推送版本标签的权限。确认 origin 和 gh 指向同一个仓库。建议限制正式版本标签的创建权限。

## 发布新版本

1. 同步修改主模组项目文件和 `manifest.json` 的版本号，提交并将变更合入远端 main。确认本地 HEAD 和远端 main 一致。
2. 运行 `python3 tools/release.py --publish`。脚本在本机打包，触发测试并上传到 GitHub 草稿。保持终端打开。Actions 检查 SHA-256 和包内容后，脚本只推送该版本的标签。
3. 在 Actions 中查看标签对应的运行结果。工作流先检查两站配置是否齐全，再核对草稿的目标提交、唯一附件、校验值和源码。通过后公开 GitHub Release，两站分别下载并核对同一个 ZIP。Nexus 更新已有主文件和模组版本，CurseForge 提交正式版，审核时间由平台决定。

如果需要先审阅，改用 `python3 tools/release.py --draft`。看到 `Verified draft` 后可以编辑说明，请保留单独一行的 `SHA-256 <摘要>`。确认后在同一提交上执行 `git push origin HEAD:refs/tags/v2.0.2`，将版本替换为实际值。不要再执行 `--publish`，它会尝试新建草稿。

## 失败处理

- 只推标签而没有对应的已校验草稿，工作流会停止。云端没有游戏文件，无法代为编译。
- 如果缺少密钥或 ID，补齐后在原来的运行记录中选择 **Re-run failed jobs**。
- 如果只有一站失败，先检查该站是否已收到文件。确认没有重复上传风险后，仅重跑失败的任务。已公开的 GitHub Release 和另一站的上传不会自动撤销。

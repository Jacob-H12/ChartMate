# 本次打包包含哪些更新

- 两个主要入口：Manual Review / One-click Text to Table。
- 一键模式自动分段、提取，并加入最终表格；结果标记为未人工核对。
- 不确定时间留空，逐段失败不影响其他段，支持重试。
- 文字模型为 qwen3:8b-q4_K_M，语音模型仍为 medium.en。
- 版本号 0.3.1，保留原 APP 标识和模型目录。不会自动删除旧模型。

最快操作：解压到一个新文件夹，终端进入 ChartMate_Desktop，运行 `bash scripts/build-mac.sh`。构建成功后打开 `dist/mac-arm64/ChartMate.app`。退出旧 APP 后再测试新 APP；导出旧页面的未保存内容。

运行旧版 APP 和新版 APP 会受到同一个单实例锁限制，因此必须完全退出旧版（Command+Q），不能只关闭窗口。

给别人测试时发送 `dist/ChartMate-0.3.1-mac-arm64.dmg`，不需要发送源代码或 node_modules。此包只适用于 Apple Silicon Mac，不是 Windows 版本。默认测试包未经过 Apple 公证。

# ChartMate Desktop — Mac 0.3.1 构建工程

这是桌面应用源码和构建工具，不是已经编译好的 `.app` 或 `.dmg`。
当前执行环境为 Linux，无法在这里完成 Mac 签名、麦克风授权和真实模型测试。请在你的 M5 上完成下面的一次构建。

## 你和最终用户分别需要做什么

你（开发者）：在 Mac 上执行一次构建，得到 `ChartMate.app` 和 DMG；测试后再分发。
最终用户：打开 DMG，把 ChartMate 拖到 Applications，启动，首次点击 **Download Models & Start**，允许麦克风权限。以后不需要终端、Python、Conda、Homebrew 或独立安装 Ollama。

目标：Apple Silicon（M1/M2/M3/M4/M5 等），macOS 14 或更新版本。暂不支持 Intel Mac、Windows 或手机。

## 1. 放好文件夹

把解压得到的 `ChartMate_Desktop` 文件夹放在：

```
/Users/heyunuo/Desktop/First Semester/Artificial Intelligence and Machine Learning (AI-ML) for Global Health/Project/ChartMate Project/
```

不要覆盖原来的 `ChartMate_Local_Web`。网页版本可以继续保留。
桌面工程自带对应的后端和网页源文件，包含时间分段、手动检查和一键生成最终表格，不读取你原来的网页文件夹。

## 2. 开始构建

打开终端，复制执行：

```bash
cd "/Users/heyunuo/Desktop/First Semester/Artificial Intelligence and Machine Learning (AI-ML) for Global Health/Project/ChartMate Project/ChartMate_Desktop"
bash scripts/build-mac.sh
```

不需要新建 Conda 环境。即使终端显示 `(base)` 也可以运行；脚本会使用 Homebrew 的原生 Python 3.12，在工程内建立独立 `.build-venv`。

如果你把文件夹放在其他位置：在终端输入 `cd `（末尾空格），把文件夹从 Finder 拖进去，回车，再执行 `bash scripts/build-mac.sh`。

构建脚本会：

1. 检查 Apple Silicon、Apple Command Line Tools 和 Homebrew。
2. 在构建电脑上安装缺少的 CMake、Node、Python 3.12；不使用你的 Conda Python。
3. 按现有 lock 文件安装 Electron 和打包依赖。
4. 下载并编译 Whisper，以及只包含录音所需解码功能的 FFmpeg；下载完整的 Ollama 原生运行时。
5. 将 Python 后端打包为独立程序。
6. 执行测试，生成 APP / DMG，检查签名、动态库路径和打包服务启动。
7. 自动打开 `dist` 文件夹。

首次构建需要联网，耗时取决于网络和机器。请预留约 15 GB 可用空间给源码、下载缓存、构建输出；首次运行模型另需空间。不要把构建过程当作最终用户安装流程。

缺少 Apple Command Line Tools 时，先执行：

```bash
xcode-select --install
```

完成弹出的安装后再运行构建脚本。缺少 Homebrew 时先从 https://brew.sh 安装；你以前安装过则无需重复。

也可以双击 `Build_ChartMate.command` 开始构建。若 Finder 拒绝执行下载的命令文件，使用上述终端命令，不要关闭系统安全保护。

## 3. 找到并运行 APP

构建成功后：

- APP：`dist/mac-arm64/ChartMate.app`
- 安装包：`dist/ChartMate-0.3.1-mac-arm64.dmg`

先打开 APP。首次出现准备页时，点击 **Download Models & Start**。
会下载 Whisper medium.en（约 1.53 GB）以及 Qwen3 8B Q4_K_M（约 5.2 GB，实际大小随仓库模型层而定）。模型准备期间显示进度；失败后用 **Retry** 重试。语音模型使用固定 SHA-256 校验，下载完成才会启用。

首次准备要求至少 12 GB 可用空间；模型准备完成后可离线使用。16 GB RAM 为建议配置，8 GB 机器可能明显较慢。本版不会自动换更小的模型。

模型保存在：

```
~/Library/Application Support/ChartMate/models/
```

菜单 **ChartMate → Model Folder** 可以打开。运行时配置单独放在 `engine-home` 中；不会使用或结束独立安装的 Ollama 服务。

本版沿用旧 ChartMate.app 的 models 目录，保留已有模型；已有同名 8B 模型时直接复用。若模型只在 `~/.ollama` 中，本版不会自动复用，而是在 APP 的模型目录下载。不要为了腾空间提前删除你原来能用的项目。

## 4. 先完成一次功能测试

1. 点击 **Start Recording**，允许 macOS 麦克风权限。
2. 朗读约 20 秒英语，点击 **Stop & Transcribe**。
3. 播放录音，检查转写；保留换行测试提取。
4. 粘贴 EXAMPLE_TRANSCRIPT.txt，点击 **One-click Text to Table**，确认两个观察列自动加入最终表格；再测试 **Manual Review** 逐段确认流程。
5. 点击 **Add Reviewed Observation**，分别测试 CSV、JSON、音频和 TXT 保存。
6. 关闭并重新打开，确认不再下载模型。
7. 断网后再完成一轮录音、转写和提取。

首次被拒绝麦克风权限时，打开 **Help → Microphone Permissions**，在系统设置中允许 ChartMate，退出并重新打开。

录音仍为停止后转写，最长 30 分钟；这次没有改成实时流式转写。
当前录音、转写和表格不会自动保存。退出前导出；取消退出后应能继续工作。

## 5. 分发给其他人：测试包与正式包不同

默认构建是 ad-hoc 签名的本机测试包，没有 Apple 公证。不能把它宣传为其他用户下载后无提示直接使用的正式版本。

正式发布需要你自己的 Apple Developer 账号及 Keychain 中的 **Developer ID Application** 证书。先完成 `MAC_TEST_CHECKLIST.md`，再设置实际证书名称：

```bash
export CSC_NAME='Developer ID Application: YOUR NAME (YOUR_TEAM_ID)'
CHARTMATE_RELEASE=1 bash scripts/build-mac.sh
```

该模式使用你的证书签名，并启用 Hardened Runtime。不要把示例证书名原样使用。

使用 Apple `notarytool` 在你的 Mac Keychain 中建立名为 `chartmate-notary` 的凭证配置（交互输入，不要把密码写入代码或发给聊天）：

```bash
xcrun notarytool store-credentials chartmate-notary
```

提交构建好的 DMG，并等待结果：

```bash
xcrun notarytool submit "dist/ChartMate-0.3.1-mac-arm64.dmg" \
  --keychain-profile chartmate-notary --wait
```

只有结果为 **Accepted** 才继续：

```bash
xcrun stapler staple "dist/ChartMate-0.3.1-mac-arm64.dmg"
xcrun stapler validate "dist/ChartMate-0.3.1-mac-arm64.dmg"
```

如果拒绝，按返回的 submission ID 用 `xcrun notarytool log` 查看具体原因，不要跳过。使用另一台没有开发环境的 Apple Silicon Mac 测试该 DMG，再分发它。此工程不会自动提交或上传安装包。

## 项目结构

- `desktop/`：Electron 窗口、权限、模型下载、启动/退出管理。
- `backend/`：现有录音转写和表格代码，增加桌面模式与动态端口。
- `scripts/build-mac.sh`：构建入口。
- `scripts/prepare-runtime.py`：原生工具编译和打包。
- `scripts/audit-bundle.py`：构建后在 Mac 上检查真正打包出来的文件。
- `tests/`：下载回归测试和一秒合成音频测试样本。
- `runtime/`、`.build/`、`.build-venv/`、`node_modules/`、`dist/`：运行构建后才生成。

依赖版本锁定在 `package.json`；`package-lock.json` 如已存在使用 `npm ci`，否则首次构建生成，之后保留。原生版本与构建下载摘要记录在 `runtime/native-build.json`。版本锁定便于复现，不代表永远无需更新。

## 已验证和未验证

在交付环境中已通过 9 项 Node 测试、62 项 Python 测试，以及 JavaScript / Python / shell 语法检查。另外启动了实际 Python 桌面后端，验证动态端口、静态页面和带令牌的接口请求，并确认未授权请求被拒绝。覆盖下载续传、校验失败、HTTP 错误、流式进度解析、换行处理和本地访问控制。

模型 API 使用模拟响应测试。本环境没有执行 Mac 原生构建、Electron 窗口、麦克风、Metal、模型推理、Developer ID 签名或 Apple 公证。`audit-bundle.py` 和手动清单用于在你的 Mac 补齐这些验证，不能替代实际测试。

如果构建报错，保留终端最后一段错误，把错误内容发回即可；重新运行会复用已下载依赖。不要把账号密码或患者资料发到错误日志里。

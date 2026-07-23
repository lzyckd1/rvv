---
kind: build_system
name: 构建与数据生成系统（Makefile + BQN 脚本）
category: build_system
scope:
    - '**'
source_files:
    - makefile
    - scripts/makefile
    - scripts/gen-arm.bqn
    - scripts/gen-wasm-data/process.bqn
    - .gitignore
---

本项目为纯前端单页应用，没有传统意义上的编译/链接流程；其“构建”核心是通过 Makefile 拉取并预处理各架构的 intrinsics 元数据，生成静态 JSON/JS 资源供浏览器直接加载。整体由两层 Makefile 与若干 BQN 脚本组成：

- 顶层 makefile：负责从 Intel、ARM、RISC-V、WebAssembly 官方或第三方仓库下载原始文档/JSON，产出 data/ 目录下的运行时数据文件（如 intel_intrinsics-2.xml、arm_intrinsics-2.json、rvv-intrinsics-v12.json、wasm-1.json 等）。目标以 download-* 命名，依赖关系按架构拆分。
- scripts/makefile：负责拉取编译器头文件与 LLVM 许可证等源码级输入到 data-in/，作为后续 BQN 脚本的解析源。
- BQN 脚本：位于 scripts/gen-arm.bqn 与 scripts/gen-wasm-data/process.bqn，使用 APL/BQN 语言对 GCC/Clang 头文件或 Rust stdarch 中的声明进行解析，提取函数签名、属性、扩展名等信息，输出为 data/arm-extensions-1.json、data/wasm-1.json 等结构化数据。

关键约定与约束：
- 所有外部数据均通过 curl -L -o 拉取，URL 硬编码在 Makefile 中，版本通过文件名后缀（如 -2、-1、v12）显式标记，避免隐式漂移。
- data/ 目录被 .gitignore 排除，不在版本库中提交；每次构建需先执行 make download 重新拉取。
- RISC-V RVV 基础版本通过变量 RVV_BASE_VER = v12 集中控制，便于升级。
- BQN 脚本依赖 bqn-libs/json.bqn，通过 scripts/makefile 中的 git clone https://github.com/mlochbaum/bqn-libs.git data-in/bqn-libs 获取，属于本地缓存而非 npm/pip 等包管理器。
- 无 CI、Dockerfile、release 流水线；项目通过 GitHub Pages 托管静态站点（README 指向 dzaima.github.io/intrinsics-viewer），推测发布方式为手动将 index.html、main.js、style.css、pako.min.js 及生成的 data/ 上传至仓库分支。

开发者工作流：
1. 运行 make download 拉取各架构原始数据到 data/。
2. 如需更新 ARM/WASM 元数据，先 cd scripts && make download-arm|download-wasm 拉取头文件，再运行对应 BQN 脚本生成新 JSON。
3. 直接在浏览器打开 index.html 即可使用，无需额外构建步骤。
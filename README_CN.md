# FusionBrew Core Tap

[English](README.md)

命令行工具清单、索引生成与鸿蒙交叉构建入口。样例不作为正式软件包发布。

`make build` 根据 `formula/` 中的清单生成 `dist/tap-index.json`。

## 本地验证

依赖：Git、Make、Python 3.11+ with venv and pip。

```sh
make setup
make check
```

`make lint` 检查格式，`make test` 执行测试，`make build` 构建，`make clean` 清理输出。

主分支和拉取请求执行检查。`v*` 标签通过验证后归档制品，不自动发布到生产环境。

许可：[点击查看](LICENSE)。

## 鸿蒙交叉构建

设置 `OHOS_NDK_HOME` 为原生 SDK 目录，安装 Rust `aarch64-unknown-linux-ohos` target，并在已固定版本且含 lockfile 的源码树上运行 `bash scripts/build-ohos.sh /path/to/trusted/Cargo.toml`。主机 CI 不验证设备兼容性。

`scripts/package_ohos.py` 打包独立准备的 ripgrep 14.1.1 构建输入。输入必须包含可执行 `rg`、上游许可文件、`licenses/dependency-notices.txt`，以及与固定上游 tag、tag object、commit 和 tree 一致的 `source.json`。还需把同一提交根目录下未经修改的 `Cargo.toml` 放到 `rg` 旁。打包器在输出前验证其固定的 SHA-256，并核对包名、版本、命令（`rg`）和许可证（`Unlicense OR MIT`）。命令和许可证仅写入 Formula，不加入归档或索引条目。索引器兼容缺少这两个字段的旧清单，拒绝格式错误的值。许可证文本不能包含 C0/C1 控制字符或 DEL，即使使用转义形式也不允许。已有候选输出不会被覆盖。`revision` 和许可汇总在输出前校验；写入失败时清理本次创建的文件和目录，修正后可直接重试。

```sh
.venv/bin/python scripts/package_ohos.py /path/to/build-input /path/to/candidate-tap \
    --revision <tap-revision>
```

命令生成 OHOS 归档、来源记录和 `formula/ripgrep.toml`，随后可在候选 Tap 中运行 `scripts/build_index.py` 生成索引。Formula 摘要标识归档，索引条目摘要标识 Formula 原始字节。这是可复现与打包边界，不代表签名验证、法律再分发批准或设备验证。

## 工程规范

[成员与 Agent 统一规范](AGENTS.md) · [提交与评审流程](CONTRIBUTING.md)

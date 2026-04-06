# deploy_pi05_real_plugin

PhyAgentOS external plugin: **pi0.5 真机**（驱动名 `pi05_real`），结构与 `PhyAgentOS-rekep-real-plugin` 对齐：HAL `Pi05RealDriver` → `runtime/pi05_bridge.py`，`preflight` 输出 JSON（`ok` + `preflight`）。当前默认目标机型为 **Franka**。

## 仓库

- SSH: `git@github.com:changyicheng1234/deploy_pi05_real_plugin.git`

## 在 PhyAgentOS 主仓库中安装

在 PhyAgentOS 根目录：

```bash
python scripts/deploy_pi05_real_plugin.py --repo-url https://github.com/changyicheng1234/deploy_pi05_real_plugin.git
```

若已将本仓库克隆到与 PhyAgentOS 同级的 `deploy_pi05_real_plugin/`，可省略 `--repo-url`（或通过环境变量 `PhyAgentOS_PI05_REAL_PLUGIN_REPO` 指定）。

## 运行 HAL

```bash
python hal/hal_watchdog.py --driver pi05_real
```

## 直接调试 bridge

```bash
python runtime/pi05_bridge.py preflight --state_dir /tmp/pi05_test --robot_family franka --robot_host 172.16.0.2 --robot_port 30200
```

## 扩展

在 `runtime/pi05_bridge.py` 的 `_run_preflight` / `_run_execute` 中接入真实 pi0.5 推理与机械臂 SDK；环境变量可沿用 `PI05_ROBOT_HOST`、`PI05_ROBOT_PORT`（或在参数中传入 `robot_host` / `robot_port`）。

#!/usr/bin/env bash
# 通用本地模型方案控制脚本模板。不含任何真实主机、路径或密钥。
set -u
REMOTE=${REMOTE:-example-server}
REMOTE_ROOT=${REMOTE_ROOT:-/opt/local-ai}
LOG=${LOG:-./model_ctl.log}
log(){ printf "[%s] %s\n" "$(date "+%F %T")" "$*" | tee -a "$LOG"; }
ssh_run(){ ssh "$REMOTE" "$1"; }
status(){ ssh_run "echo REMOTE=$REMOTE; echo ROOT=$REMOTE_ROOT; nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader,nounits 2>/dev/null || true"; }
stopall(){ log "=== 停止全部 ==="; ssh_run "bash $REMOTE_ROOT/scripts/stopall.sh" || true; log "已发送停止命令"; }
start(){ local id="${1:-}"; case "$id" in demo|qwen|ollama) ;; *) echo "FAIL 未知方案: $id"; return 1;; esac; stopall; log "启动方案: $id"; ssh_run "bash $REMOTE_ROOT/scripts/start_$id.sh"; }
case "${1:-status}" in status) status;; stopall) stopall;; start) start "${2:-}";; *) echo "用法: $0 {status|stopall|start <id>}"; exit 1;; esac

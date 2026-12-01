#!/bin/bash
# ---------------------------------------------------------------------------
# Error OS - cho phép chụp màn hình ở cửa sổ có FLAG_SECURE.
#
# ROM HyperOS đã có sẵn hook riêng trong WindowManagerService:
#
#   WindowState.isSecureLocked():
#       if (mWmService.getDisableSecureWindows()) return false;   // <- hook
#       ... kiểm tra FLAG_SECURE ...
#
# Nên chỉ cần cho getDisableSecureWindows() luôn trả true là mọi cửa sổ thành
# "không secure" -> chụp màn hình / quay màn hình được ở app ngân hàng, DRM...
#
# Vì sao không vá thẳng WindowState.isSecureLocked(): đã từng thử và để lại hậu
# quả (xem inject_windowstate_bypass_stub trong jar_patcher_a17.sh). Vá đúng cái
# hook mà Xiaomi tự đặt thì ít rủi ro hơn: không thêm lời gọi mới, chỉ đổi giá
# trị trả về. Nếu ROM không có hook, module python tự lùi về isSecureLocked().
#
# Tắt bằng allow_secure_screenshot=false trong config.env.
# ---------------------------------------------------------------------------

apply_no_secure_windows() {
  local decompile_dir="$1"

  local flag
  flag=$(grep -m1 '^allow_secure_screenshot=' "$work_dir/config.env" 2>/dev/null | cut -d= -f2 | tr -d ' \r\n')
  if [ "$flag" = "false" ]; then
    log "SecureShot: allow_secure_screenshot=false - bỏ qua"
    return 0
  fi

  local patcher
  patcher="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/patch_no_secure_windows.py"
  if [ ! -f "$patcher" ]; then
    warn "SecureShot: thiếu $patcher - giữ nguyên services.jar"
    return 0
  fi

  local out rc
  out=$(python3 "$patcher" "$decompile_dir" 2>&1)
  rc=$?
  case "$rc" in
    0)
      log "$out"
      ;;
    3)
      warn "$out - giữ nguyên services.jar"
      ;;
    *)
      warn "lỗi (exit $rc): $out - giữ nguyên services.jar"
      ;;
  esac
  return 0
}

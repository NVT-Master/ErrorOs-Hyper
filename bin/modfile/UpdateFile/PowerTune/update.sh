#!/bin/bash
# ---------------------------------------------------------------------------
# Error OS - PowerTune: tinh chỉnh pin hợp lý + không lag
#
#   ro.vendor.qti.sys.fw.bg_apps_limit - giới hạn số app nền.
#     - Một số ROM/base đọc từ build.prop.
#     - Nhiều máy Qualcomm/HyperOS đọc từ perfconfigstore.xml (perf HAL/vendor),
#       nên cần patch cả XML để có hiệu lực thực tế.
#
#   Cấu hình trong config.env:
#     power_tune_bglimit=<số>   (0 = bỏ qua)
#
#   Thông báo KHÔNG bị miss: FCM fix trong pipeline (NOTIFICATION_FIX/A17 +
#   System_FCMBootApply) đã đảm bảo GMS không bị đóng băng -> push tới được app.
# ---------------------------------------------------------------------------
work_dir=$(pwd)
source "$work_dir/functions.sh"
MAIN_FOLDER="$work_dir/build/baserom/images"

LIMIT=$(grep -m1 '^power_tune_bglimit=' "$work_dir/config.env" 2>/dev/null | cut -d= -f2 | tr -d '\r\n ')
[ -z "$LIMIT" ] && LIMIT=12

case "$LIMIT" in
    ''|*[!0-9]*)
        warn "PowerTune: power_tune_bglimit='$LIMIT' không hợp lệ - bỏ qua"
        exit 0
        ;;
esac

if [ "$LIMIT" = "0" ]; then
    mods "PowerTune: power_tune_bglimit=0 - bỏ qua"
    exit 0
fi

# 1) build.prop (một số base dùng prop trực tiếp)
prop_changed=0
for prop in \
    "$MAIN_FOLDER/system/build.prop" \
    "$MAIN_FOLDER/system/system/build.prop" \
    "$MAIN_FOLDER/product/etc/build.prop" \
    "$MAIN_FOLDER/vendor/build.prop" \
    "$MAIN_FOLDER/odm/etc/build.prop" \
    "$MAIN_FOLDER/system_ext/etc/build.prop"; do
    [ -f "$prop" ] || continue
    sed -i -e '/^ro\.vendor\.qti\.sys\.fw\.bg_apps_limit=/d' "$prop"
    [ -n "$(tail -c1 "$prop")" ] && echo "" >> "$prop"
    echo "ro.vendor.qti.sys.fw.bg_apps_limit=$LIMIT" >> "$prop"
    mods "PowerTune: bg_apps_limit=$LIMIT -> ${prop#$MAIN_FOLDER/}"
    prop_changed=$((prop_changed + 1))
done

# 2) perfconfigstore.xml (perf HAL/vendor, thường là nguồn quyết định thực tế)
xml_changed=0
xml_hits=0
while IFS= read -r -d '' xml; do
    [ -f "$xml" ] || continue
    grep -q 'ro\.vendor\.qti\.sys\.fw\.bg_apps_limit' "$xml" 2>/dev/null || continue
    result=$(python3 - "$xml" "$LIMIT" <<'PY'
import re, sys

path, limit = sys.argv[1], sys.argv[2]
with open(path, 'r', encoding='utf-8', errors='replace', newline='') as f:
    s = f.read()

pat = re.compile(
    r'(<Prop\b[^>]*\bName="ro\.vendor\.qti\.sys\.fw\.bg_apps_limit"[^>]*\bValue=")(\d+)("[^>]*?/?>)'
)
n = 0

def repl(m):
    global n
    if m.group(2) == limit:
        return m.group(0)
    n += 1
    return m.group(1) + limit + m.group(3)

ns = pat.sub(repl, s)
if n:
    with open(path, 'w', encoding='utf-8', newline='') as f:
        f.write(ns)
print(n)
PY
)
    case "$result" in
        ''|*[!0-9]*) result=0 ;;
    esac
    if [ "$result" -gt 0 ]; then
        xml_changed=$((xml_changed + 1))
        xml_hits=$((xml_hits + result))
        mods "PowerTune: bg_apps_limit=$LIMIT -> ${xml#$MAIN_FOLDER/} ($result entry)"
    else
        mods "PowerTune: bg_apps_limit đã là $LIMIT (hoặc không thay đổi) -> ${xml#$MAIN_FOLDER/}"
    fi
done < <(find "$MAIN_FOLDER" -type f -name 'perfconfigstore.xml' -print0 2>/dev/null)

# 3) AOSP/AMS cached process limit (runtime-effective on modern Android).
# Some devices expose ro.vendor.qti.sys.fw.bg_apps_limit only to vendor HALs;
# ActivityManager's cache limit is driven by DeviceConfig max_cached_processes.
# Install a small boot hook so the configured limit is applied at runtime.
init_changed=0
DEST_INIT="$MAIN_FOLDER/system_ext/etc/init"
DEST_BIN="$MAIN_FOLDER/system_ext/bin"
DEST_SCRIPT="$DEST_BIN/erroros_bg_apps_limit.sh"
DEST_RC="$DEST_INIT/init.erroros.bg_apps_limit.rc"
if [ -d "$MAIN_FOLDER/system_ext" ]; then
    mkdir -p "$DEST_INIT" "$DEST_BIN"
    cat > "$DEST_SCRIPT" <<'SCRIPT'
#!/system/bin/sh
# Apply ErrorOS background-app cache limit via DeviceConfig (AOSP AMS lever).
LIMIT_FILE="/system_ext/etc/erroros_bg_apps_limit.conf"

read_limit() {
    if [ -f "$LIMIT_FILE" ]; then
        v=$(grep -m1 '^LIMIT=' "$LIMIT_FILE" 2>/dev/null | cut -d= -f2 | tr -d '\r\n ')
        case "$v" in
            ''|*[!0-9]*) ;;
            *) echo "$v"; return 0 ;;
        esac
    fi
    echo "12"
}

limit=$(read_limit)
[ "$limit" = "0" ] && exit 0

# Wait for device_config/service manager to be ready after boot.
for _ in 1 2 3 4 5 6 7 8 9 10; do
    cmd device_config get activity_manager max_cached_processes >/dev/null 2>&1 && break
    sleep 3
done

cur=$(cmd device_config get activity_manager max_cached_processes 2>/dev/null | tr -d '\r\n')
[ "$cur" = "$limit" ] && exit 0
cmd device_config put activity_manager max_cached_processes "$limit" >/dev/null 2>&1
SCRIPT
    chmod 0755 "$DEST_SCRIPT"
    setfattr -n security.selinux -v "u:object_r:system_file:s0" "$DEST_SCRIPT" 2>/dev/null || true

    cat > "$DEST_INIT/erroros_bg_apps_limit.conf" <<CONF
# ErrorOS background app cache limit
LIMIT=$LIMIT
CONF
    chmod 0644 "$DEST_INIT/erroros_bg_apps_limit.conf"
    setfattr -n security.selinux -v "u:object_r:system_file:s0" "$DEST_INIT/erroros_bg_apps_limit.conf" 2>/dev/null || true

    cat > "$DEST_RC" <<'RC'
# ErrorOS - apply background app cache limit (AOSP ActivityManager)
service erroros_bg_apps_limit /system/bin/sh /system_ext/bin/erroros_bg_apps_limit.sh
    class late_start
    user root
    group root system
    oneshot
    seclabel u:r:su:s0
    disabled

on post-fs-data
    start erroros_bg_apps_limit

on property:sys.boot_completed=1
    start erroros_bg_apps_limit
RC
    chmod 0644 "$DEST_RC"
    setfattr -n security.selinux -v "u:object_r:system_file:s0" "$DEST_RC" 2>/dev/null || true
    init_changed=1
    mods "PowerTune: bg_apps_limit=$LIMIT -> init hook (device_config activity_manager/max_cached_processes)"
else
    warn "PowerTune: system_ext không có trong images, bỏ qua init hook bg_apps_limit"
fi

if [ "$prop_changed" -eq 0 ] && [ "$xml_changed" -eq 0 ] && [ "$init_changed" -eq 0 ]; then
    warn "PowerTune: không tìm thấy nơi áp dụng bg_apps_limit trong images (cần kiểm tra thủ công)"
else
    mods "PowerTune: hoàn tất bg_apps_limit=$LIMIT (build.prop=$prop_changed file, perfconfigstore=$xml_changed file / $xml_hits entry, init_hook=$init_changed)"
fi
